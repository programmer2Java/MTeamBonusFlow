"""沿用站点刷流支持的两个下载器和标签接口，只负责添加和读取任务。"""

from torrentool.api import Torrent

from app.sdk.services import DownloaderHelper

from .bonus import BonusError


class Downloader:
    def __init__(self, name):
        helper = DownloaderHelper()
        service = helper.get_service(name=name)
        if not service or service.instance.is_inactive():
            raise BonusError("选择的下载器未连接")
        self.client = service.instance
        self.qb = helper.is_downloader("qbittorrent", service=service)
        if not self.qb and not helper.is_downloader("transmission", service=service):
            raise BonusError("请选择 qBittorrent 或 Transmission")

    def inventory(self):
        torrents, error = self.client.get_torrents()
        if error:
            raise BonusError("下载器任务读取失败")
        rows = {}
        for t in torrents:
            if self.qb:
                key, size, progress = t.hash, t.size, t.progress
                tags = {s.strip() for s in (t.tags or "").split(",")}
            else:
                key, size, progress = t.hashString, t.total_size, t.percent_done
                tags = set(t.labels or [])
            rows[key.lower()] = (int(size), float(progress), tags)
        return rows

    def free_bytes(self):
        # qBittorrent 的 free_space_on_disk 对应默认下载卷，两种客户端均使用默认目录。
        if self.qb:
            free = self.client.qbc.sync_maindata().server_state.get("free_space_on_disk")
        else:
            session = self.client.get_session()
            free = self.client.trc.free_space(session.download_dir) if session else None
        if free is None or int(free) < 0:
            raise BonusError("无法读取下载器默认目录的剩余空间")
        return int(free)

    def add(self, content, tag):
        if self.qb:
            result = self.client.add_torrent(content=content, tag=[tag])
            return result[0] if isinstance(result, tuple) else bool(result)
        return bool(self.client.add_torrent(content=content, labels=[tag]))


def identify(content, expected_size):
    try:
        meta = Torrent.from_string(content)
        if meta.info_hash and meta.total_size == expected_size and expected_size > 0:
            return meta.info_hash.lower()
    except Exception:
        pass
    raise BonusError("种子文件无效或体积与候选不符")
