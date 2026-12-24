"""仅与所选 M-Team 站点交互。可持久化的种子行不包含凭据或下载地址。"""

import re
import time
from base64 import b32decode
from binascii import Error as DecodeError
from datetime import datetime
from urllib.parse import parse_qs, urljoin, urlsplit
from zoneinfo import ZoneInfo

import requests

from .bonus import BonusError, number

SITE_ROOTS = ("m-team.cc", "m-team.io")
DOWNLOAD_ROOTS = (*SITE_ROOTS, "halomt.com")


class RateLimited(BonusError):
    def __init__(self, seconds):
        self.seconds = max(60, number(seconds) or 300)
        super().__init__(f"M-Team 限流，{self.seconds:.0f} 秒后可重试")


class TorrentUnavailable(BonusError):
    """站点未提供可核验的种子，停止后台重试。"""


def site_root(url):
    try:
        host = urlsplit(url if "://" in url else f"//{url}").hostname or ""
    except ValueError:
        return None
    return next((d for d in SITE_ROOTS if host == d or host.endswith("." + d)), None)


def download_url(value, base):
    """允许 M-Team 的官方 CDN，不把签名带到其他重定向目的地。"""
    if not isinstance(value, str) or not value.strip():
        raise BonusError("站点返回的下载地址为空")
    try:
        url = urljoin(base, value.strip())
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (parsed.scheme == "https" and parsed.port in (None, 443)
                and parsed.username is None and parsed.password is None
                and any(host == root or host.endswith("." + root) for root in DOWNLOAD_ROOTS)):
            return url
    except ValueError:
        pass
    raise BonusError("站点下载链接指向了未识别或无效的地址")


def magnet_info_hashes(uri):
    """只从站点返回的磁力链接读取 v1/v2 标识，不访问磁力链接。"""
    hashes = set()
    for topic in parse_qs(urlsplit(uri).query).get("xt", []):
        lower = topic.lower()
        if lower.startswith("urn:btih:"):
            value = topic[9:]
            if re.fullmatch(r"[a-zA-Z2-7]{32}", value):
                try:
                    value = b32decode(value, casefold=True).hex()
                except DecodeError:
                    continue
            if len(value) != 40:
                continue
        elif lower.startswith("urn:btmh:1220") and len(topic) == 77:
            value = topic[13:]
        else:
            continue
        if digest := normalized_hash(value):
            hashes.add(digest)
    return hashes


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
    hr_flags = (row.get("hitAndRun"), row.get("hr"), status.get("hr"), status.get("hitAndRun"), row.get("hit_and_run"))
    return {"id": ident, "title": str(row.get("name") or ident), "size": int(row.get("size") or 0),
            "info_hash": normalized_hash(row.get("infoHash")) or normalized_hash(row.get("hash")),
            "seeders": int(seeders) if seeders is not None and seeders >= 0 else None,
            "created": timestamp(row.get("createdDate")), "free": free,
            "hr": any(str(flag).lower() not in ("", "0", "false", "none", "no") for flag in (site_hr, *hr_flags)),
            "hr_known": any(str(flag).lower() in ("0", "false", "no") for flag in hr_flags)}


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
            if res.status_code == 404 and path == "torrent/genDlToken":
                raise TorrentUnavailable(f"M-Team {path} 返回 HTTP 404")
            if res.status_code != 200:
                raise BonusError(f"M-Team {path} 返回 HTTP {res.status_code}")
            data = res.json()
            if str(data.get("code")) != "0":
                if str(data.get("code")) == "4" and any(word in str(data.get("message")) for word in ("頻繁", "频繁")):
                    raise RateLimited(300)
                raise BonusError(f"M-Team {path} 请求失败（代码 {str(data.get('code'))[:12]}）")
            return data.get("data") if path == "torrent/genDlToken" else data["data"]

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
                row = torrent(item["torrent"], now, self.hr)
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

    def content(self, ident, *, for_verification=False):
        link = self.post("torrent/genDlToken", data={"id": ident})
        if for_verification and (not link or isinstance(link, str) and not link.strip()):
            raise TorrentUnavailable("站点返回的下载地址为空")
        previous = self.api
        for _ in range(5):
            if self.stop.is_set():
                raise BonusError("同步已停止")
            if isinstance(link, str) and link.strip().lower().startswith("magnet:?"):
                if for_verification:
                    hashes = magnet_info_hashes(link.strip())
                    if hashes:
                        return hashes
                    raise BonusError("站点返回的磁力链接缺少有效种子哈希")
                raise BonusError("站点仅返回磁力链接，未提供可校验体积的种子文件")
            url = download_url(link, previous)
            # 签名链接和 CDN 只使用签名本身，不携带站点 API Key。
            headers = {"User-Agent": self.ua, "Accept": "application/x-bittorrent, */*"}
            with self.session.get(url, headers=headers, timeout=30, allow_redirects=False) as res:
                if res.status_code == 429:
                    raise RateLimited(res.headers.get("Retry-After"))
                if res.is_redirect:
                    previous, link = url, res.headers.get("Location")
                    continue
                if for_verification and (res.status_code == 404 or res.status_code == 200 and not res.content):
                    raise TorrentUnavailable("站点未提供可核验的种子文件")
                if res.status_code != 200:
                    raise BonusError(f"下载种子文件失败（HTTP {res.status_code}）")
                if not res.content.startswith(b"d"):
                    raise BonusError("下载节点未返回有效种子文件")
                return res.content
        raise BonusError("站点下载链接重定向次数过多")
