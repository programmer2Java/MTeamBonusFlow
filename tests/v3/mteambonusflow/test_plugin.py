"""站点与下载器使用脱敏的内存响应，运行时走 V3 插件入口。"""

import copy
import threading
from math import atan, pi
from unittest.mock import Mock

import pytest

from app.plugins import mteambonusflow as plugin
from app.plugins.mteambonusflow.bonus import BonusError, Formula, GIB, WEEK, rank
from app.plugins.mteambonusflow.mteam import MTeam, torrent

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
    db = {}
    site = {"id": 4, "domain": "https://kp.m-team.cc", "apikey": "example"}
    api = Mock()
    api.post.side_effect = lambda path: ({"id": "7", "memberCount": {"bonus": "1234.56"}}
                                         if path == "member/profile" else {"formulaParams": PARAMS})
    api.seeding.return_value = {"9": row(9)}
    api.candidates.return_value = ({"1": row(1), "2": row(2), "3": dict(row(3), hr=True),
                                   "4": dict(row(4), free=False), "5": row(5, seeders=0)}, 6)
    client = Mock()
    live = {}
    client.inventory.side_effect = lambda: live.copy()
    client.free_bytes.return_value = 10*GIB
    api.detail.side_effect = row
    api.content.side_effect = lambda ident: ident
    def add(ident, tag):
        live[ident] = GIB, 0.5, {tag}
        return True
    client.add.side_effect = add
    monkeypatch.setattr(plugin, "SitesHelper", lambda: Mock(get_indexers=lambda: [site]))
    monkeypatch.setattr(plugin, "MTeam", lambda *args: api)
    monkeypatch.setattr(plugin, "Downloader", lambda _: client)
    monkeypatch.setattr(plugin, "identify", lambda content, size: content)
    cfg = {"enabled": True, "site": "4", "downloader": "local", "auto": True, "slots": 1}
    def make():
        p = plugin.MTeamBonusFlow()
        p.get_data = lambda k: copy.deepcopy(db.get(k))
        p.save_data = lambda k, v: db.update({k: copy.deepcopy(v)})
        p.init_plugin(cfg)
        return p
    return make, api, client, live


def test_refresh_schedule_and_restart(runtime):
    make, api, client, live = runtime
    p = make()
    preview = p.refresh()
    assert preview["hourly"] == 19.999 and preview["balance"] == 1234.56
    assert preview["eligible"] == 2 and preview["seeds"][0]["gain"] > 0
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
