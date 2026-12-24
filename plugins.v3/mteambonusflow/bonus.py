"""M-Team 基础时魔模型。体积按站点显示的二进制 GB，时间按周。"""

from dataclasses import dataclass
from math import atan, expm1, isclose, isfinite, log, pi, sqrt, tan

GIB = 1024 ** 3
WEEK = 7 * 86400


class BonusError(ValueError):
    """可以直接显示给用户的失败原因。"""


def number(value):
    try:
        n = float(value)
        return n if isfinite(n) else None
    except (ValueError, TypeError, OverflowError):
        return None


@dataclass
class Formula:
    t0: float
    n0: float
    b0: float
    per: float
    cap: int
    scale: float = 0
    source: str = ""
    factor: float = 1.0

    @classmethod
    def read(cls, params):
        keys = (("tzeroBonus", 4), ("nzeroBonus", 7), ("bzeroBonus", 50),
                ("perseedingBonus", 0.1), ("maxseedingBonus", 50))
        values = [number(params.get(key, default)) for key, default in keys]
        if any(v is None for v in values):
            raise BonusError("站点公式参数无效")
        t0, n0, b0, per, cap = values
        if t0 <= 0 or n0 <= 1 or b0 <= 0 or per < 0 or cap < 0 or not cap.is_integer():
            raise BonusError("站点公式参数超出范围")
        return cls(t0, n0, b0, per, int(cap))

    def weight(self, row, now, joining=False):
        count, created = row["seeders"], row["created"]
        if count is None or created is None or created > now or row["size"] <= 0 or count < 1:
            return None
        age = (now - created) / WEEK
        scarcity = 1 + sqrt(2) * 10 ** (-(count + int(joining) - 1) / (self.n0 - 1))
        return -expm1(-log(10) * age / self.t0) * row["size"] / GIB * scarcity

    def resolve(self, params, manual, weights):
        n = len(weights)
        complete = all(x is not None for x in weights)
        total = number(params.get("a"))
        summed = sum(weights) if complete else None
        if total is None:
            total = summed
        if total is None or total < 0:
            raise BonusError("缺少账号总 A 值，且做种明细不足以重建")
        for value, source in [(params.get("lbonus"), "站点"), (manual, "手动")]:
            scale = number(value)
            if scale is not None and scale > 0:
                self.scale, self.source = scale, source
                return total
        basic = number(params.get("allBonus"))
        component = basic - self.count_bonus(n) if basic is not None else None
        if (complete and number(params.get("count")) == n and total > 0
                and isclose(total, summed, rel_tol=0.01, abs_tol=0.001)
                and component is not None and 0.001 < component < self.b0 - 0.001):
            self.scale = total / tan(component * pi / (2 * self.b0))
            self.source = "基础奖励反推"
            return total
        raise BonusError("无法核实公式参数 L，请在配置中填写站点有效值")

    def count_bonus(self, n):
        return self.per * min(n, self.cap)

    def marginal(self, total, n, weight):
        # atan 差的等价形式，在账号接近封顶时仍可区分小种子。
        delta = atan((weight / self.scale) / (1 + total / self.scale * ((total + weight) / self.scale)))
        return self.factor * (self.b0 * 2 / pi * delta + self.count_bonus(n + 1) - self.count_bonus(n))


def rank(rows, formula, total, n, available, slots, min_gain=0):
    """逐个占用预算并重算后续增益；只返回本轮能容纳的候选。"""
    pool = list(rows)
    selected = []
    while pool and len(selected) < slots:
        affordable = [r for r in pool if r["size"] <= available]
        if not affordable:
            break
        def score(row):
            gain = formula.marginal(total, n, row["weight"])
            return gain / (row["size"] / GIB), gain, row["id"]
        scores = [(*score(row), row) for row in affordable]
        best = max((entry for entry in scores if entry[1] > 0 and entry[1] >= min_gain),
                   key=lambda entry: entry[:3], default=None)
        if best is None:
            break
        density, gain, _, row = best
        selected.append(dict(row, gain=gain, density=density))
        pool.remove(row)
        total += row["weight"]
        n += 1
        available -= row["size"]
    return selected
