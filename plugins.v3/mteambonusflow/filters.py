"""候选大小限制与 qB 标签输入。"""

from .bonus import BonusError, GIB, number

UNITS = {"MiB": 1024 ** 2, "GiB": GIB, "TiB": 1024 ** 4}
OWNERSHIP_PREFIX = "MTeamBonusFlow-"


def size_limits(config):
    limits = []
    for prefix in ("min", "max"):
        raw = config[f"{prefix}_torrent_size"]
        if raw in (None, ""):
            limits.append(None)
            continue
        scale = UNITS.get(config[f"{prefix}_torrent_unit"])
        value = number(raw)
        if not scale or value is None or not 1 <= value * scale <= 2 ** 63 - 1:
            raise BonusError("单种体积限制须为大于零的数值")
        limits.append(value * scale)
    minimum, maximum = limits
    if minimum is not None and maximum is not None and minimum > maximum:
        raise BonusError("单种最小体积不能大于最大体积")
    return minimum, maximum


def qb_tags(value):
    tags = list(dict.fromkeys(part.strip() for part in value.replace("，", ",").split(",") if part.strip()))
    if len(tags) > 20 or any(len(tag) > 64 or any(c in tag for c in "\r\n\t\0") for tag in tags):
        raise BonusError("qB 标签最多 20 个，每个最多 64 字符，使用逗号分隔")
    if any(tag.casefold().startswith(OWNERSHIP_PREFIX.casefold()) for tag in tags):
        raise BonusError("qB 自定义标签不能使用插件保留的 MTeamBonusFlow- 前缀")
    return tags
