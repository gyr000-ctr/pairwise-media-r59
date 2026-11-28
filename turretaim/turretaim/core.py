"""turretaim 核心 API：炮塔解析提前量（仅使用 Python 标准库）。

模型
====
平面二维坐标系，y 轴向上，重力加速度向量为 ``(0, -g)``。

* 炮塔位于 ``T``，弹丸以固定速率 ``s`` 射出。
* 直线模式（``parabolic=False``，默认）：目标做匀速直线运动
  ``P(t) = P0 + V * t``，弹丸同样沿直线飞行。
* 抛物线模式（``parabolic=True``）：目标与弹丸处在**同一**重力场中::

      P(t)  = P0 + V * t - (0, g * t^2 / 2)      # 目标
      R(t)  = T  + u * t - (0, g * t^2 / 2)      # 弹丸

  也就是「带重力的抛物线目标」。

解析推导
========
令 ``D = P0 - T``，命中条件 ``R(t) == P(t)`` 等价于

    |D + V * t| = s * t

两边平方（非负，不引入增根）得关于 ``t`` 的二次方程::

    A * t^2 + B * t + C = 0
    A = |V|^2 - s^2
    B = 2 * D·V
    C = |D|^2

在抛物线模式下重力项 ``(0, -g t^2 / 2)`` 在相对位移中**精确抵消**，因此
两种模式共用同一个二次方程，差别只在于返回的瞄准点（目标在 ``t*`` 时刻
的真实位置）是否含重力下落项。

判别式 ``disc = B^2 - 4AC``：

* ``disc < 0``：无实根 ⇒ 不可命中。标记 ``feasible() == False``，并退化为
  直接瞄准（返回目标当前位置 ``P0``）。
* ``disc >= 0``：取**最小非负根** ``t*`` 作为最早命中时刻；若两根皆为负
  （目标以超过弹速的速度远离）同样判为不可命中并退化为直接瞄准。

二次根使用数值稳定的 ``q = -0.5 * (B + sign(B) * sqrt(disc))`` 形式，避免
相近根相减的精度损失。

对照与误差
==========
:meth:`TurretAim.iterative_time` 用带二分保护的牛顿迭代独立求解同一命中
方程，与 :meth:`TurretAim.analytic_time` 的解析解对照误差远小于 ``1e-9``。
:meth:`TurretAim.verify` 直接返回二者的最大偏差。

错误类型（均派生自 ``ValueError``，可区分）
==========================================
* :class:`SpeedError` —— 非法弹速（非有限实数或 ``<= 0``）
* :class:`GravityError` —— 非法重力（非有限实数或 ``<= 0``）
* :class:`VelocityError` —— 非法目标速度向量
* :class:`ParameterError` —— 非法位置向量或时间
* :class:`ConfigError` —— 非法构造参数（迭代上限、容差等）
"""

import math

__all__ = [
    "TurretAim",
    "TurretAimError",
    "SpeedError",
    "GravityError",
    "VelocityError",
    "ParameterError",
    "ConfigError",
]


class TurretAimError(ValueError):
    """本模块参数类错误的基类（本身仍是 ``ValueError``）。"""


class SpeedError(TurretAimError):
    """弹速非法（非有限实数或 ``speed <= 0``）。"""


class GravityError(TurretAimError):
    """重力加速度非法（非有限实数或 ``gravity <= 0``）。"""


class VelocityError(TurretAimError):
    """目标速度向量非法（维度不对、元素非有限实数等）。"""


class ParameterError(TurretAimError):
    """位置、时间等其它参数非法。"""


class ConfigError(TurretAimError):
    """构造参数非法（迭代次数上限、容差等）。"""


def _number(value, exc, what):
    """校验并转换为有限实数浮点数，否则抛出 ``exc``。"""
    # bool 是 int 的子类，这里显式拒绝 True/False 充当数值。
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise exc(f"{what} 必须是实数，得到 {value!r}")
    result = float(value)
    if math.isnan(result) or math.isinf(result):
        raise exc(f"{what} 必须是有限实数，得到 {value!r}")
    return result


def _positive(value, exc, what):
    """校验严格为正的有限实数。"""
    result = _number(value, exc, what)
    if result <= 0.0:
        raise exc(f"{what} 必须为正，得到 {value!r}")
    return result


def _vec2(value, exc, what):
    """校验长度为 2 的向量，返回 ``(float, float)``。"""
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise exc(f"{what} 必须是长度为 2 的向量，得到 {value!r}")
    return (
        _number(value[0], exc, f"{what}[0]"),
        _number(value[1], exc, f"{what}[1]"),
    )


