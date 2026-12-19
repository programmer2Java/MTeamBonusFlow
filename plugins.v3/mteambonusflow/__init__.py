"""MoviePilot V3 独立 M-Team 刷魔插件。"""

import threading
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field, StrictBool, StringConstraints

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
from .schedule import next_run, schedule_trigger

DEFAULTS = dict(enabled=False, auto=False, free_only=True, allow_hr=False,
                site="", downloader="", budget=100, slots=2, manual_l=None,
                schedule_mode="interval", interval_minutes=5, cron="")


class CandidateSelection(BaseModel):
    revision: str
    ids: list[Annotated[str, StringConstraints(pattern=r"^[0-9]{1,30}$")]] = Field(min_length=1, max_length=200)


class QBRemoval(BaseModel):
    revision: str
    torrent_hash: Annotated[str, StringConstraints(pattern=r"^(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})$")]
    delete_files: StrictBool = False
    confirm_files: StrictBool = False


class SchedulePreview(BaseModel):
    schedule_mode: str
    interval_minutes: int | str | None = None
    cron: str = ""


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
    plugin_version = "1.1.0"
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
        self._revision = uuid4().hex
        self._schedule = None
        self._schedule_error = ""

    def init_plugin(self, config=None):
        """停止旧轮次，再切换配置，避免两个下载轮次重叠。"""
        self._stop.set()
        with self._lock:
            self._cfg = {**DEFAULTS, **(config or {})}
            self._stop = threading.Event()
            self._revision = uuid4().hex
            self._schedule = None
            self._schedule_error = ""
            try:
                self._schedule = schedule_trigger(self._cfg["schedule_mode"],
                                                  self._cfg["interval_minutes"], self._cfg["cron"])
            except BonusError as exc:
                self._schedule_error = str(exc)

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
        if not self.get_state() or self._schedule is None:
            return []
        return [{"id": "MTeamBonusRefresh", "name": "同步 M-Team 时魔与候选",
                 "trigger": self._schedule, "func": self.scheduled}]

    def get_api(self):
        return [{"path": "/" + route, "endpoint": func, "methods": [method], "auth": "bear",
                 "summary": title, "dependencies": [Depends(require_manager)], "response_model": dict} for route, func, method, title in [
            ("status", self.status, "GET", "读取最近一次快照"),
            ("options", self.options, "GET", "读取可选站点和下载器"),
            ("refresh", self.refresh, "POST", "立即同步并预览"),
            ("schedule-preview", self.schedule_preview, "POST", "验证配置并预览下一次运行"),
            ("candidates/add", self.add_candidates, "POST", "手动提交选中的候选种子"),
            ("qb-torrents", self.qb_torrents, "GET", "读取所选 qB 下载器的任务"),
            ("qb-torrents/remove", self.remove_qb_torrent, "POST", "移除本插件托管的 qB 任务")]]

    def schedule_preview(self, payload: SchedulePreview):
        try:
            trigger = schedule_trigger(payload.schedule_mode, payload.interval_minutes, payload.cron)
        except BonusError as exc:
            return {"error": str(exc), "timezone": settings.TZ}
        return {"next_run": next_run(trigger), "timezone": settings.TZ}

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
        snapshot = self.get_data(self._key()) or {}
        revision = snapshot.get("revision") if snapshot.pop("config_revision", None) == self._revision else None
        return {**snapshot, "revision": revision, "enabled": self.get_state(),
                "auto": self._cfg["auto"], "busy": self._lock.locked(), "downloader": self._cfg["downloader"],
                "schedule_error": self._schedule_error, "timezone": settings.TZ,
                "next_run": next_run(self._schedule) if self.get_state() and self._schedule else None}

    def scheduled(self):
        self._run(submit=True)

    def refresh(self):
        self._run(submit=False)
        return self.status()

    def add_candidates(self, selection: CandidateSelection):
        return {"results": self._run(submit=False, selection=selection)}

    def _open_site(self):
        site = next((s for s in SitesHelper().get_indexers()
                     if str(s.get("id")) == str(self._cfg["site"])), None)
        if not site:
            raise BonusError("请在插件配置中选择 M-Team 站点")
        return MTeam(site, settings.PROXY if site.get("proxy") else None, self._stop)

    def _run(self, submit, selection=None):
        if not self.get_state() or not self._lock.acquire(blocking=False):
            if selection:
                raise HTTPException(409, "插件未启用或正在处理其他任务，请稍后重试")
            return
        api = None
        key = self._key()
        snapshot = {}
        results = {}
        try:
            snapshot = self.get_data(key) or {}
            if selection and (selection.revision != snapshot.get("revision")
                              or snapshot.get("config_revision") != self._revision):
                raise HTTPException(409, "候选列表已刷新，请重新选择种子")
            if time.time() < snapshot.get("retry_after", 0):
                if selection:
                    raise HTTPException(429, "站点仍在限流退避，请稍后再试")
                return
            cached = {r["id"]: r for r in snapshot.get("candidates", [])} if selection else None
            api = self._open_site()
            profile = api.post("member/profile")
            uid = str(int(profile["id"]))
            if snapshot.get("uid") != uid:
                snapshot = {}
                if selection:
                    raise HTTPException(409, "M-Team 账号已变化，请重新同步")
            now = time.time()
            params = api.post("tracker/mybonus")["formulaParams"]
            hourly = number(params.get("finalBs"))
            balance = number(profile["memberCount"]["bonus"])
            if hourly is None or balance is None:
                raise BonusError("站点未返回有效的时魔或余额")
            seeds = api.seeding(uid, now)
            snapshot = {"uid": uid, "hourly": hourly, "balance": balance, "seeds": list(seeds.values()),
                        "synced": datetime.now(timezone.utc).isoformat(), "ranked": [], "pending": [],
                        "cursor": snapshot.get("cursor", 0), "error": "", "candidates": []}
            self._evaluate(api, uid, params, seeds, snapshot, now, submit, selection, cached, results)
        except HTTPException:
            raise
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
        if selection:
            return [results.get(ident, self._result(ident, None, "skipped", snapshot.get("error") or "候选不可用"))
                    for ident in dict.fromkeys(selection.ids)]

    def _ledger(self, uid):
        return f"orders_{self._cfg['site']}_{uid}_{self._cfg['downloader']}"

    def _removed_key(self, uid):
        return f"removed_{self._cfg['site']}_{uid}"

    @staticmethod
    def _result(ident, row, state, reason=""):
        return {"id": ident, "title": row["title"] if row else ident, "state": state, "reason": reason}

    def qb_torrents(self):
        """返回所选 qB 下载器的任务及经过托管记录核对的操作权限。"""
        with self._lock:
            try:
                name = self._cfg["downloader"]
                client = Downloader(name)
                tasks = client.qb_tasks()
                snap = self.get_data(self._key()) or {}
                uid = snap.get("uid")
                orders = (self.get_data(self._ledger(uid)) or {}) if uid else {}
                owned = {order["hash"]: order for order in orders.values()}
                rows = []
                for torrent_hash, task in tasks.items():
                    tags = sorted(self._qb_tags(task), key=str.casefold)
                    order = owned.get(torrent_hash) if f"MTeamBonusFlow-{uid}" in tags else None
                    rows.append({"hash": torrent_hash, "title": str(task.get("name") or torrent_hash),
                                 "size": task.get("size") or 0, "progress": task.get("progress") or 0,
                                 "state": str(task.get("state") or ""), "category": task.get("category") or "",
                                 "tags": tags, "deletable": self.get_state() and order is not None,
                                 "hr": bool(order and order.get("hr"))})
                return {"downloader": name, "revision": self._revision, "rows": rows}
            except BonusError as exc:
                return {"error": str(exc), "rows": []}
            except Exception as exc:
                return {"error": f"读取 qB 任务失败（{type(exc).__name__}）", "rows": []}

    @staticmethod
    def _qb_tags(task):
        return {tag.strip() for tag in (task.get("tags") or "").split(",") if tag.strip()}

    def remove_qb_torrent(self, payload: QBRemoval):
        """逐个验证插件记录和当前 qB 标签后执行删除。"""
        if not self._lock.acquire(blocking=False):
            raise HTTPException(409, "插件正在处理其他任务，请稍后重试")
        try:
            if not self.get_state() or self._revision != payload.revision:
                raise HTTPException(409, "插件配置已变化，请重新加载 qB 任务")
            if payload.delete_files and not payload.confirm_files:
                raise HTTPException(422, "请单独确认删除下载文件")
            snap = self.get_data(self._key()) or {}
            uid = snap.get("uid")
            if not uid:
                raise HTTPException(409, "请先同步 M-Team 账号")
            ledger = self._ledger(uid)
            orders = self.get_data(ledger) or {}
            torrent_hash = payload.torrent_hash.lower()
            ident = next((ident for ident, order in orders.items() if order["hash"] == torrent_hash), None)
            client = Downloader(self._cfg["downloader"])
            tasks = client.qb_tasks()
            task = tasks.get(torrent_hash)
            if not ident or not task or f"MTeamBonusFlow-{uid}" not in self._qb_tags(task):
                raise HTTPException(403, "只能移除本插件添加且仍带有托管标签的任务")
            if payload.delete_files:
                client.require_exclusive_files(torrent_hash, tasks)
                # 共享路径检查可能需要多次 RPC。任务集变化时重新确认。
                current = client.qb_tasks()
                fields = ("save_path", "download_path", "content_path", "category", "name")
                if set(current) != set(tasks) or any(
                        tuple(current[h].get(key) for key in fields) != tuple(t.get(key) for key in fields)
                        or str(current[h].get("state")).lower() == "moving" for h, t in tasks.items()):
                    raise BonusError("qB 任务或文件位置已变化，请刷新后重试")
                if f"MTeamBonusFlow-{uid}" not in self._qb_tags(current[torrent_hash]):
                    raise HTTPException(403, "任务的托管标签已变化")
            if not self.get_state():
                raise HTTPException(409, "插件配置已变化，请重新加载 qB 任务")
            removed = self.get_data(self._removed_key(uid)) or {}
            removed[ident] = True
            self.save_data(self._removed_key(uid), removed)
            if not client.remove(torrent_hash, payload.delete_files):
                raise BonusError("qB 未确认移除请求，请刷新任务状态")
            for _ in range(4):
                if torrent_hash not in client.qb_tasks():
                    del orders[ident]
                    self.save_data(ledger, orders)
                    snap["pending"] = [row for row in snap.get("pending", []) if row["id"] != ident]
                    self.save_data(self._key(), snap)
                    return {"state": "removed"}
                if self._stop.wait(0.25):
                    break
            return {"state": "pending", "message": "已请求 qB 移除，等待确认"}
        except BonusError as exc:
            raise HTTPException(409, str(exc)) from exc
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(502, f"qB 操作未确认（{type(exc).__name__}），请刷新任务状态") from exc
        finally:
            self._lock.release()

    def _evaluate(self, api, uid, params, seeds, snapshot, now, submit, selection, cached, results):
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
        limit = int(slots)
        tag = f"MTeamBonusFlow-{uid}"
        ledger = self._ledger(uid)
        orders = self.get_data(ledger) or {}
        duplicates = ledger + "_duplicates"
        known = self.get_data(duplicates) or {}
        removed = self.get_data(self._removed_key(uid)) or {}
        if selection and not cfg["downloader"]:
            raise BonusError("请先在插件配置中选择下载器")
        client = Downloader(cfg["downloader"]) if cfg["downloader"] else None
        inventory = client.inventory() if client else {}
        known = {i: h for i, h in known.items() if h in inventory}
        if client:
            for ident, order in list(orders.items()):
                item = inventory.get(order["hash"])
                if (item is None and (ident in removed or now - order["time"] >= 600)
                        or item is not None and tag not in item[2]):
                    del orders[ident]
                    continue
                if ident not in seeds:
                    snapshot["pending"].append({**order, "progress": item[1] if item else None})
                    total += order["weight"]
                    n += 1
            self.save_data(ledger, orders)
            self.save_data(duplicates, known)
        available, slots = self._capacity(client, inventory, orders, tag, budget_bytes, limit)
        if selection:
            candidates = cached
        else:
            candidates, snapshot["cursor"] = api.candidates(snapshot["cursor"], now)
        rejected = Counter()
        eligible = {}
        for ident, row in candidates.items():
            reason = self._filter_reason(row)
            if ident in seeds or ident in orders or ident in known:
                reason = "已在做种或下载器中"
            weight = formula.weight(row, now, joining=True)
            if reason or weight is None:
                rejected[reason or "缺少收益计算所需的种子信息"] += 1
                if selection and ident in selection.ids:
                    results[ident] = self._result(ident, row, "skipped", reason or "种子信息不完整")
                continue
            gain = formula.marginal(total, n, weight)
            eligible[ident] = dict(row, weight=weight, gain=gain, density=gain / (row["size"] / GIB),
                                   manually_removed=ident in removed)

        auto_pool = [row for ident, row in eligible.items() if ident not in removed]
        picks = rank(auto_pool, formula, total, n, available, slots)
        snapshot.update(candidates=list(eligible.values()), ranked=picks, revision=uuid4().hex,
                        config_revision=self._revision, scanned=len(candidates), eligible=len(eligible),
                        rejected=dict(rejected), available_bytes=max(0, available), available_slots=slots)
        if not client and submit and cfg["auto"]:
            raise BonusError("自动下载需要选择已连接的下载器")
        if not client or not (selection or submit and cfg["auto"]):
            return
        queue = list(dict.fromkeys(selection.ids)) if selection else []
        while (queue if selection else picks):
            ident = queue.pop(0) if selection else picks[0]["id"]
            row = eligible.pop(ident, None)
            if row is None:
                continue
            if self._stop.is_set():
                break
            state, reason = "skipped", ""
            try:
                live = client.inventory()
                available, slots = self._capacity(client, live, orders, tag, budget_bytes, limit)
                if slots == 0:
                    raise BonusError("下载器并发已满")
                if row["size"] > available:
                    raise BonusError("磁盘剩余空间或插件预算不足")
                detail = api.detail(ident)
                reason = self._filter_reason(detail)
                weight = formula.weight(detail, time.time(), joining=True)
                if reason or detail["id"] != ident or detail["size"] != row["size"] or weight is None:
                    raise BonusError(reason or "站点种子信息已变化")
                content = api.content(ident)
                torrent_hash = identify(content, detail["size"])
                live = client.inventory()
                available, slots = self._capacity(client, live, orders, tag, budget_bytes, limit)
                if torrent_hash in live or any(order["hash"] == torrent_hash for order in orders.values()):
                    known[ident] = torrent_hash
                    self.save_data(duplicates, known)
                    raise BonusError("下载器中已有相同种子")
                if slots == 0 or detail["size"] > available:
                    raise BonusError("下载并发或空间已变化")
                if self._stop.is_set():
                    raise BonusError("插件配置已变化")
                gain = formula.marginal(total, n, weight)
                order = dict(row, hash=torrent_hash, time=time.time(), weight=weight,
                             gain=gain, density=gain / (detail["size"] / GIB), hr=detail["hr"])
                orders[ident] = order
                self.save_data(ledger, orders)
                snapshot["pending"].append(dict(order, progress=None))
                total += weight
                n += 1
                available -= detail["size"]
                slots -= 1
                state = "failed"
                if not client.add(content, tag):
                    raise BonusError("下载器尚未确认接单，请刷新检查")
                snapshot["pending"][-1]["progress"] = 0
                if ident in removed:
                    del removed[ident]
                    self.save_data(self._removed_key(uid), removed)
                state, reason = "added", ""
            except RateLimited as exc:
                results[ident] = self._result(ident, row, "failed", str(exc))
                raise
            except BonusError as exc:
                reason = str(exc)
            except Exception as exc:
                state, reason = "failed", f"操作失败（{type(exc).__name__}）"
            results[ident] = self._result(ident, row, state, reason)
            auto_pool = [row for row in auto_pool if row["id"] != ident]
            picks = rank(auto_pool, formula, total, n, available, slots)
        # 保留校验前仍可添加的候选及逐条结果；已提交的任务出现在等待确认中。
        snapshot["candidates"] = [row for row in snapshot["candidates"]
                                  if row["id"] not in orders and row["id"] not in known]
        snapshot["ranked"] = picks
        snapshot["available_bytes"] = max(0, available)
        snapshot["available_slots"] = slots
        snapshot["last_results"] = list(results.values())

    def _filter_reason(self, row):
        if not row["seeders"]:
            return "当前无人做种" if row["seeders"] == 0 else "缺少做种人数"
        if self._cfg["free_only"] and not row["free"]:
            return "非免费或免费已过期"
        if row["hr"] and not self._cfg["allow_hr"]:
            return "H&R 未允许"
        return ""

    @staticmethod
    def _capacity(client, inventory, orders, tag, budget, limit):
        if not client:
            return budget, limit
        pending = [order for order in orders.values() if order["hash"] not in inventory]
        used = sum(size for size, _, tags in inventory.values() if tag in tags)
        reserved = sum(max(0, int(size * (1-progress))) for size, progress, _ in inventory.values())
        busy = sum(progress < 1 for _, progress, _ in inventory.values())
        available = min(budget - used, client.free_bytes() - reserved) - sum(order["size"] for order in pending)
        return available, max(0, limit - busy - len(pending))
