"""站点与下载器使用脱敏的内存响应，运行时走 V3 插件入口。"""

import copy
import threading
from math import atan, pi
from types import SimpleNamespace
from unittest.mock import Mock
from datetime import datetime

from fastapi import HTTPException

import pytest
from requests import Timeout

from app.plugins import mteambonusflow as plugin
from app.plugins.mteambonusflow.bonus import BonusError, Formula, GIB, WEEK, rank
from app.plugins.mteambonusflow.mteam import MTeam, TorrentUnavailable, torrent

PARAMS = {"tzeroBonus": "4", "nzeroBonus": "7", "bzeroBonus": "50", "lbonus": "250",
          "perseedingBonus": 0.1, "maxseedingBonus": 50, "finalBs": "19.999", "a": 90}


def row(i, size=GIB, seeders=2):
    return torrent({"id": i, "name": "示例" + str(i), "size": str(size), "createdDate": 1,
                    "status": {"seeders": seeders, "discount": "FREE"}}, 10 * WEEK)


@pytest.mark.parametrize("n,count_gain", [(49, 0.1), (50, 0), (51, 0)])
def test_join_and_leave(n, count_gain):
    f = Formula.read(PARAMS)
    total = f.resolve(PARAMS, None, [1] * n)
    w = f.weight(row(1), 10 * WEEK, joining=True)
    assert 0 < w < f.weight(row(1), 10 * WEEK)
    expected = 50 * 2 / pi * (atan((total + w) / 250) - atan(total / 250)) + count_gain
    assert f.marginal(total, n, w) == pytest.approx(expected)


def test_scale_precedence_and_verified_inverse():
    f = Formula.read({})
    base = 50 * 2 / pi * atan(90 / 250) + 0.2
    params = dict(PARAMS, lbonus="{{l_bonus}}", count="2", allBonus=base)
    f.resolve(params, "", [40, 50])
    assert f.scale == pytest.approx(250)
    with pytest.raises(BonusError, match="参数 L"):
        f.resolve(params, None, [40, None])
    f.resolve(params, 500, [40, None])
    assert f.scale == 500
    f.resolve(PARAMS, 500, [40, None])
    assert f.scale == 250