class TurretAim:
    """解析提前量求解器。"""

    def __init__(self, iterations=32, tol=1e-6, gravity=9.8, parabolic=False):
        """构造求解器。

        参数:
            iterations: 迭代解法的迭代次数上限，正整数，默认 32。
            tol: 迭代收敛容差，正的有限实数，默认 ``1e-6``。
            gravity: 重力加速度大小（方向沿 -y），正的有限实数，默认 9.8。
            parabolic: 默认是否把目标视为受同一重力的抛物线目标。

        抛出:
            ConfigError: ``iterations`` 非正整数或 ``tol`` 非正。
            GravityError: ``gravity`` 非法。
        """
        if isinstance(iterations, bool) or not isinstance(iterations, int):
            raise ConfigError(f"iterations 必须是整数，得到 {iterations!r}")
        if iterations < 1:
            raise ConfigError(f"iterations 必须 >= 1，得到 {iterations!r}")
        self.max_iterations = iterations
        self.tol = _positive(tol, ConfigError, "tol")
        self.gravity = _positive(gravity, GravityError, "gravity")
        self.parabolic = bool(parabolic)

        # 最近一次求解的状态；未求解时给出安全的默认值。
        self._iterations = 1
        self._feasible = False
        self._time = None
        self._aim = None

    # ------------------------------------------------------------------ #
    # 输入解析与校验
    # ------------------------------------------------------------------ #
    def _resolve(self, turret, target, vel, speed, gravity, parabolic):
        t_vec = _vec2(turret, ParameterError, "turret")
        p_vec = _vec2(target, ParameterError, "target")
        v_vec = _vec2(vel, VelocityError, "vel")
        # 弹速与重力使用彼此独立的异常类型，便于调用方区分。
        s = _positive(speed, SpeedError, "speed")
        g = self.gravity if gravity is None else _positive(gravity, GravityError, "gravity")
        par = self.parabolic if parabolic is None else bool(parabolic)
        return t_vec, p_vec, v_vec, s, g, par

    # ------------------------------------------------------------------ #
    # 解析解
    # ------------------------------------------------------------------ #
    def analytic_time(self, turret, target, vel, speed, gravity=None, parabolic=None):
        """命中时刻的解析解。

        返回:
            最小非负命中时刻 ``t*``（``float``）；不可命中时返回 ``None``
            （同时 ``feasible()`` 为 ``False``）。
        """
        t_vec, p_vec, v_vec, s, g, par = self._resolve(
            turret, target, vel, speed, gravity, parabolic
        )
        t_hit = self._analytic_root(t_vec, p_vec, v_vec, s)
        self._iterations = 1
        if t_hit is None:
            self._feasible = False
            self._time = None
            self._aim = (p_vec[0], p_vec[1])
            return None
        self._feasible = True
        self._time = t_hit
        self._aim = self._point_at(p_vec, v_vec, g, par, t_hit)
        return t_hit

    def _analytic_root(self, t_vec, p_vec, v_vec, s):
        """求解 A t^2 + B t + C = 0 的最小非负根，无解返回 ``None``。"""
        dx = p_vec[0] - t_vec[0]
        dy = p_vec[1] - t_vec[1]
        vx, vy = v_vec

        a = vx * vx + vy * vy - s * s
        b = 2.0 * (dx * vx + dy * vy)
        c = dx * dx + dy * dy

        if c == 0.0:
            # 目标当前就在炮塔位置：t = 0 即命中。
            return 0.0

        if a == 0.0:
            # 退化为一次方程 B t + C = 0（|V| == s）。
            if b == 0.0:
                return None
            t = -c / b
            return t if t >= 0.0 else None

        disc = b * b - 4.0 * a * c
        if disc < 0.0:
            return None

        sq = math.sqrt(disc)
        # 稳定求根：先算远离 0 的那个根，另一个用 C / q 回代。
        q = -0.5 * (b + math.copysign(sq, b))
        if q == 0.0:  # 仅当 b == 0 且 disc == 0，即 c == 0，已被上面拦截。
            return 0.0
        best = None
        for root in (q / a, c / q):
            if root >= 0.0 and (best is None or root < best):
                best = root
        return best

    @staticmethod
    def _point_at(p_vec, v_vec, g, parabolic, t):
        """目标在时刻 ``t`` 的位置（抛物线模式含重力下落项）。"""
        x = p_vec[0] + v_vec[0] * t
        y = p_vec[1] + v_vec[1] * t
        if parabolic:
            y -= 0.5 * g * t * t
        return (x, y)

    # ------------------------------------------------------------------ #
    # 公开接口
    # ------------------------------------------------------------------ #
    def solve(self, turret, target, vel, speed, gravity=None, parabolic=None):
        """解析提前量。

        参数:
            turret: 炮塔位置 ``(x, y)``。
            target: 目标当前位置 ``(x, y)``。
            vel: 目标速度 ``(vx, vy)``。
            speed: 弹速（正值）。
            gravity: 可选，覆盖构造时的重力。
            parabolic: 可选，覆盖构造时的抛物线目标开关。

        返回:
            瞄准点 ``(x, y)`` ``tuple``：可命中时为目标的提前量位置；
            不可命中（判别式 <0 或无非负根）时退化为目标当前位置，
            并把 ``feasible()`` 置为 ``False``。
        """
        self.analytic_time(turret, target, vel, speed, gravity, parabolic)
        return self._aim

    def iterative_time(self, turret, target, vel, speed, gravity=None, parabolic=None):
        """命中时刻的迭代解（二分保护的牛顿法），用于与解析解对照。

        直接对 ``f(t) = |D + V t|^2 - s^2 t^2`` 迭代，不使用求根公式。
        返回最早的非负命中时刻；不可命中时返回 ``None``。
        """
        t_vec, p_vec, v_vec, s, _g, _par = self._resolve(
            turret, target, vel, speed, gravity, parabolic
        )
        dx = p_vec[0] - t_vec[0]
        dy = p_vec[1] - t_vec[1]
        vx, vy = v_vec

        a = vx * vx + vy * vy - s * s
        b = 2.0 * (dx * vx + dy * vy)
        c = dx * dx + dy * dy

        def f(t):
            return a * t * t + b * t + c

        if c == 0.0:
            self._iterations = 1
            return 0.0
        if a == 0.0:
            self._iterations = 1
            if b == 0.0:
                return None
            t = -c / b
            return t if t >= 0.0 else None
        # f(0) = C > 0，只需在 t >= 0 上找最早的正根。
        if a > 0.0:
            if b >= 0.0:
                # 两根之和 -B/A <= 0、积 C/A > 0 ⇒ 两根同为负（或无实根）。
                self._iterations = 1
                return None
            # 判别式 < 0 ⇒ 整条抛物线悬在横轴上方，追不上。
            if (b * b - 4.0 * a * c) < 0.0:
                self._iterations = 1
                return None
            # 开口向上时，顶点 t_v = -B/(2A) > 0 处 f(t_v) = -disc/(4A) <= 0，
            # 因此 [0, t_v] 恰好包住最早正根。
            lo = 0.0
            hi = -b / (2.0 * a)
        else:
            # 开口向下：f(0) = C > 0 且 f -> -∞，正根必存在；向右扩张区间。
            lo = 0.0
            hi = math.sqrt(c) / s
            if not (hi > 0.0):
                hi = 1.0
            f_hi = f(hi)
            steps = 0
            while f_hi > 0.0 and steps < 400:
                hi *= 2.0
                f_hi = f(hi)
                steps += 1
            if f_hi > 0.0:
                self._iterations = max(1, steps)
                return None

        # 迭代上限至少 64：即使退化为纯二分，区间也能收缩到 ~1e-15，
        # 保证与解析解对照误差远小于 1e-9。
        max_iter = max(64, self.max_iterations)
        t = min(max(math.sqrt(c) / s, lo), hi)
        used = 0
        converged_by_residual = False
        for used in range(1, max_iter + 1):
            ft = f(t)
            scale = abs(a) * t * t + abs(b) * t + abs(c)
            if abs(ft) <= 1e-15 * scale:
                converged_by_residual = True
                break
            if ft > 0.0:
                lo = t
            else:
                hi = t
            if hi - lo <= 1e-15 * max(1.0, hi):
                break
            slope = 2.0 * a * t + b
            nxt = t - ft / slope if slope != 0.0 else 0.5 * (lo + hi)
            if nxt == t or not (lo < nxt < hi):
                nxt = 0.5 * (lo + hi)
            t = nxt
        self._iterations = used
        return t if converged_by_residual else 0.5 * (lo + hi)

    def verify(self, turret, target, vel, speed, gravity=None, parabolic=None):
        """解析解与迭代解的最大偏差；不可命中时若两者一致返回 0.0。

        抛出:
            AssertionError: 两者可行性判断不一致。
        """
        t_a = self.analytic_time(turret, target, vel, speed, gravity, parabolic)
        t_i = self.iterative_time(turret, target, vel, speed, gravity, parabolic)
        if (t_a is None) != (t_i is None):
            raise AssertionError(f"可行性判断不一致：analytic={t_a!r} iterative={t_i!r}")
        if t_a is None:
            return 0.0
        return abs(t_a - t_i)

    def launch_velocity(self, turret, target, vel, speed, gravity=None, parabolic=None):
        """命中所需弹丸初速度向量 ``u = (P0 - T)/t* + V``。

        两种模式下 ``|u| == speed``；抛物线模式中重力项在相对运动中抵消，
        因此该式与 ``g`` 无关。不可命中时返回 ``None``。
        """
        t = self.analytic_time(turret, target, vel, speed, gravity, parabolic)
        if t is None:
            return None
        t_vec, p_vec, v_vec, _s, _g, _par = self._resolve(
            turret, target, vel, speed, gravity, parabolic
        )
        if t == 0.0:
            # 当前即重合：任意方向均可，返回零向量之外的最小约定（朝目标）。
            return (0.0, 0.0)
        return (
            (p_vec[0] - t_vec[0]) / t + v_vec[0],
            (p_vec[1] - t_vec[1]) / t + v_vec[1],
        )

    # ------------------------------------------------------------------ #
    # 最近一次求解状态
    # ------------------------------------------------------------------ #
    def iterations(self):
        """最近一次求解使用的迭代次数（未求解时为 1）。"""
        return int(self._iterations)

    def feasible(self):
        """最近一次求解是否可命中（判别式 <0 或无非负根时为 ``False``）。"""
        return bool(self._feasible)

    def time(self):
        """最近一次求解的命中时刻；不可命中时为 ``None``。"""
        return self._time

    def aim(self):
        """最近一次求解的瞄准点。"""
        return self._aim
