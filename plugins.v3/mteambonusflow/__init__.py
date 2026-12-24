"""MoviePilot V3 独立 M-Team 刷魔插件。"""

import threading
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Annotated
from unicodedata import normalize
from uuid import uuid4

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field, StrictBool, StringConstraints

from app.db.oper.user import UserOper
from app.schemas.token import TokenPayload
from app.sdk.config import settings
from app.sdk.logging import logger
from app.sdk.network import SitesHelper
from app.sdk.plugin import _PluginBase
from app.sdk.scheduler import add_plugin_once_job
from app.sdk.security import verify_token
from app.sdk.services import DownloaderHelper

from .bonus import BonusError, Formula, GIB, number, rank
from .downloader import Downloader, identify
from .filters import qb_tags, size_limits
from .mteam import MTeam, RateLimited, TorrentUnavailable, normalized_hash, site_root
from .schedule import next_run, schedule_trigger

DEFAULTS = dict(enabled=False, auto=False, free_only=True, allow_hr=False,
                site="", downloader="", budget=100, slots=2, manual_l=None,
                schedule_mode="interval", interval_minutes=5, cron="", qb_tags="", auto_verify=True,
                min_torrent_size=None, min_torrent_unit="MiB", max_torrent_size=None, max_torrent_unit="GiB",
                auto_min_gain=None, prune_preview_enabled=False, prune_min_gain=0.01, prune_after_days=3)


AUTO_VERIFY_LIMIT = 15
VERIFY_RETRY_DELAY = 3600
VERIFY_MAX_ATTEMPTS = 3

TorrentID = Annotated[str, StringConstraints(pattern=r"^[0-9]{1,30}$")]


class CandidateSelection(BaseModel):
    revision: str
    ids: list[TorrentID] = Field(min_length=1, max_length=200)
    allow_paid: StrictBool = False
    qb_tags: str | None = Field(default=None, max_length=2000)


class SeedBatch(BaseModel):
    revision: str


class SeedSelection(SeedBatch):
    id: TorrentID


