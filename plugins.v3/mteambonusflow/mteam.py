"""仅与所选 M-Team 站点交互。可持久化的种子行不包含凭据或下载地址。"""

import re
import time
from datetime import datetime
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import requests

from .bonus import BonusError, number


class RateLimited(BonusError):
    def __init__(self, seconds):
        self.seconds = max(60, number(seconds) or 300)
        super().__init__(f"M-Team 限流，{self.seconds:.0f} 秒后可重试")


def site_root(url):
    try:
        host = urlsplit(url if "://" in url else f"//{url}").hostname or ""
    except ValueError:
        return None
    return next((d for d in ("m-team.cc", "m-team.io") if host == d or host.endswith("." + d)), None)


def normalized_hash(value):
    value = str(value or "").lower().strip()
    return value if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", value) and any(c != "0" for c in value) else None


def timestamp(value):
    numeric = number(value)
    if numeric is not None:
        return numeric / 1000 if numeric > 1e11 else numeric
    try:
        parsed = datetime.fromisoformat(str(value))
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=ZoneInfo("Asia/Taipei"))).timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def torrent(row, now, site_hr=False):
    status = row.get("status") or {}
    ident = str(row.get("id") or "")
    if not ident.isdecimal():
        raise BonusError("种子记录缺少有效站点 ID")
    def active(start, end):
        return (not start or (timestamp(start) or float("inf")) <= now) and (
            not end or (timestamp(end) or 0) > now)

    def covers(values, value):
        if not values:
            return True
        return isinstance(values, list) and str(value) in {str(v) for v in values}

    free_types = ("FREE", "_2X_FREE", "2XFREE", "2X_FREE")
    rule = status.get("promotionRule") or {}
    single = status.get("mallSingleFree") or {}
    free = (
        (status.get("discount") in free_types and active(None, status.get("discountEndTime")))
        or (rule.get("discount") in free_types and active(rule.get("startTime"), rule.get("endTime"))
            and covers(rule.get("categories"), row.get("category"))
            and covers(rule.get("teams"), row.get("team")))
        or (single.get("status") == "ONGOING" and active(single.get("startDate"), single.get("endDate")))
    )
    seeders = number(status.get("seeders"))
    return {"id": ident, "title": str(row.get("name") or ident), "size": int(row.get("size") or 0),
            "info_hash": normalized_hash(row.get("infoHash")) or normalized_hash(row.get("hash")),
            "seeders": int(seeders) if seeders is not None and seeders >= 0 else None,
            "created": timestamp(row.get("createdDate")), "free": free,
            "hr": any(str(flag).lower() not in ("", "0", "false", "none", "no") for flag in
                      (site_hr, row.get("hitAndRun"), row.get("hr"), status.get("hr"), status.get("hitAndRun"), row.get("hit_and_run")))}


class MTeam:
    def __init__(self, site, proxies, stop):
        root = site_root(site.get("domain") or "")
        if not root or not site.get("apikey"):
            raise BonusError("所选 M-Team 站点缺少可用的 API Key")
        self.root = root
        self.api = f"https://api.{root}/api/"
        self.stop = stop
        self.hr = site.get("hr") or site.get("hit_and_run")
        self.last = 0
        self.session = requests.Session()
        self.session.trust_env = False
        self.session.proxies.update(proxies or {})
        self.ua = site.get("ua") or "MoviePilot"
        self.headers = {"x-api-key": site["apikey"], "User-Agent": self.ua}

    def post(self, path, **kwargs):
        if self.stop.wait(max(0, 1 - (time.monotonic() - self.last))):
            raise BonusError("同步已停止")
        self.last = time.monotonic()
        with self.session.post(self.api + path, headers=self.headers, timeout=20,
                               allow_redirects=False, **kwargs) as res:
            if res.status_code == 429:
                raise RateLimited(res.headers.get("Retry-After"))
            if res.status_code != 200:
                raise BonusError(f"M-Team {path} 返回 HTTP {res.status_code}")
            data = res.json()
            if str(data.get("code")) != "0":
                if str(data.get("code")) == "4" and any(word in str(data.get("message")) for word in ("頻繁", "频繁")):
                    raise RateLimited(300)
                raise BonusError(f"M-Team {path} 请求失败（代码 {str(data.get('code'))[:12]}）")
            return data["data"]

    def seeding(self, uid, now):
        rows = {}
        page, expected = 1, None
        while True:
            data = self.post("member/getUserTorrentList", json={
                "userid": int(uid), "type": "SEEDING", "pageNumber": page, "pageSize": 100})
            total = int(data["total"])
            if expected is None:
                expected = total
            batch = data["data"]
            if expected != total or (not batch and len(rows) < total):
                raise BonusError("做种分页在同步时发生变化，等待下次同步")
            for item in batch:
                row = torrent(item["torrent"], now)
                if row["id"] in rows:
                    raise BonusError("做种分页出现重复，等待下次同步")
                rows[row["id"]] = row
            if page >= int(data.get("totalPages", (expected + 99) // 100)):
                break
            page += 1
        if len(rows) != expected:
            raise BonusError("做种分页不完整，等待下次同步")
        return rows

    def candidates(self, cursor, now):
        def read(page):
            return self.post("torrent/search", json={"mode": "normal", "visible": 1,
                             "categories": [], "pageNumber": page, "pageSize": 100})
        first = read(1)
        pages = max(1, int(first["totalPages"]))
        # 从尾页向前轮换，首轮即覆盖老种。
        page = cursor if 2 <= cursor <= pages else pages
        recent = [dict(torrent(item, now, self.hr), source="recent") for item in first["data"]]
        rows = {r["id"]: r for r in recent}
        if page > 1:
            for item in read(page)["data"]:
                row = torrent(item, now, self.hr)
                rows.setdefault(row["id"], dict(row, source="older"))
        return rows, page - 1

    def detail(self, ident):
        return torrent(self.post("torrent/detail", data={"id": ident}), time.time(), self.hr)

    def content(self, ident):
        link = self.post("torrent/genDlToken", data={"id": ident})
        for _ in range(3):
            if self.stop.is_set():
                raise BonusError("同步已停止")
            if not isinstance(link, str) or urlsplit(link).scheme != "https" or site_root(link) != self.root:
                raise BonusError("站点返回的种子下载地址无效")
            with self.session.get(link, headers={"User-Agent": self.ua}, timeout=30, allow_redirects=False) as res:
                if res.status_code == 429:
                    raise RateLimited(res.headers.get("Retry-After"))
                if res.is_redirect:
                    link = urljoin(link, res.headers["Location"])
                    continue
                if res.status_code == 200 and res.content.startswith(b"d"):
                    return res.content
                break
        raise BonusError("站点未返回有效种子文件")
