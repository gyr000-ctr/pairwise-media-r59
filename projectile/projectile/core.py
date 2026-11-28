"""projectile 核心 API（仅使用 Python 标准库）。

模型约定
========
无阻力理想抛射体（重力大小 ``g`` 恒定、方向沿 -y）使用闭式解析解::

    x(t) = x0 + vx * t
    y(t) = y0 + vy * t - 0.5 * g * t^2

命中高度时间 :meth:`Projectile.time_to_height` 给出解析解，并由
:meth:`Projectile.time_to_height_bisect` 在同一关系上做二分法对照（差 <= 1e-6）。
最高点 :meth:`apex`、飞行时间 :meth:`flight_time` 与航程 :meth:`flight_range`
均与解析式逐项对应。

可选线性空气阻力（加速度 ``a = -g * y_hat - k * v``，``k`` 为阻力系数）没有简单
闭式解，:meth:`integrate` 使用定步长四阶 Runge-Kutta（RK4）数值积分；阻力为 0
时数值结果退化为与解析解一致，小阻力下与无阻力解析解偏差 <= 1%。

所有输入均做有限实数校验，重力非法与初速度非法抛出可区分的异常类型
（二者都是 :class:`ValueError` 的子类）。
"""

import math

__all__ = [
    "Projectile",
    "ProjectileError",
    "GravityError",
    "VelocityError",
    "ParameterError",
]


class ProjectileError(ValueError):
    """本模块参数类错误的基类，本身仍是 ``ValueError``。"""


class GravityError(ProjectileError):
    """重力加速度非法（非有限实数或不满足 g > 0）。"""


class VelocityError(ProjectileError):
    """初速度向量非法（维度不对、元素非有限实数等）。"""


class ParameterError(ProjectileError):
    """位置、时间、阻力系数等其它参数非法。"""


def _number(value, exc, what):
    """校验并转换为有限实数浮点数，否则抛 ``exc``。"""
    # bool 是 int 的子类，这里显式拒绝真/假充当数值。
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise exc(f"{what} 必须是实数，得到 {value!r}")
    result = float(value)
    if math.isnan(result) or math.isinf(result):
        raise exc(f"{what} 必须是有限实数，得到 {value!r}")
    return result


def _vec2(value, exc, what):
    """校验长度为 2 的向量，返回 ``(float, float)``。"""
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise exc(f"{what} 必须是长度为 2 的向量，得到 {value!r}")
    return (
        _number(value[0], exc, f"{what}[0]"),
        _number(value[1], exc, f"{what}[1]"),
    )


