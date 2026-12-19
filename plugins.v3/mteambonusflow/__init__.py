"""MoviePilot V3 独立 M-Team 刷魔插件。"""

import threading
import time
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, HTTPException

from app.db.oper.user import UserOper
from app.schemas.token import TokenPayload
from app.sdk.config import settings
from app.sdk.logging import logger
from app.sdk.network import SitesHelper
from app.sdk.plugin import _PluginBase
from app.sdk.security import verify_token
from app.sdk.services import DownloaderHelper

from .bonus import BonusError, Formula, GIB, number, rank
from .downloader import Downloader, identify
from .mteam import MTeam, RateLimited, site_root

DEFAULTS = dict(enabled=False, auto=False, free_only=True, allow_hr=False,
                site="", downloader="", budget=100, slots=2, manual_l=None)


async def require_manager(token: Annotated[TokenPayload, Depends(verify_token)]):
    """账号做种明细和刷新操作仅向宿主管理用户开放。"""
    user = await UserOper().async_get_by_id(token.sub)
    if not user or not user.is_active:
        raise HTTPException(401, "账号未激活")
    if not user.is_superuser and not (user.permissions or {}).get("manage"):
        raise HTTPException(403, "需要管理权限")


class MTeamBonusFlow(_PluginBase):
    plugin_name = "M-Team 刷魔"
    plugin_desc = "查看 M-Team 账号时魔与做种贡献，按每 GB 新增时魔选种。"
    plugin_icon = "gold.png"
    plugin_version = "1.0.0"
    plugin_author = "MTeamBonusFlow contributors"
    author_url = "https://github.com/programmer2Java"
    plugin_config_prefix = "mteambonusflow_"
    plugin_order = 46
    auth_level = 1

    def __init__(self):
        super().__init__()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._cfg = DEFAULTS.copy()

    def init_plugin(self, config=None):
        """停止旧轮次，再切换配置，避免两个下载轮次重叠。"""
        self._stop.set()
        with self._lock:
            self._cfg = {**DEFAULTS, **(config or {})}
            self._stop = threading.Event()

    def stop_service(self):
        self._stop.set()
        with self._lock:
            pass

    def get_state(self):
        return bool(self._cfg["enabled"]) and not self._stop.is_set()

    def get_form(self):
        return [], DEFAULTS.copy()

    def get_page(self):
        return []

    @staticmethod
    def get_render_mode():
        return "vue", "dist/assets"

    def get_service(self):
        if not self.get_state():
            return []
        return [{"id": "MTeamBonusRefresh", "name": "同步 M-Team 时魔与候选",
                 "trigger": "interval", "kwargs": {"minutes": 5}, "func": self.scheduled}]

    def get_api(self):
        return [{"path": "/" + route, "endpoint": func, "methods": [method], "auth": "bear",
                 "summary": title, "dependencies": [Depends(require_manager)], "response_model": dict} for route, func, method, title in [
            ("status", self.status, "GET", "读取最近一次快照"),
            ("options", self.options, "GET", "读取可选站点和下载器"),
            ("refresh", self.refresh, "POST", "立即同步并预览")]]

    def options(self):
        return {"sites": [{"title": s["name"], "value": str(s["id"])}
                          for s in SitesHelper().get_indexers() if site_root(s.get("domain") or "")],
                "downloaders": self._downloader_names(), "defaults": DEFAULTS}

    @staticmethod
    def _downloader_names():
        helper = DownloaderHelper()
        return [name for name, service in helper.get_services().items()
                if any(helper.is_downloader(kind, service=service) for kind in ("qbittorrent", "transmission"))]

    def _key(self):
        return f"snapshot_{self._cfg['site']}"

    def status(self):
        """读取缓存，前端轮询不产生站点请求。"""
        return {**(self.get_data(self._key()) or {}), "enabled": self.get_state(),
                "auto": self._cfg["auto"], "busy": self._lock.locked()}

    def scheduled(self):
        self._run(submit=True)

    def refresh(self):
        self._run(submit=False)
        return self.status()

    def _run(self, submit):
        if not self.get_state() or not self._lock.acquire(blocking=False):
            return
        api = None
        key = self._key()
        snapshot = {}
        try:
            snapshot = self.get_data(key) or {}
            if time.time() < snapshot.get("retry_after", 0):
                return
            site = next((s for s in SitesHelper().get_indexers()
                         if str(s.get("id")) == str(self._cfg["site"])), None)
            if not site:
                raise BonusError("请在插件配置中选择 M-Team 站点")
            api = MTeam(site, settings.PROXY if site.get("proxy") else None, self._stop)
            profile = api.post("member/profile")
            uid = str(int(profile["id"]))
            if snapshot.get("uid") != uid:
                snapshot = {}
            now = time.time()
            params = api.post("tracker/mybonus")["formulaParams"]
            hourly = number(params.get("finalBs"))
            balance = number(profile["memberCount"]["bonus"])
            if hourly is None or balance is None:
                raise BonusError("站点未返回有效的时魔或余额")
            seeds = api.seeding(uid, now)
            # 发布完整的账户快照；候选或下载器故障不妨碍查看官方收益。
            snapshot = {"uid": uid, "hourly": hourly, "balance": balance, "seeds": list(seeds.values()),
                        "synced": datetime.now(timezone.utc).isoformat(), "ranked": [], "pending": [],
                        "cursor": snapshot.get("cursor", 0), "error": ""}
            self._evaluate(api, uid, params, seeds, snapshot, now, submit)
        except Exception as exc:
            if isinstance(exc, RateLimited):
                snapshot["retry_after"] = time.time() + exc.seconds
            snapshot["error"] = str(exc) if isinstance(exc, BonusError) else f"同步失败（{type(exc).__name__}）"
            logger.warning(f"M-Team 刷魔：{snapshot['error']}")
        finally:
            try:
                if api:
                    api.session.close()
                if not self._stop.is_set():
                    self.save_data(key, snapshot)
            finally:
                self._lock.release()

    def _evaluate(self, api, uid, params, seeds, snapshot, now, submit):
        cfg = self._cfg
        formula = Formula.read(params)
        weights = {i: formula.weight(row, now) for i, row in seeds.items()}
        total = formula.resolve(params, cfg["manual_l"], list(weights.values()))
        n = len(seeds)
        # 等级加成仅在站点基础奖励、加成比例、实际等级奖励三者吻合时使用。
        base, rate, observed = (number(params.get(k)) for k in ("allBonus", "classUp", "userClassBs"))
        factor = 1.0
        if base and base > 0 and rate is not None and rate > 0 and observed is not None:
            if abs(base * rate / 100 - observed) <= 0.001:
                factor += rate / 100
        formula.factor = factor
        snapshot["class_rate"] = round((factor - 1) * 100, 4)
        snapshot["scale_source"] = formula.source
        snapshot["scale"] = formula.scale
        for ident, weight in weights.items():
            if weight is not None and weight <= total + 0.001:
                gain = formula.marginal(max(0, total-weight), n-1, weight)
                seeds[ident].update(gain=gain, density=gain / (seeds[ident]["size"] / GIB))

        budget, slots = number(cfg["budget"]), number(cfg["slots"])
        if budget is None or budget <= 0 or slots is None or not slots.is_integer() or not 1 <= slots <= 100:
            raise BonusError("请填写正数磁盘预算及 1–100 的整数并发数")
        budget_bytes = int(budget * GIB)
        available = budget_bytes
        slots = int(slots)
        tag = f"MTeamBonusFlow-{uid}"
        ledger_key = f"orders_{cfg['site']}_{uid}_{cfg['downloader']}"
        orders = self.get_data(ledger_key) or {}
        excluded_key = ledger_key + "_duplicates"
        known = self.get_data(excluded_key) or {}
        client = Downloader(cfg["downloader"]) if cfg["downloader"] else None
        if client:
            inventory = client.inventory()
            known = {i: h for i, h in known.items() if h in inventory}
            used = sum(size for size, _, tags in inventory.values() if tag in tags)
            reserved = sum(max(0, int(size * (1-progress))) for size, progress, _ in inventory.values())
            available = min(available - used, client.free_bytes() - reserved)
            busy = sum(progress < 1 for _, progress, _ in inventory.values())
            slots = max(0, slots - busy)
            for ident, order in list(orders.items()):
                item = inventory.get(order["hash"])
                # 提交与下载器首次列出任务之间的窗口也保留名额、体积及去重标记。
                if (item is None and now - order["time"] >= 600) or (item is not None and tag not in item[2]):
                    del orders[ident]
                    continue
                if item is None:
                    available -= order["size"]
                    slots = max(0, slots - 1)
                if ident not in seeds:
                    snapshot["pending"].append({**order, "progress": item[1] if item else None})
                    total += order["weight"]
                    n += 1
            self.save_data(ledger_key, orders)
        elif submit and cfg["auto"]:
            raise BonusError("自动下载需要选择已连接的下载器")

        candidates, cursor = api.candidates(snapshot["cursor"], now)
        eligible = []
        for ident, row in candidates.items():
            if ident in seeds or ident in orders or ident in known or (cfg["free_only"] and not row["free"]):
                continue
            if row["hr"] and not cfg["allow_hr"]:
                continue
            weight = formula.weight(row, now, joining=True)
            if weight is not None:
                eligible.append(dict(row, weight=weight))
        picks = rank(eligible, formula, total, n, available, slots)
        snapshot.update(ranked=picks, cursor=cursor, scanned=len(candidates), eligible=len(eligible))
        if not submit or not cfg["auto"] or not client:
            return
        # 碰到外部任务时立即从剩余候选重选，避免重复项占据唯一名额。
        while picks and slots > 0:
            row = picks[0]
            eligible.remove(next(item for item in eligible if item["id"] == row["id"]))
            if self._stop.is_set():
                break
            detail = api.detail(row["id"])
            if (detail["id"] != row["id"] or detail["size"] != row["size"] or not detail["seeders"]
                    or (cfg["free_only"] and not detail["free"]) or (detail["hr"] and not cfg["allow_hr"])):
                picks = rank(eligible, formula, total, n, available, slots)
                continue
            content = api.content(row["id"])
            torrent_hash = identify(content, row["size"])
            live = client.inventory()
            if any(order["hash"] == torrent_hash for order in orders.values()):
                picks = rank(eligible, formula, total, n, available, slots)
                continue
            if torrent_hash in live:
                known[row["id"]] = torrent_hash
                self.save_data(excluded_key, known)
                picks = rank(eligible, formula, total, n, available, slots)
                continue
            if sum(progress < 1 for _, progress, _ in live.values()) >= int(cfg["slots"]):
                break
            remaining = sum(max(0, int(size * (1-progress))) for size, progress, _ in live.values())
            occupied = sum(size for size, _, tags in live.values() if tag in tags)
            if min(client.free_bytes() - remaining, budget_bytes - occupied) < row["size"]:
                break
            if self._stop.is_set():
                break
            order = dict(row, hash=torrent_hash, time=time.time())
            orders[row["id"]] = order
            self.save_data(ledger_key, orders)
            snapshot["pending"].append(dict(order, progress=None))
            if not client.add(content, tag):
                raise BonusError("下载器未确认接单，10 分钟内按待确认任务处理")
            snapshot["pending"][-1]["progress"] = 0
            total += row["weight"]
            n += 1
            available -= row["size"]
            slots -= 1
            picks = rank(eligible, formula, total, n, available, slots)