def test_rerank_after_last_count_reward():
    f = Formula.read(PARAMS)
    total = f.resolve(PARAMS, "", [])
    rows = [dict(row(i, size), weight=w) for i, size, w in
            [(1, GIB//100, 0.01), (2, GIB//50, 0.02), (3, GIB, 1.8)]]
    result = rank(rows, f, total, 49, 2*GIB, 2)
    assert [r["id"] for r in result] == ["1", "3"]
    assert rank(rows, f, total, 49, 1, 2) == []


def test_rank_applies_min_gain_before_selecting_by_density():
    formula = Formula.read(PARAMS)
    total = formula.resolve(PARAMS, None, [])
    low = dict(row(1, GIB // 1000), weight=0.05)
    pool = [low, dict(row(2), weight=0)] + [dict(row(i), weight=1.5) for i in range(3, 10)]
    assert rank(pool, formula, total, 51, 200 * GIB, 5)[0]["id"] == "1"
    picks = rank(pool, formula, total, 51, 200 * GIB, 5, min_gain=0.1)
    assert len(picks) == 5
    assert all(pick["gain"] >= 0.1 for pick in picks)
    assert sum(pick["size"] for pick in picks) <= 200 * GIB
    assert [pick["density"] for pick in picks] == sorted((pick["density"] for pick in picks), reverse=True)


def test_account_pagination_and_old_cursor():
    api = MTeam({"domain": "https://kp.m-team.cc", "apikey": "example"}, {}, threading.Event())
    def page(_, json):
        idx = json["pageNumber"]
        return {"data": [{"torrent": {"id": idx}}], "total": 2, "totalPages": 2}
    api.post = Mock(side_effect=page)
    assert set(api.seeding(7, 0)) == {"1", "2"}
    api.post = Mock(side_effect=[page("", {"pageNumber": 1}), {"data": [], "total": 2, "totalPages": 2}])
    with pytest.raises(BonusError, match="分页"):
        api.seeding(7, 0)
    api.post = Mock(side_effect=lambda _, json: {"data": [{"id": json["pageNumber"]}], "totalPages": 8})
    rows, cursor = api.candidates(0, 0)
    assert set(rows) == {"1", "8"} and cursor == 7
    assert api.candidates(cursor, 0)[1] == 6


@pytest.fixture
def runtime(monkeypatch):
    monkeypatch.setattr(plugin._PluginBase, "__init__", lambda _: None)
    db = {}
    site = {"id": 4, "domain": "https://kp.m-team.cc", "apikey": "example"}
    api = Mock()
    api.post.side_effect = lambda path: ({"id": "7", "memberCount": {"bonus": "1234.56"}}
                                         if path == "member/profile" else {"formulaParams": PARAMS})
    api.seeding.return_value = {"9": row(9)}
    api.candidates.return_value = ({"1": row(1), "2": row(2), "3": dict(row(3), hr=True),
                                   "4": dict(row(4), free=False), "5": row(5, seeders=0)}, 6)
    client = Mock()
    client.qb = True
    live = {}
    client.inventory.side_effect = lambda: live.copy()
    client.free_bytes.return_value = 10*GIB
    api.detail.side_effect = row
    api.content.side_effect = lambda ident: ident
    def add(ident, tag, extra_tags=()):
        live[ident] = GIB, 0.5, {tag, *extra_tags}
        return True
    client.add.side_effect = add
    monkeypatch.setattr(plugin, "SitesHelper", lambda: Mock(get_indexers=lambda: [site]))
    monkeypatch.setattr(plugin, "MTeam", lambda *args: api)
    monkeypatch.setattr(plugin, "Downloader", lambda _: client)
    monkeypatch.setattr(plugin, "identify", lambda content, size: content)
    cfg = {"enabled": True, "site": "4", "downloader": "local", "auto": True, "slots": 1, "auto_verify": False}
    def make(**overrides):
        p = plugin.MTeamBonusFlow()
        p.get_data = lambda k: copy.deepcopy(db.get(k))
        p.save_data = lambda k, v: db.update({k: copy.deepcopy(v)})
        p.init_plugin({**cfg, **overrides})
        return p
    return make, api, client, live


def test_refresh_schedule_and_restart(runtime):
    make, api, client, live = runtime
    p = make()
    preview = p.refresh()
    assert preview["hourly"] == 19.999 and preview["balance"] == 1234.56
    assert preview["eligible"] == 3 and preview["seeds"][0]["gain"] > 0
    client.add.assert_not_called()
    p.scheduled()
    assert client.add.call_count == 1
    restarted = make()
    restarted.scheduled()
    assert client.add.call_count == 1 and restarted.status()["pending"][0]["progress"] == .5
    ident = next(iter(live))
    api.seeding.return_value = {ident: row(ident)}
    restarted.refresh()
    assert not restarted.status()["pending"]


def test_automatic_min_gain_rechecks_detail_but_allows_manual_add(runtime):
    make, api, client, _ = runtime
    p = make(auto_min_gain=0.2)
    api.candidates.return_value = ({"1": row(1), "2": row(2, GIB // 1000)}, 0)
    api.detail.side_effect = lambda ident: dict(row(ident), created=plugin.time.time() - 1)

    p.scheduled()
    preview = p.status()
    assert {item["id"] for item in preview["candidates"]} == {"1", "2"}
    assert [item["reason"] for item in preview["last_results"]] == ["预计新增时魔低于自动入选门槛"]
    api.content.assert_not_called()
    client.add.assert_not_called()
    selection = plugin.CandidateSelection(revision=preview["revision"], ids=["1"])
    assert p.add_candidates(selection)["results"][0]["state"] == "added"


def test_prune_preview_uses_current_seeds_and_verified_managed_tasks(runtime):
    make, api, client, inventory = runtime
    p = make(auto=False, allow_hr=True, prune_preview_enabled=True, prune_min_gain=0.5)
    hashes = {str(i): f"{i:040x}" for i in range(10, 19)}
    seeds = {ident: dict(row(ident), hr_known=True) for ident in hashes if ident != "17"}
    seeds["11"]["hr_known"] = False
    seeds["12"]["hr"] = True
    seeds["13"]["info_hash"] = "f" * 40
    seeds["15"]["size"] = 10 * GIB
    api.seeding.return_value = seeds
    orders = {ident: dict(row(ident), hash=digest, time=plugin.time.time() - 4 * 86400, weight=1)
              for ident, digest in hashes.items()}
    orders["14"]["time"] = plugin.time.time() - 86400
    ledger = p._ledger("7")
    p.save_data(ledger, orders)
    for ident, digest in hashes.items():
        inventory[digest] = seeds.get(ident, row(ident))["size"], 1.0, {"MTeamBonusFlow-7"}
    inventory[hashes["16"]] = GIB, 1.0, {"魔力种"}
    inventory[hashes["18"]] = GIB, 0.5, {"MTeamBonusFlow-7"}

    assert p.refresh()["prune_preview"]["ids"] == ["10"]
    p.scheduled()
    assert p.status()["prune_preview"]["ids"] == ["10"]
    assert "10" in p.get_data(ledger)
    client.remove.assert_not_called()
    client.add.assert_not_called()
    assert "prune_preview" not in make(auto=False).status()


def test_qb_cached_labels_require_resync_after_restart(runtime):
    make, api, client, _ = runtime
    torrent_hash = "a" * 40
    api.seeding.return_value = {"9": dict(row(9), info_hash=torrent_hash)}
    client.qb_tasks.return_value = {torrent_hash: {"tags": "收藏", "size": GIB}}
    original = make()
    assert original.seed_qb_tasks()["requires_sync"]
    original.refresh()
    assert original.seed_qb_tasks()["rows"]["9"]["deletable"]

    restarted = make()
    cached = restarted.seed_qb_tasks()
    assert cached["requires_sync"]
    assert cached["rows"]["9"]["tags"] == ["收藏"]
    assert cached["rows"]["9"]["matched"] and not cached["rows"]["9"]["deletable"]
    with pytest.raises(HTTPException, match="请先同步当前 M-Team 账号"):
        restarted.remove_qb_torrent(plugin.QBRemoval(revision=cached["revision"], id="9", torrent_hash=torrent_hash))

    restarted.refresh()
    current = restarted.seed_qb_tasks()
    assert not current["requires_sync"] and current["rows"]["9"]["deletable"]
    client.add.assert_not_called()
    client.remove.assert_not_called()


def test_rate_limit_and_unavailable_scale(runtime):
    make, api, client, _ = runtime
    p = make()
    old = p.refresh()
    api.post.side_effect = BonusError("HTTP 429")
    p.scheduled()
    assert p.status()["synced"] == old["synced"] and p.status()["error"] == "HTTP 429"
    api.post.side_effect = [{"id": 7, "memberCount": {"bonus": 123}}, {"formulaParams": dict(PARAMS, lbonus="")}]
    p.scheduled()
    assert p.status()["hourly"] == 19.999 and "参数 L" in p.status()["error"]
    client.add.assert_not_called()


def test_low_disk_and_existing_external_torrent(runtime):
    make, _, client, live = runtime
    p = make()
    client.free_bytes.return_value = GIB - 1
    p.scheduled()
    client.add.assert_not_called()
    client.free_bytes.return_value = 10 * GIB
    ident = p.refresh()["ranked"][0]["id"]
    live[ident] = GIB, 1, set()
    p.scheduled()
    assert client.add.call_count == 1 and client.add.call_args.args[0] != ident
    assert not live[ident][2]


def test_negative_qb_receipt_and_transmission_tag():
    from app.plugins.mteambonusflow.downloader import Downloader
    client = object.__new__(Downloader)
    client.client = Mock()
    client.qb = True
    client.client.add_torrent.return_value = (False, [])
    assert not client.add(b"d", "test")
    client.qb = False
    assert client.add(b"d", "test")
    client.client.add_torrent.assert_called_with(content=b"d", labels=["test"])


def test_expired_promotion_is_rechecked_before_download(runtime):
    make, api, client, _ = runtime
    p = make()
    first_id = p.refresh()["ranked"][0]["id"]
    api.detail.side_effect = lambda ident: dict(row(ident), free=ident != first_id)
    p.scheduled()
    assert client.add.call_count == 1
    assert client.add.call_args.args[0] != first_id


def test_rate_limit_cooldown_keeps_last_snapshot(runtime):
    make, api, client, _ = runtime
    p = make()
    old = p.refresh()
    api.post.side_effect = plugin.RateLimited(60)
    p.scheduled()
    called = api.post.call_count
    p.refresh()
    assert api.post.call_count == called
    assert p.status()["synced"] == old["synced"]
    assert "限流" in p.status()["error"]
    client.add.assert_not_called()


def test_discount_windows_and_eligibility():
    source = {"id": 42, "category": "1", "team": "9", "status": {
        "promotionRule": {"discount": "FREE", "startTime": 1000, "endTime": 2000,
                          "categories": [1], "teams": ["9"]}}}
    assert torrent(source, 1500)["free"]
    assert not torrent(source, 2000)["free"]
    assert not torrent(dict(source, team="5"), 1500)["free"]
    assert torrent(dict(source, hitAndRun=True), 1500)["hr"]


def test_manual_batch_with_auto_disabled_and_expired_promotion(runtime):
    make, api, client, _ = runtime
    p = make(auto=False)
    preview = p.refresh()
    assert len(preview["candidates"]) == 3 and len(preview["ranked"]) == 1
    client.add.assert_not_called()
    p.scheduled()
    client.add.assert_not_called()
    api.detail.side_effect = lambda ident: dict(row(ident), free=ident != "1")
    request = plugin.CandidateSelection(revision=p.status()["revision"], ids=["1", "2", "2"])
    results = p.add_candidates(request)["results"]
    assert [r["state"] for r in results] == ["skipped", "added"]
    assert "免费" in results[0]["reason"]
    assert client.add.call_count == 1
    assert p.status()["pending"][0]["id"] == "2"
    assert [r["id"] for r in p.status()["candidates"]] == ["1", "4"]


def test_manual_busy_stale_and_downloader_limits(runtime):
    make, _, client, _ = runtime
    p = make(auto=False)
    preview = p.refresh()
    request = plugin.CandidateSelection(revision=preview["revision"], ids=["1"])
    with p._lock, pytest.raises(HTTPException, match="处理其他任务"):
        p.add_candidates(request)
    p.refresh()
    with pytest.raises(HTTPException, match="已刷新"):
        p.add_candidates(request)
    client.free_bytes.return_value = GIB - 1
    report = p.add_candidates(plugin.CandidateSelection(revision=p.status()["revision"], ids=["1"]))
    assert "空间" in report["results"][0]["reason"]
    client.add.assert_not_called()


def test_cron_schedule_and_existing_interval_defaults(runtime):
    make, _, _, _ = runtime
    p = make()
    assert p.get_service()[0]["trigger"].interval.total_seconds() == 300
    assert p.status()["next_run"]
    p = make(schedule_mode="cron", cron="0 9 * * mon-fri")
    schedule = p.get_service()[0]["trigger"]
    next_at = datetime.fromisoformat(p.status()["next_run"])
    assert next_at.hour == 9 and next_at.minute == 0 and next_at.weekday() < 5
    assert str(schedule.timezone) == p.status()["timezone"]
    invalid = p.schedule_preview(plugin.SchedulePreview(schedule_mode="cron", cron="99 9 * * *"))
    assert invalid["error"]
    assert not make(schedule_mode="cron", cron="bad").get_service()
    assert make(interval_minutes=12).get_service()[0]["trigger"].interval.total_seconds() == 720


def test_remove_verified_seeding_torrent_then_manual_readd(runtime):
    make, api, client, live = runtime
    p = make()
    p.scheduled()
    ident = next(iter(live))
    torrent_hash = "a" * 40
    outsider = "b" * 40
    tag = "MTeamBonusFlow-7"
    key = p._ledger("7")
    order = p.get_data(key)[ident]
    p.save_data(key, {ident: dict(order, hash=torrent_hash)})
    live[torrent_hash] = live.pop(ident)
    api.seeding.return_value = {ident: row(ident), "9": row(9)}
    p.refresh()
    tasks = {torrent_hash: {"name": "任务", "tags": f"{tag},收藏", "state": "uploading", "size": GIB},
             outsider: {"name": "别人的任务", "tags": tag, "state": "uploading", "size": GIB}}
    client.qb_tasks.side_effect = lambda: copy.deepcopy(tasks)
    def remove(hash_string, files):
        tasks.pop(hash_string)
        live.pop(hash_string)
        return True
    client.remove.side_effect = remove
    listing = p.seed_qb_tasks()
    assert listing["rows"][ident]["tags"] == sorted([tag, "收藏"])
    assert not listing["rows"]["9"].get("deletable")
    with pytest.raises(HTTPException, match="哈希尚未核验"):
        p.remove_qb_torrent(plugin.QBRemoval(revision=listing["revision"], id=ident, torrent_hash=outsider))
    with pytest.raises(HTTPException, match="单独确认"):
        p.remove_qb_torrent(plugin.QBRemoval(revision=listing["revision"], id=ident, torrent_hash=torrent_hash,
                                            delete_files=True))
    assert p.remove_qb_torrent(plugin.QBRemoval(revision=listing["revision"], id=ident,
                                               torrent_hash=torrent_hash))["state"] == "removed"
    client.remove.assert_called_once_with(torrent_hash, False)
    api.seeding.return_value = {"9": row(9)}
    p.scheduled()
    assert client.add.call_count == 2 and client.add.call_args.args[0] != ident
    assert p.get_data(p._removed_key("7"))[ident]
    live.clear()
    p.init_plugin({**p._cfg, "slots": 2, "auto": False})
    preview = p.refresh()
    assert next(r for r in preview["candidates"] if r["id"] == ident)["manually_removed"]
    assert p.add_candidates(plugin.CandidateSelection(revision=preview["revision"], ids=[ident]))["results"][0]["state"] == "added"
    assert ident not in p.get_data(p._removed_key("7"))


def test_shared_qb_paths_and_unknown_files_block_delete_data():
    from app.plugins.mteambonusflow.downloader import Downloader
    client = object.__new__(Downloader)
    client.qb, client.client = True, Mock()
    client.client.qbc.app_preferences.return_value = {"temp_path_enabled": False}
    tasks = {"a": {"save_path": r"C:\downloads", "state": "uploading"},
             "b": {"save_path": "c:/downloads/", "state": "pausedUP"}}
    client.client.get_files.return_value = [{"name": "Shared/Example.mkv"}]
    with pytest.raises(BonusError, match="共用"):
        client.require_exclusive_files("a", tasks)
    client.client.get_files.side_effect = [[{"name": "A.mkv"}], None]
    with pytest.raises(BonusError, match="无法核对"):
        client.require_exclusive_files("a", tasks)
    client.client.get_files.side_effect = [[{"name": "A.mkv"}], [{"name": "B.mkv"}]]
    client.require_exclusive_files("a", tasks)


def test_paid_candidates_require_confirmation_and_forward_selected_qb_tags(runtime):
    make, api, client, live = runtime
    p = make(auto=False, qb_tags="默认")
    api.detail.side_effect = lambda ident: dict(row(ident), free=ident not in {"1", "4"})
    preview = p.refresh()
    assert {r["id"]: r["free"] for r in preview["candidates"]} == {"1": True, "2": True, "4": False}
    assert all(r["free"] for r in preview["ranked"])
    request = plugin.CandidateSelection(revision=preview["revision"], ids=["4"])
    assert p.add_candidates(request)["results"][0]["reason"] == "非免费种子需要确认"
    client.add.assert_not_called()
    request = plugin.CandidateSelection(revision=p.status()["revision"], ids=["1", "4"],
                                        allow_paid=True, qb_tags="精选，测试,精选")
    results = p.add_candidates(request)["results"]
    assert [r["state"] for r in results] == ["skipped", "added"]
    assert "免费已过期" in results[0]["reason"]
    assert live["4"][2] == {"MTeamBonusFlow-7", "精选", "测试"}


def test_auto_uses_default_tags_and_checks_size_at_insertion(runtime):
    make, api, client, live = runtime
    p = make(qb_tags="刷魔", min_torrent_size=512, max_torrent_size=1)
    api.candidates.return_value = ({"1": row(1, size=GIB//4), "2": row(2), "4": row(4, size=2 * GIB)}, 6)
    preview = p.refresh()
    assert [r["id"] for r in preview["candidates"]] == ["2"]
    assert preview["rejected"]["超过单种体积上限"] == 1
    assert preview["rejected"]["小于单种体积下限"] == 1
    api.detail.side_effect = lambda ident: row(ident, size=2*GIB)
    p.scheduled()
    client.add.assert_not_called()
    assert p.status()["last_results"][0]["reason"] == "超过单种体积上限"
    api.detail.side_effect = row
    p.scheduled()
    assert live["2"][2] == {"MTeamBonusFlow-7", "刷魔"}


def test_seed_hash_before_removal_of_historical_torrent(runtime):
    make, api, client, _ = runtime
    p = make(auto=False)
    old = row(9)
    tracker_hash = "a" * 40
    tasks = {tracker_hash: {"name": old["title"], "tags": "旧种,收藏", "total_size": GIB,
                            "tracker": ""}}
    client.qb_tasks.side_effect = lambda: dict(tasks)
    p.refresh()
    listing = p.seed_qb_tasks()
    assert listing["rows"]["9"]["tags"] == ["收藏", "旧种"]
    assert listing["rows"]["9"]["hint"]
    assert not listing["rows"]["9"]["matched"]
    payload = plugin.QBRemoval(revision=listing["revision"], id="9", torrent_hash=tracker_hash)
    with pytest.raises(HTTPException, match="哈希尚未核验"):
        p.remove_qb_torrent(payload)
    api.content.side_effect = lambda _, **kwargs: {tracker_hash}
    assert p.match_qb_seed(plugin.SeedSelection(revision=listing["revision"], id="9"))["matched"]
    assert p.seed_qb_tasks()["rows"]["9"]["deletable"]
    client.remove.side_effect = lambda h, _: bool(tasks.pop(h))
    assert p.remove_qb_torrent(payload)["state"] == "removed"
    assert p.get_data(p._removed_key("7"))["9"]


def test_public_site_hash_identifies_qb_even_after_rename(runtime):
    make, api, client, _ = runtime
    p = make(auto=False)
    h = "be" * 20
    api.seeding.return_value = {"9": dict(row(9), info_hash=h.upper())}
    p.refresh()
    client.qb_tasks.return_value = {h: {"name": "重命名", "tags": "旧种", "total_size": GIB, "size": GIB//2}}
    assert p.seed_qb_tasks()["rows"]["9"]["deletable"]
    client.qb_tasks.return_value[h]["total_size"] = 2*GIB
    assert "9" not in p.seed_qb_tasks()["rows"]


def mt_download_api(token_url):
    api = MTeam({"domain": "https://kp.m-team.cc", "apikey": "example"}, {}, threading.Event())
    api.post = Mock(return_value=token_url)
    return api


def mt_response(status, location=None, content=b""):
    from requests import Response
    response = Response()
    response.status_code = status
    response._content = content
    response._content_consumed = True
    if location is not None:
        response.headers["Location"] = location
    return response


def test_mteam_download_follows_public_cdn_without_api_key():
    api = mt_download_api("https://api.m-team.cc/api/rss/dlv2?sign=fixture")
    data = b"d8:announce9:fixture.ze"
    api.session.get = Mock(side_effect=[
        mt_response(302, "https://fr1.halomt.com/download?sign=fixture"),
        mt_response(302, "../download-file"),
        mt_response(200, content=data),
    ])
    assert api.content("42") == data
    assert [call.args[0] for call in api.session.get.call_args_list] == [
        "https://api.m-team.cc/api/rss/dlv2?sign=fixture",
        "https://fr1.halomt.com/download?sign=fixture",
        "https://fr1.halomt.com/download-file",
    ]
    for call in api.session.get.call_args_list:
        assert "x-api-key" not in call.kwargs["headers"]
        assert call.kwargs["allow_redirects"] is False


@pytest.mark.parametrize("destination", [
    "https://unrelated.example/download", "https://halomt.com.unrelated.example/download",
    "https://username@fr1.halomt.com/download", "http://fr1.halomt.com/download",
])
def test_mteam_ignores_unrecognized_download_redirects(destination):
    api = mt_download_api("https://api.m-team.cc/api/rss/dlv2?sign=fixture")
    api.session.get = Mock(return_value=mt_response(302, destination))
    with pytest.raises(BonusError, match="未识别"):
        api.content("42")
    api.session.get.assert_called_once()


def test_mteam_magnet_only_establishes_verification_identity():
    v1 = "ab" * 20
    v2 = "bc" * 32
    api = mt_download_api("https://api.m-team.cc/api/rss/dlv2?sign=fixture")
    api.session.get = Mock(return_value=mt_response(302, f"magnet:?xt=urn:btih:{v1}&xt=urn:btmh:1220{v2}"))
    assert api.content("42", for_verification=True) == {v1, v2}
    with pytest.raises(BonusError, match="种子文件"):
        api.content("42")
    assert api.session.get.call_count == 2


@pytest.mark.parametrize("status", [200, 404])
def test_empty_and_missing_verification_downloads_are_terminal(status):
    api = mt_download_api("https://api.m-team.cc/api/rss/dlv2?sign=fixture")
    api.session.get = Mock(return_value=mt_response(status))
    with pytest.raises(TorrentUnavailable):
        api.content("42", for_verification=True)


def test_missing_verification_token_is_terminal():
    api = MTeam({"domain": "https://kp.m-team.cc", "apikey": "example"}, {}, threading.Event())
    api.session.post = Mock(return_value=mt_response(404))
    with pytest.raises(TorrentUnavailable, match="404"):
        api.content("42", for_verification=True)
    with pytest.raises(TorrentUnavailable, match="为空"):
        mt_download_api(None).content("42", for_verification=True)


def test_hr_requires_an_explicit_negative_site_flag_for_prune_preview():
    missing = torrent({"id": 1}, 0)
    safe = torrent({"id": 1, "status": {"hitAndRun": False}}, 0)
    restricted = torrent({"id": 1, "hr": True, "status": {"hitAndRun": False}}, 0)
    assert not missing["hr_known"]
    assert safe["hr_known"] and not safe["hr"]
    assert restricted["hr"]


def test_ambiguous_qb_label_hints_are_suppressed(runtime):
    make, api, client, _ = runtime
    p = make(auto=False)
    p.refresh()
    row_a = {"name": "示例9", "size": GIB, "tags": "一"}
    row_b = {"name": "重命名", "content_path": r"C:\downloads\示例9", "size": GIB, "tags": "二"}
    client.qb_tasks.return_value = {"a" * 40: row_a, "b" * 40: row_b}
    assert p.seed_qb_tasks()["rows"]["9"]["tags"] == []
    client.qb_tasks.return_value = {"b" * 40: row_b}
    assert p.seed_qb_tasks()["rows"]["9"]["tags"] == ["二"]
    api.seeding.return_value = {"9": row(9), "8": dict(row(8), title="示例9")}
    p.refresh()
    assert p.seed_qb_tasks()["rows"]["9"]["tags"] == []


@pytest.fixture
def queue_jobs(monkeypatch):
    jobs = []
    def queue(pid, job_id, func, name, delay_seconds, func_kwargs):
        assert pid == "MTeamBonusFlow" and job_id == "QBVerification"
        jobs.append((func, func_kwargs))
        return True
    monkeypatch.setattr(plugin, "add_plugin_once_job", queue)
    return jobs


def test_automatic_qb_verification_advances_across_syncs(runtime, queue_jobs, monkeypatch):
    make, api, client, _ = runtime
    p = make(auto=False, auto_verify=True)
    monkeypatch.setattr(plugin, "AUTO_VERIFY_LIMIT", 1)
    hashes = {"8": "a" * 40, "9": "b" * 40}
    api.seeding.return_value = {"8": row(8), "9": row(9)}
    api.content.side_effect = lambda ident, **_: {hashes[ident]}
    client.qb_tasks.return_value = {h: {"size": GIB, "tags": "自动核验"} for h in hashes.values()}
    p.refresh()
    assert len(queue_jobs) == 1 and p.qb_batch_status()["state"] == "queued"
    p.refresh()
    assert len(queue_jobs) == 1
    fn, kwargs = queue_jobs.pop(0)
    fn(**kwargs)
    assert p.qb_batch_status()["matched"] == 1
    assert p.qb_batch_status()["remaining"] == 1
    p.scheduled()
    fn, kwargs = queue_jobs.pop(0)
    fn(**kwargs)
    assert p.qb_batch_status()["remaining"] == 0
    assert set(p.get_data(p._link_key("7"))) == {"8", "9"}
    assert api.content.call_count == 2
    p.scheduled()
    assert not queue_jobs
    client.add.assert_not_called()
    client.remove.assert_not_called()


def test_batch_rate_limit_keeps_verified_items_and_recovers(runtime, queue_jobs, monkeypatch):
    make, api, client, _ = runtime
    p = make(auto=False)
    hashes = {"8": "a" * 40, "9": "b" * 40}
    api.seeding.return_value = {"8": row(8), "9": row(9)}
    api.content.side_effect = [{hashes["8"]}, plugin.RateLimited(60)]
    client.qb_tasks.return_value = {h: {"size": GIB} for h in hashes.values()}
    p.refresh()
    assert not queue_jobs
    batch = plugin.SeedBatch(revision=p._revision)
    p.start_qb_verification(batch)
    with pytest.raises(HTTPException, match="已有核验"):
        p.start_qb_verification(batch)
    fn, kwargs = queue_jobs.pop(0)
    fn(**kwargs)
    assert p.qb_batch_status()["state"] == "paused"
    assert p.qb_batch_status()["matched"] == 1
    assert set(p.get_data(p._link_key("7"))) == {"8"}
    assert not p.get_data(p._verify_retry_key("7"))
    with pytest.raises(HTTPException, match="仍在限流"):
        p.start_qb_verification(batch)
    snap = p.get_data(p._key())
    snap["retry_after"] = 0
    p.save_data(p._key(), snap)
    api.content.side_effect = lambda ident, **_: {hashes[ident]}
    p.start_qb_verification(batch)
    fn, kwargs = queue_jobs.pop(0)
    fn(**kwargs)
    assert p.qb_batch_status()["matched"] == 1
    assert api.content.call_count == 3


def test_auto_verification_skips_nonlocal_sizes_and_cools_down_failed_rows(runtime, queue_jobs):
    make, api, client, _ = runtime
    p = make(auto=False, auto_verify=True)
    api.seeding.return_value = {"8": row(8), "9": row(9, 2 * GIB)}
    api.content.side_effect = lambda ident, **_: {"a" * 40}
    client.qb_tasks.return_value = {"b" * 40: {"size": GIB}}
    p.refresh()
    fn, kwargs = queue_jobs.pop(0)
    fn(**kwargs)
    assert p.qb_batch_status()["total"] == 1 and p.qb_batch_status()["failed"] == 1
    api.content.assert_called_once_with("8", for_verification=True)
    p.scheduled()
    if queue_jobs:
        fn, kwargs = queue_jobs.pop(0)
        fn(**kwargs)
    assert api.content.call_count == 1


def test_legacy_verify_retry_is_cleaned_during_sync(runtime):
    make, _, _, _ = runtime
    p = make(auto=False)
    key = p._ledger("7") + "_verify_retry"
    now = plugin.time.time()
    p.save_data(key, {"9": now - 3 * 86400, "404": now + 3600})
    p.refresh()
    assert p.get_data(key) == {}
    p.save_data(key, {"9": now + 3600})
    p.refresh()
    assert p.get_data(key) == {}
    assert p.get_data(p._verify_retry_key("7")) == {
        "9": {"attempts": 0, "retry_after": now + 3600, "state": "retry"}
    }


@pytest.mark.parametrize("failure,attempt_limit", [(Timeout("network"), 3), (TorrentUnavailable("HTTP 404"), 1)])
def test_qb_verification_abandons_then_allows_explicit_retry(runtime, queue_jobs, monkeypatch, failure, attempt_limit):
    make, api, client, _ = runtime
    p = make(auto=False, auto_verify=True)
    clock = SimpleNamespace(now=plugin.time.time())
    monkeypatch.setattr(plugin, "time", SimpleNamespace(time=lambda: clock.now))
    digest = "c" * 40
    client.qb_tasks.return_value = {digest: {"size": GIB}}
    api.content.side_effect = failure

    for attempts in range(1, attempt_limit + 1):
        p.scheduled()
        job, kwargs = queue_jobs.pop(0)
        job(**kwargs)
        saved = p.get_data(p._verify_retry_key("7"))["9"]
        assert saved["attempts"] == attempts
        assert saved["state"] == ("retry" if attempts < attempt_limit else "verify_abandoned")
        clock.now += plugin.VERIFY_RETRY_DELAY + 1
        p = make(auto=False, auto_verify=True)

    p.refresh()
    assert not queue_jobs
    assert p.seed_qb_tasks()["rows"]["9"]["verify_state"] == "verify_abandoned"
    assert p.start_qb_verification(plugin.SeedBatch(revision=p._revision))["state"] == "done"
    assert api.content.call_count == attempt_limit

    api.content.side_effect = lambda *args, **kwargs: {digest}
    assert p.match_qb_seed(plugin.SeedSelection(revision=p._revision, id="9"))["matched"]
    assert p.get_data(p._verify_retry_key("7")) == {}
    assert p.seed_qb_tasks()["rows"]["9"]["matched"]
