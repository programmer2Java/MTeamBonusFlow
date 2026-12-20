"""下载器状态、加种及仅限 qBittorrent 的任务移除。"""

from pathlib import PurePosixPath, PureWindowsPath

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
        rows = {}
        for t in self._torrents():
            if self.qb:
                key, size, progress = t.hash, t.size, t.progress
                tags = {s.strip() for s in (t.tags or "").split(",") if s.strip()}
            else:
                key, size, progress = t.hashString, t.total_size, t.percent_done
                tags = set(t.labels or [])
            rows[key.lower()] = (int(size), float(progress), tags)
        return rows

    def _torrents(self):
        torrents, error = self.client.get_torrents()
        if error:
            raise BonusError("下载器任务读取失败")
        return torrents

    def qb_tasks(self):
        if not self.qb:
            raise BonusError("请选择 qBittorrent 下载器")
        return {str(t["hash"]).lower(): t for t in self._torrents()}

    def remove(self, torrent_hash, delete_files):
        if not self.qb:
            raise BonusError("请选择 qBittorrent 下载器")
        return self.client.delete_torrents(ids=[torrent_hash], delete_file=delete_files)

    def require_exclusive_files(self, torrent_hash, tasks):
        """仅比较 qB 报告的路径，保守处理迁移中或无法检查的任务。"""
        preferences = self.client.qbc.app_preferences()
        if not isinstance(preferences.get("temp_path_enabled"), bool):
            raise BonusError("无法核对 qB 临时下载目录，请选择仅删除任务")
        temp = preferences.get("temp_path") if preferences["temp_path_enabled"] else None
        if preferences["temp_path_enabled"] and not temp:
            raise BonusError("无法核对 qB 临时下载目录，请选择仅删除任务")
        target = self._file_paths(torrent_hash, tasks[torrent_hash], temp)
        for other_hash, task in tasks.items():
            if other_hash == torrent_hash:
                continue
            if target & self._file_paths(other_hash, task, temp):
                raise BonusError("其他 qB 任务共用下载文件，请选择仅删除任务")

    def _file_paths(self, torrent_hash, task, temp):
        if str(task.get("state") or "").lower() in {"moving", "unknown", ""}:
            raise BonusError("任务路径可能正在变化，请选择仅删除任务")
        files = self.client.get_files(torrent_hash)
        save_path = task.get("save_path")
        if not files or not save_path:
            raise BonusError("无法核对任务文件路径，请选择仅删除任务")
        roots = {save_path}
        if download_path := task.get("download_path"):
            roots.add(download_path)
        if temp and (task.get("progress") or 0) < 1:
            roots.add(temp)
        return {normalized_file_path(root, file.get("name")) for root in roots for file in files}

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

    def add(self, content, tag, extra_tags=()):
        if self.qb:
            result = self.client.add_torrent(content=content, tag=[tag, *extra_tags])
            return result[0] if isinstance(result, tuple) else bool(result)
        return bool(self.client.add_torrent(content=content, labels=[tag]))


def normalized_file_path(directory, name):
    """在 MoviePilot 与 qB 平台不同时也能比较下载器侧的路径。"""
    if not isinstance(directory, str) or not isinstance(name, str) or not name:
        raise BonusError("无法核对任务文件路径，请选择仅删除任务")
    windows = PureWindowsPath(directory)
    path_type = PureWindowsPath if windows.drive else PurePosixPath
    root = path_type(directory)
    child = path_type(name)
    if (not root.is_absolute() or child.anchor or ".." in root.parts or ".." in child.parts
            or not child.parts):
        raise BonusError("无法核对任务文件路径，请选择仅删除任务")
    return (root / child).as_posix().casefold()


def identify(content, expected_size):
    try:
        meta = Torrent.from_string(content)
        if meta.info_hash and meta.total_size == expected_size and expected_size > 0:
            return meta.info_hash.lower()
    except Exception:
        pass
    raise BonusError("种子文件无效或体积与候选不符")