class QBRemoval(SeedSelection):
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
    plugin_version = "1.2.6"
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
        self._qb_batch = {}

    def init_plugin(self, config=None):
        """停止旧轮次，再切换配置，避免两个下载轮次重叠。"""
        self._stop.set()
        with self._lock:
            self._cfg = {**DEFAULTS, **(config or {})}
            self._stop = threading.Event()
            self._revision = uuid4().hex
            self._schedule = None
            self._schedule_error = ""
            self._qb_batch = {}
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
            ("seeds/qb", self.seed_qb_tasks, "GET", "读取当前做种的 qB 标签"),
            ("seeds/qb/match", self.match_qb_seed, "POST", "核对历史做种的站点哈希"),
            ("seeds/qb/batch", self.qb_batch_status, "GET", "读取批量核验进度"),
            ("seeds/qb/batch", self.start_qb_verification, "POST", "核验全部待匹配的 qB 任务"),
            ("seeds/qb/remove", self.remove_qb_torrent, "POST", "移除已核验的当前做种任务")]]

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
        if not self.get_state() or not self._cfg["prune_preview_enabled"] or not self._seed_snapshot_current(snapshot):
            snapshot.pop("prune_preview", None)
        return {**snapshot, "revision": revision, "enabled": self.get_state(),
                "auto": self._cfg["auto"], "busy": self._lock.locked(), "downloader": self._cfg["downloader"],
                "schedule_error": self._schedule_error, "timezone": settings.TZ, "default_qb_tags": self._cfg["qb_tags"],
                "next_run": next_run(self._schedule) if self.get_state() and self._schedule else None}

    def scheduled(self):
        if revision := self._run(submit=True):
            self._queue_auto_verification(revision)

    def refresh(self):
        if revision := self._run(submit=False):
            self._queue_auto_verification(revision)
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
        synchronized = None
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
                        "cursor": snapshot.get("cursor", 0), "error": "", "candidates": [],
                        "seed_config_revision": self._revision}
            synchronized = self._revision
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
        return synchronized

    def _ledger(self, uid):
        return f"orders_{self._cfg['site']}_{uid}_{self._cfg['downloader']}"

    def _removed_key(self, uid):
        return f"removed_{self._cfg['site']}_{uid}"

    @staticmethod
    def _result(ident, row, state, reason=""):
        return {"id": ident, "title": row["title"] if row else ident, "state": state, "reason": reason}

    def _link_key(self, uid):
        return f"seed_hashes_{self._cfg['site']}_{uid}"

    def _verify_retry_key(self, uid):
        return self._ledger(uid) + "_verify_retry_v2"

    def _clean_verify_retries(self, uid, seeds, orders, links):
        """兼容旧版的退避时间戳，并移除离开做种列表或已核验的条目。"""
        key = self._verify_retry_key(uid)
        saved = self.get_data(key) or {}
        legacy_key = self._ledger(uid) + "_verify_retry"
        legacy = self.get_data(legacy_key) or {}
        entries = {**legacy, **saved}
        now = time.time()
        retries = {}
        for seed in seeds:
            ident = seed["id"]
            entry = entries.get(ident)
            if entry is None or self._seed_hash(seed, orders, links):
                continue
            if isinstance(entry, dict):
                retries[ident] = entry
            elif (until := number(entry)) is not None and until > now:
                retries[ident] = {"attempts": 0, "retry_after": until, "state": "retry"}
        if retries != saved:
            self.save_data(key, retries)
        if legacy:
            self.save_data(legacy_key, {})
        return retries

    @staticmethod
    def _can_verify(retry, automatic, now):
        return retry.get("state") != "verify_abandoned" and (not automatic or retry.get("retry_after", 0) <= now)

    def _clear_verify_retry(self, uid, ident):
        key = self._verify_retry_key(uid)
        retries = self.get_data(key) or {}
        if ident in retries:
            del retries[ident]
            self.save_data(key, retries)

    @staticmethod
    def _seed_hash(seed, orders, verified):
        ident = seed["id"]
        checked = verified.get(ident, {})
        cached = checked.get("hash") if checked.get("size") == seed["size"] else None
        return (normalized_hash(seed.get("info_hash")) or normalized_hash(orders.get(ident, {}).get("hash"))
                or normalized_hash(cached))

    @staticmethod
    def _matches_task(seed, task):
        return bool(task and (task.get("total_size") or task.get("size")) == seed["size"])

    def _seed_snapshot_current(self, snapshot):
        return bool(snapshot.get("uid")) and snapshot.get("seed_config_revision") == self._revision

    @staticmethod
    def _qb_tags(task):
        return {tag.strip() for tag in (task.get("tags") or "").split(",") if tag.strip()}

    @staticmethod
    def _label_key(title, size):
        return " ".join(normalize("NFC", title or "").split()).casefold(), size

    def _label_hints(self, tasks):
        """名称与体积只用于标签预览，绝不作为删种依据。"""
        hints = defaultdict(dict)
        for torrent_hash, task in tasks.items():
            name = task.get("name")
            title_from_path = PurePosixPath((task.get("content_path") or "").replace("\\", "/")).name
            for title in {name, title_from_path} - {None, ""}:
                key = self._label_key(title, task.get("total_size") or task.get("size"))
                hints[key][torrent_hash] = task
        return hints

    def seed_qb_tasks(self):
        """从配置的 qB 中投影做种行，哈希未核验时只显示待核对的标签。"""
        if not self._lock.acquire(blocking=False):
            return {"busy": True}
        try:
            name = self._cfg["downloader"]
            if not name:
                return {"rows": {}}
            client = Downloader(name)
            if not client.qb:
                return {"rows": {}}
            snap = self.get_data(self._key()) or {}
            enabled = self.get_state()
            current = self._seed_snapshot_current(snap)
            rows = {}
            listing = {"downloader": name, "revision": self._revision, "qb": True, "rows": rows,
                       "requires_sync": enabled and not current}
            uid = snap.get("uid")
            if not uid:
                return listing
            tasks = client.qb_tasks()
            orders = self.get_data(self._ledger(uid)) or {}
            verified = self.get_data(self._link_key(uid)) or {}
            retries = self.get_data(self._verify_retry_key(uid)) or {}
            seeds = snap.get("seeds", [])
            hints = self._label_hints(tasks)
            source_counts = Counter(self._label_key(seed["title"], seed["size"]) for seed in seeds)
            valid = enabled and current
            for seed in seeds:
                torrent_hash = self._seed_hash(seed, orders, verified)
                task = tasks.get(torrent_hash)
                if self._matches_task(seed, task):
                    rows[seed["id"]] = {"hash": torrent_hash, "tags": sorted(self._qb_tags(task)),
                                         "deletable": valid, "matched": True,
                                         "hr": bool(seed.get("hr") or orders.get(seed["id"], {}).get("hr"))}
                elif not torrent_hash:
                    key = self._label_key(seed["title"], seed["size"])
                    possible = hints.get(key, {})
                    hint = next(iter(possible.values())) if len(possible) == 1 and source_counts[key] == 1 else None
                    tags = sorted(self._qb_tags(hint)) if hint else []
                    rows[seed["id"]] = {"tags": tags, "matched": False, "can_match": valid,
                                         "hint": hint is not None}
                    entry = retries.get(seed["id"])
                    if isinstance(entry, dict) and entry.get("state") == "verify_abandoned":
                        rows[seed["id"]].update(verify_state="verify_abandoned", verify_reason=entry["reason"])
            return listing
        except BonusError as exc:
            return {"error": str(exc), "rows": {}}
        except Exception as exc:
            return {"error": f"读取做种标签失败（{type(exc).__name__}）", "rows": {}}
        finally:
            self._lock.release()

    def _verification_snapshot(self, revision):
        if not self.get_state() or self._revision != revision:
            raise HTTPException(409, "插件配置已变化，请重新同步")
        snapshot = self.get_data(self._key()) or {}
        if not self._seed_snapshot_current(snapshot):
            raise HTTPException(409, "请先同步当前 M-Team 账号")
        return snapshot

    def _selected_seed(self, payload):
        snapshot = self._verification_snapshot(payload.revision)
        seed = next((row for row in snapshot.get("seeds", []) if row["id"] == payload.id), None)
        if seed is None:
            raise HTTPException(409, "该种子已不在当前做种列表")
        return snapshot, seed

    def qb_batch_status(self):
        return self._qb_batch

    def start_qb_verification(self, payload: SeedBatch):
        return self._queue_qb_batch(payload.revision, automatic=False)

    def _queue_auto_verification(self, revision):
        if not self._cfg["auto_verify"]:
            return
        try:
            self._queue_qb_batch(revision, automatic=True)
        except HTTPException:
            # 已排队、另一个操作在运行或处于限流退避，保留到下轮同步。
            pass

    def _queue_qb_batch(self, revision, automatic):
        if not self._lock.acquire(blocking=False):
            raise HTTPException(409, "插件正在处理其他任务，请稍后重试")
        try:
            if self._qb_batch.get("state") in {"queued", "running"}:
                if automatic:
                    return self._qb_batch
                raise HTTPException(409, "已有核验任务正在运行")
            snap = self._verification_snapshot(revision)
            if time.time() < snap.get("retry_after", 0):
                raise HTTPException(429, "站点仍在限流退避，请稍后再试")
            if not self._cfg["downloader"] or (automatic and snap.get("qb") is False):
                if automatic:
                    return {}
                raise HTTPException(409, "请先选择 qBittorrent 下载器并同步")
            uid = snap["uid"]
            orders = self.get_data(self._ledger(uid)) or {}
            verified = self.get_data(self._link_key(uid)) or {}
            retries = self._clean_verify_retries(uid, snap["seeds"], orders, verified)
            now = time.time()
            waiting = [row for row in snap["seeds"] if not self._seed_hash(row, orders, verified)
                       and self._can_verify(retries.get(row["id"], {}), automatic, now)]
            if not waiting:
                if not automatic:
                    self._qb_batch = {"state": "done", "message": "没有待核验的种子"}
                return self._qb_batch
            self._qb_batch = {"state": "queued", "matched": 0, "failed": 0, "total": len(waiting)}
            try:
                accepted = add_plugin_once_job(
                    self.__class__.__name__, "QBVerification", self._run_qb_batch,
                    "核验 M-Team 做种与 qB 任务", delay_seconds=1,
                    func_kwargs={"revision": revision, "automatic": automatic},
                )
            except Exception:
                accepted = False
            if not accepted:
                self._qb_batch = {"state": "failed", "message": "MoviePilot 未能启动核验任务"}
                raise HTTPException(503, self._qb_batch["message"])
            return self._qb_batch
        finally:
            self._lock.release()

    def _verify_seed(self, api, uid, seed, tasks, links):
        data = api.content(seed["id"], for_verification=True)
        hashes = data if isinstance(data, set) else {identify(data, seed["size"])}
        matched = [digest for digest in hashes if self._matches_task(seed, tasks.get(digest))]
        if len(matched) != 1:
            raise BonusError("选定的 qB 下载器中没有唯一的对应任务，请核对下载器")
        links[seed["id"]] = {"hash": matched[0], "size": seed["size"]}
        self.save_data(self._link_key(uid), links)

    def _run_qb_batch(self, revision, automatic):
        with self._lock:
            if not self.get_state() or self._revision != revision:
                return
            api = None
            snap = {}
            progress = {"state": "running", "total": 0, "matched": 0, "failed": 0}
            errors = Counter()
            self._qb_batch = progress.copy()
            try:
                snap = self._verification_snapshot(revision)
                uid = snap["uid"]
                orders = self.get_data(self._ledger(uid)) or {}
                links = self.get_data(self._link_key(uid)) or {}
                retries = self._clean_verify_retries(uid, snap["seeds"], orders, links)
                now = time.time()
                if now < snap.get("retry_after", 0):
                    raise RateLimited(snap["retry_after"] - now)
                client = Downloader(self._cfg["downloader"])
                if automatic and not client.qb:
                    progress["state"] = "done"
                    return
                tasks = client.qb_tasks()
                retry_key = self._verify_retry_key(uid)
                sizes = {task.get("total_size") or task.get("size") for task in tasks.values()}
                unknown = [row for row in snap["seeds"] if not self._seed_hash(row, orders, links)]
                waiting = [row for row in unknown if row["size"] in sizes
                           and self._can_verify(retries.get(row["id"], {}), automatic, now)]
                waiting.sort(key=lambda row: (row.get("gain") is None, row.get("gain") or 0, row["id"]))
                if automatic:
                    waiting = waiting[:AUTO_VERIFY_LIMIT]
                progress.update(total=len(waiting), remaining=len(unknown))
                if not waiting:
                    progress.update(state="done", message="暂无可核验的任务，已跳过未在 qB 找到对应体积或稍后重试的种子")
                    return
                self._qb_batch = progress.copy()
                api = self._open_site()
                if str(int(api.post("member/profile")["id"])) != uid:
                    raise BonusError("M-Team 账号已变化，请重新同步")
                for seed in waiting:
                    if self._stop.is_set():
                        break
                    ident = seed["id"]
                    try:
                        self._verify_seed(api, uid, seed, tasks, links)
                    except RateLimited:
                        raise
                    except Exception as exc:
                        if self._stop.is_set():
                            break
                        reason = str(exc) if isinstance(exc, BonusError) else f"核验失败（{type(exc).__name__}）"
                        errors[reason] += 1
                        progress["failed"] += 1
                        attempts = retries.get(ident, {}).get("attempts", 0) + 1
                        abandoned = isinstance(exc, TorrentUnavailable) or attempts >= VERIFY_MAX_ATTEMPTS
                        retries[ident] = {"attempts": attempts, "reason": reason,
                                          "state": "verify_abandoned" if abandoned else "retry",
                                          "retry_after": 0 if abandoned else time.time() + VERIFY_RETRY_DELAY}
                        self.save_data(retry_key, retries)
                    else:
                        progress["matched"] += 1
                        progress["remaining"] -= 1
                        if ident in retries:
                            del retries[ident]
                            self.save_data(retry_key, retries)
                    self._qb_batch = {**progress, "errors": dict(errors)}
                progress["state"] = "done"
            except RateLimited as exc:
                retry_after = max(snap.get("retry_after", 0), time.time() + exc.seconds)
                if snap:
                    snap["retry_after"] = retry_after
                    self.save_data(self._key(), snap)
                progress.update(state="paused", message=str(exc), retry_after=retry_after)
            except Exception as exc:
                progress.update(state="failed", message=(str(exc) if isinstance(exc, BonusError)
                                else f"批量核验失败（{type(exc).__name__}）"))
            finally:
                try:
                    if api:
                        api.session.close()
                finally:
                    self._qb_batch = {**progress, "errors": dict(errors)}

    def match_qb_seed(self, payload: SeedSelection):
        """用站点的种子文件核对缺少哈希的历史 qB 任务。"""
        if not self._lock.acquire(blocking=False):
            raise HTTPException(409, "插件正在处理其他任务，请稍后重试")
        api = None
        try:
            snap, seed = self._selected_seed(payload)
            if time.time() < snap.get("retry_after", 0):
                raise HTTPException(429, "站点仍在限流退避，请稍后再试")
            client = Downloader(self._cfg["downloader"])
            tasks = client.qb_tasks()
            if not tasks:
                raise BonusError("当前 qB 下载器没有任务")
            api = self._open_site()
            uid = str(int(api.post("member/profile")["id"]))
            if uid != snap["uid"]:
                raise HTTPException(409, "M-Team 账号已变化，请重新同步")
            self._verify_seed(api, uid, seed, tasks, self.get_data(self._link_key(uid)) or {})
            self._clear_verify_retry(uid, seed["id"])
            return {"matched": True}
        except RateLimited as exc:
            snap["retry_after"] = time.time() + exc.seconds
            self.save_data(self._key(), snap)
            raise HTTPException(429, str(exc)) from exc
        except BonusError as exc:
            raise HTTPException(409, str(exc)) from exc
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(502, f"核对失败（{type(exc).__name__}）") from exc
        finally:
            try:
                if api:
                    api.session.close()
            finally:
                self._lock.release()

    def remove_qb_torrent(self, payload: QBRemoval):
        """按站点种子 ID 与已核对的哈希定位 qB 任务。"""
        if not self._lock.acquire(blocking=False):
            raise HTTPException(409, "插件正在处理其他任务，请稍后重试")
        try:
            snap, seed = self._selected_seed(payload)
            if payload.delete_files and not payload.confirm_files:
                raise HTTPException(422, "请单独确认删除下载文件")
            uid = snap["uid"]
            ledger = self._ledger(uid)
            orders = self.get_data(ledger) or {}
            torrent_hash = payload.torrent_hash.lower()
            ident = seed["id"]
            verified = self.get_data(self._link_key(uid)) or {}
            if torrent_hash != self._seed_hash(seed, orders, verified):
                raise HTTPException(403, "该任务的站点哈希尚未核验")
            client = Downloader(self._cfg["downloader"])
            tasks = client.qb_tasks()
            if not self._matches_task(seed, tasks.get(torrent_hash)):
                raise HTTPException(409, "qB 任务已移除或体积不符，请刷新")
            if payload.delete_files:
                client.require_exclusive_files(torrent_hash, tasks)
                current = client.qb_tasks()
                fields = ("save_path", "download_path", "content_path", "category", "name")
                if set(current) != set(tasks) or any(
                        tuple(current[h].get(key) for key in fields) != tuple(t.get(key) for key in fields)
                        or str(current[h].get("state")).lower() == "moving" for h, t in tasks.items()):
                    raise BonusError("qB 任务或文件位置已变化，请刷新后重试")
            if not self.get_state():
                raise HTTPException(409, "插件配置已变化，请重新同步")
            removed = self.get_data(self._removed_key(uid)) or {}
            removed[ident] = True
            self.save_data(self._removed_key(uid), removed)
            if not client.remove(torrent_hash, payload.delete_files):
                raise BonusError("qB 未确认移除请求，请刷新任务状态")
            for _ in range(4):
                if torrent_hash not in client.qb_tasks():
                    if orders.get(ident, {}).get("hash") == torrent_hash:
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
        ledger = self._ledger(uid)
        orders = self.get_data(ledger) or {}
        links = self.get_data(self._link_key(uid)) or {}
        self._clean_verify_retries(uid, seeds.values(), orders, links)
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
        min_gain = 0 if cfg["auto_min_gain"] in (None, "") else number(cfg["auto_min_gain"])
        if min_gain is None or min_gain < 0:
            raise BonusError("自动入选最低新增时魔须为非负数，或留空")
        duplicates = ledger + "_duplicates"
        known = self.get_data(duplicates) or {}
        removed = self.get_data(self._removed_key(uid)) or {}
        if selection and not cfg["downloader"]:
            raise BonusError("请先在插件配置中选择下载器")
        client = Downloader(cfg["downloader"]) if cfg["downloader"] else None
        limits = size_limits(cfg)
        is_qb = bool(client and client.qb is True)
        snapshot["qb"] = is_qb
        tag_input = selection.qb_tags if selection and selection.qb_tags is not None else cfg["qb_tags"]
        tags = qb_tags(tag_input or "") if is_qb else []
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
        if cfg["prune_preview_enabled"]:
            snapshot["prune_preview"] = self._prune_preview(seeds, orders, links, inventory, tag, now, is_qb)
        available, slots = self._capacity(client, inventory, orders, tag, budget_bytes, limit)
        if selection:
            candidates = cached
        else:
            candidates, snapshot["cursor"] = api.candidates(snapshot["cursor"], now)
        rejected = Counter()
        eligible = {}
        for ident, row in candidates.items():
            reason = self._filter_reason(row, limits)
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

        auto_pool = [row for ident, row in eligible.items() if ident not in removed
                     and (row["free"] or not cfg["free_only"])]
        picks = rank(auto_pool, formula, total, n, available, slots, min_gain=min_gain)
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
                allow_paid = (selection.allow_paid and not row["free"]) if selection else not cfg["free_only"]
                if not row["free"] and not allow_paid:
                    raise BonusError("非免费种子需要确认")
                live = client.inventory()
                available, slots = self._capacity(client, live, orders, tag, budget_bytes, limit)
                if slots == 0:
                    raise BonusError("下载器并发已满")
                if row["size"] > available:
                    raise BonusError("磁盘剩余空间或插件预算不足")
                detail = api.detail(ident)
                reason = self._filter_reason(detail, limits)
                if not detail["free"] and not allow_paid:
                    reason = "免费已过期或非免费状态未确认"
                weight = formula.weight(detail, time.time(), joining=True)
                if reason or detail["id"] != ident or detail["size"] != row["size"] or weight is None:
                    raise BonusError(reason or "站点种子信息已变化")
                gain = formula.marginal(total, n, weight)
                if not selection and (gain <= 0 or gain < min_gain):
                    raise BonusError("预计新增时魔低于自动入选门槛")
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
                accepted = client.add(content, tag, extra_tags=tags) if tags else client.add(content, tag)
                if not accepted:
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
            picks = rank(auto_pool, formula, total, n, available, slots, min_gain=min_gain)
        # 保留校验前仍可添加的候选及逐条结果；已提交的任务出现在等待确认中。
        snapshot["candidates"] = [row for row in snapshot["candidates"]
                                  if row["id"] not in orders and row["id"] not in known]
        snapshot["ranked"] = picks
        snapshot["available_bytes"] = max(0, available)
        snapshot["available_slots"] = slots
        snapshot["last_results"] = list(results.values())

    def _prune_preview(self, seeds, orders, links, inventory, tag, now, is_qb):
        """从当轮做种数据标记拟淘汰种子。"""
        if not is_qb:
            return {"ids": [], "message": "请选择 qBittorrent 下载器后同步"}
        threshold, days = (number(self._cfg[key]) for key in ("prune_min_gain", "prune_after_days"))
        if threshold is None or threshold < 0 or days is None or days < 0:
            return {"ids": [], "message": "淘汰预览的最低贡献和托管天数须为非负数"}
        ids = []
        for ident, order in orders.items():
            seed = seeds.get(ident)
            if not seed or not seed.get("hr_known") or seed.get("hr") or order.get("hr") is not False:
                continue
            gain, added = number(seed.get("gain")), number(order.get("time"))
            if gain is None or not 0 <= gain < threshold or not added or (now - added) / 86400 <= days:
                continue
            digest = normalized_hash(order.get("hash"))
            if not digest or self._seed_hash(seed, {}, links) not in (None, digest):
                continue
            # 托管账本的哈希已在加种时从站点种子文件校验。
            task = inventory.get(digest)
            if task and task[0] == seed["size"] and task[1] >= 1 and tag in task[2]:
                ids.append(ident)
        return {"ids": ids}

    def _filter_reason(self, row, limits):
        minimum, maximum = limits
        if not row["seeders"]:
            return "当前无人做种" if row["seeders"] == 0 else "缺少做种人数"
        if minimum is not None and row["size"] < minimum:
            return "小于单种体积下限"
        if maximum is not None and row["size"] > maximum:
            return "超过单种体积上限"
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