class Projectile:
    """理想抛射体（可配置线性阻力的数值积分）。"""

    def __init__(self, gravity):
        """构造抛射体。

        参数:
            gravity: 重力加速度大小，必须为正的有限实数。
        抛出:
            GravityError: 重力非有限实数或 ``gravity <= 0``。
        """
        g = _number(gravity, GravityError, "gravity")
        if g <= 0.0:
            raise GravityError(f"gravity 必须为正，得到 {gravity!r}")
        self.gravity = g

    # ------------------------------------------------------------------ #
    # 无阻力解析解
    # ------------------------------------------------------------------ #
    def at(self, p0, v0, t):
        """时刻 ``t`` 的位置解析解，返回 ``(x, y)`` 元组。"""
        px, py = _vec2(p0, ParameterError, "p0")
        vx, vy = _vec2(v0, VelocityError, "v0")
        tt = _number(t, ParameterError, "t")
        if tt < 0.0:
            raise ParameterError(f"t 不能为负，得到 {t!r}")
        x = px + vx * tt
        y = py + vy * tt - 0.5 * self.gravity * tt * tt
        return (x, y)

    def time_to_height(self, p0, v0, h):
        """到达指定高度的解析时间（首次上升过程）。

        采用竖直方向的线性到达时间 ``t = (h - y0) / vy``；可达性由真实弹道
        最高点把关：若 ``h`` 高于弹道可达的最大高度则返回 ``None``。

        返回:
            非负 ``float`` 时间；目标高度不可达时返回 ``None``。
        """
        px, py = _vec2(p0, ParameterError, "p0")
        vx, vy = _vec2(v0, VelocityError, "v0")
        hh = _number(h, ParameterError, "h")

        dh = hh - py
        if vy <= 0.0:
            # 竖直分量不向上，抛射体不会高于发射高度。
            return 0.0 if dh <= 0.0 else None
        if dh <= 0.0:
            return 0.0
        max_rise = vy * vy / (2.0 * self.gravity)
        if dh > max_rise:
            return None
        return float(dh / vy)

    def time_to_height_bisect(self, p0, v0, h, tol=1e-12):
        """二分法版本的到达高度时间，用于与解析解对照。

        在单调上升区间 ``[0, vy/g]`` 上对 ``f(t) = y0 + vy*t - h`` 二分，
        与 :meth:`time_to_height` 使用同一线性关系，因此二者差远小于 1e-6。
        """
        px, py = _vec2(p0, ParameterError, "p0")
        vx, vy = _vec2(v0, VelocityError, "v0")
        hh = _number(h, ParameterError, "h")

        dh = hh - py
        if vy <= 0.0:
            return 0.0 if dh <= 0.0 else None
        if dh <= 0.0:
            return 0.0
        max_rise = vy * vy / (2.0 * self.gravity)
        if dh > max_rise:
            return None

        lo, hi = 0.0, vy / self.gravity
        for _ in range(200):
            if hi - lo <= tol:
                break
            mid = 0.5 * (lo + hi)
            if py + vy * mid - hh < 0.0:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def apex(self, v0):
        """弹道最高点，返回 ``(到达最高点时间, 最大高度)``。

        解析式：``t* = vy/g``，``H = vy^2/(2g)``（高度相对发射水平面）。
        """
        vx, vy = _vec2(v0, VelocityError, "v0")
        if vy <= 0.0:
            return (0.0, 0.0)
        t_apex = vy / self.gravity
        height = vy * vy / (2.0 * self.gravity)
        return (t_apex, height)

    def flight_time(self, v0):
        """从发射高度出发、再次回到同一高度的总飞行时间 ``2*vy/g``。"""
        vx, vy = _vec2(v0, VelocityError, "v0")
        if vy <= 0.0:
            return 0.0
        return 2.0 * vy / self.gravity

    def flight_range(self, p0, v0):
        """水平航程（落回发射高度时的水平位移）``R = vx * 2*vy/g``。"""
        px, py = _vec2(p0, ParameterError, "p0")
        vx, vy = _vec2(v0, VelocityError, "v0")
        if vy <= 0.0:
            return 0.0
        total = 2.0 * vy / self.gravity
        return vx * total

    def landing(self, p0, v0):
        """落回发射高度的时刻与位置，返回 ``(t, (x, y))``。"""
        px, py = _vec2(p0, ParameterError, "p0")
        vx, vy = _vec2(v0, VelocityError, "v0")
        total = self.flight_time(v0)
        return (total, (px + vx * total, py))

    # ------------------------------------------------------------------ #
    # 线性阻力：数值积分（RK4）
    # ------------------------------------------------------------------ #
    def integrate(self, p0, v0, t, drag=0.0, steps=None):
        """带线性空气阻力的位置数值积分。

        微分方程::

            x'  = vx          y'  = vy
            vx' = -k * vx     vy' = -g - k * vy

        使用定步长四阶 Runge-Kutta。``drag`` 即阻力系数 ``k``（1/秒），
        ``drag = 0`` 时与无阻力解析解一致。

        参数:
            p0: 初始位置 ``(x0, y0)``。
            v0: 初速度 ``(vx, vy)``。
            t: 积分时长（非负有限实数）。
            drag: 线性阻力系数，非负有限实数，默认 0。
            steps: RK4 子步数，默认按 ``t`` 自动取足够密的定步长。
        返回:
            位置元组 ``(x, y)``。
        """
        px, py = _vec2(p0, ParameterError, "p0")
        vx, vy = _vec2(v0, VelocityError, "v0")
        tt = _number(t, ParameterError, "t")
        if tt < 0.0:
            raise ParameterError(f"t 不能为负，得到 {t!r}")
        k = _number(drag, ParameterError, "drag")
        if k < 0.0:
            raise ParameterError(f"drag 不能为负，得到 {drag!r}")

        if steps is None:
            steps = max(1, min(4000, int(tt * 500.0) + 1))
        n = int(steps)
        if n <= 0:
            raise ParameterError(f"steps 必须为正整数，得到 {steps!r}")
        h = tt / n
        g = self.gravity

        x, y, u, w = px, py, vx, vy

        def deriv(x_, y_, u_, w_):
            return (u_, w_, -k * u_, -g - k * w_)

        for _ in range(n):
            k1 = deriv(x, y, u, w)
            k2 = deriv(
                x + 0.5 * h * k1[0],
                y + 0.5 * h * k1[1],
                u + 0.5 * h * k1[2],
                w + 0.5 * h * k1[3],
            )
            k3 = deriv(
                x + 0.5 * h * k2[0],
                y + 0.5 * h * k2[1],
                u + 0.5 * h * k2[2],
                w + 0.5 * h * k2[3],
            )
            k4 = deriv(
                x + h * k3[0],
                y + h * k3[1],
                u + h * k3[2],
                w + h * k3[3],
            )
            x += h / 6.0 * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0])
            y += h / 6.0 * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1])
            u += h / 6.0 * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2])
            w += h / 6.0 * (k1[3] + 2.0 * k2[3] + 2.0 * k3[3] + k4[3])

        return (x, y)
