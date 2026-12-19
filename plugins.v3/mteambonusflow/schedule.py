"""MoviePilot 周期任务与配置预览使用相同的触发器。"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from app.sdk.config import settings

from .bonus import BonusError, number


def schedule_trigger(mode, minutes, cron, start=None):
    zone = ZoneInfo(settings.TZ)
    if mode == "interval":
        minutes = number(minutes)
        if minutes is None or not minutes.is_integer() or not 1 <= minutes <= 1440:
            raise BonusError("运行间隔须为 1–1440 分钟的整数")
        start = (start or datetime.now(zone)) + timedelta(minutes=minutes)
        return IntervalTrigger(minutes=minutes, start_date=start, timezone=zone)
    if mode == "cron":
        try:
            trigger = CronTrigger.from_crontab(cron, timezone=zone)
        except (AttributeError, ValueError):
            raise BonusError("请输入有效的五段 Cron 表达式") from None
        if trigger.get_next_fire_time(None, datetime.now(zone)) is None:
            raise BonusError("该 Cron 表达式没有可运行的时间")
        return trigger
    raise BonusError("请选择有效的调度模式")


def next_run(trigger):
    now = datetime.now(trigger.timezone)
    upcoming = trigger.get_next_fire_time(None, now)
    return upcoming.isoformat(timespec="seconds") if upcoming else None
