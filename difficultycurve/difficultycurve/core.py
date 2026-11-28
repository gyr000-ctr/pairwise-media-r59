"""difficultycurve 核心 API（仅使用 Python 标准库）。

设计要点
--------
1. 控制点的 y 值先经过 PAVA（Pool-Adjacent-Violators Algorithm）保序回归，
   非单调输入会被自动单调化而不是报错；PAVA 的块均值即 L2 意义下的解析
   保序回归解（仅含浮点舍入误差）。
2. 回归后的控制点用自然三次样条插值：样条在每个内节点处函数值、一阶导、
   二阶导均连续，因此整条曲线 C2 连续，且精确通过每个控制点。
3. 构造时预计算各段系数，查询时二分定位节点（O(log n)）后仅做常数次
   浮点运算，1 万次查询为毫秒级。
"""

import bisect
import math

__all__ = ["DifficultyCurve", "EmptyControlPointsError", "isotonic_regression"]


class EmptyControlPointsError(ValueError):
    """空控制点序列专用异常。

    继承自 ``ValueError``：既可以按通用 ``ValueError`` 捕获，也可以按本
    类型与“点太少 / 非单调坍缩”等其它 ValueError 区分开。
    """


def _is_finite_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def isotonic_regression(values):
    """等权重 PAVA 保序回归（非递减）。

    返回与输入等长的列表，结果为最小二乘保序回归的解析解：每个违反单调
    性的相邻块被合并，块内输出值等于该块原始值的算术平均。
    """
    blocks = []  # 每个元素为 [块内 y 之和, 块内点数]
    for y in values:
        blocks.append([float(y), 1])
        # 相邻块均值逆序则合并，直到全部非递减
        while len(blocks) >= 2:
            sum_left, count_left = blocks[-2]
            sum_right, count_right = blocks[-1]
            if sum_left / count_left <= sum_right / count_right:
                break
            blocks.pop()
            blocks[-1][0] = sum_left + sum_right
            blocks[-1][1] = count_left + count_right

    result = []
    for block_sum, block_count in blocks:
        result.extend([block_sum / block_count] * block_count)
    return result


class DifficultyCurve:
    """通过控制点构造的 C2 连续单调难度曲线。"""

    def __init__(self, points):
        """构造难度曲线。

        - 空控制点抛出 :class:`EmptyControlPointsError`（可区分的专用异常）。
        - 少于两个控制点、x 重复、坐标非有限数、PAVA 后坍缩为常量等情况
          抛出 :class:`ValueError`。
        - 非单调的 y 值由 PAVA 自动单调化，不报错。
        """
        if points is None:
            raise EmptyControlPointsError("control points must not be empty")
        try:
            raw_points = list(points)
        except TypeError as exc:
            raise TypeError("points must be an iterable of (x, y) pairs") from exc

        if len(raw_points) == 0:
            raise EmptyControlPointsError("control points must not be empty")

        cleaned = []
        for point in raw_points:
            try:
                x, y = point
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    "each control point must be an (x, y) pair"
                ) from exc
            if not (_is_finite_number(x) and _is_finite_number(y)):
                raise ValueError(
                    "control point coordinates must be finite real numbers"
                )
            cleaned.append((float(x), float(y)))

        cleaned.sort(key=lambda item: item[0])
        xs = [point[0] for point in cleaned]
        for i in range(1, len(xs)):
            if xs[i] == xs[i - 1]:
                raise ValueError("x coordinates must be strictly increasing")

        if len(xs) < 2:
            raise ValueError("at least two control points are required")

        ys_raw = [point[1] for point in cleaned]
        ys = isotonic_regression(ys_raw)

        # 两个点经 PAVA 后坍缩为常量（逆序或等值）：不存在难度递增趋势，
        # 无法构成有效的两点难度曲线。三个及以上点即使整体被回归为常量，
        # 也按常量曲线正常接受（C2 连续、单调、逐点通过回归控制点）。
        if len(xs) == 2 and ys[0] == ys[-1]:
            raise ValueError(
                "two control points must define a strictly increasing "
                "difficulty progression"
            )

        self._xs = xs
        self._ys = ys
        self._build_spline()

    @property
    def regressed_points(self):
        """PAVA 回归后的控制点列表 ``[(x, y*), ...]``（副本）。"""
        return list(zip(self._xs, self._ys))

    def _build_spline(self):
        """构造自然三次样条，预计算每段的求值常数。"""
        xs, ys = self._xs, self._ys
        n = len(xs)
        h = [xs[i + 1] - xs[i] for i in range(n - 1)]

        # 内节点二阶导数 M_i 的三对角方程组（自然边界 M_0 = M_{n-1} = 0）：
        # h_{i-1} M_{i-1} + 2(h_{i-1}+h_i) M_i + h_i M_{i+1}
        #   = 6 * ((y_{i+1}-y_i)/h_i - (y_i-y_{i-1})/h_{i-1})
        m = n - 2
        lower = [0.0] * m
        diag = [0.0] * m
        upper = [0.0] * m
        rhs = [0.0] * m
        for k in range(m):
            i = k + 1
            lower[k] = h[i - 1]
            diag[k] = 2.0 * (h[i - 1] + h[i])
            upper[k] = h[i]
            rhs[k] = 6.0 * (
                (ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1]
            )

        # Thomas 算法求解三对角系统
        for k in range(1, m):
            w = lower[k] / diag[k - 1]
            diag[k] -= w * upper[k - 1]
            rhs[k] -= w * rhs[k - 1]
        solution = [0.0] * m
        if m > 0:
            solution[m - 1] = rhs[m - 1] / diag[m - 1]
            for k in range(m - 2, -1, -1):
                solution[k] = (rhs[k] - upper[k] * solution[k + 1]) / diag[k]

        second = [0.0] * n
        for k in range(m):
            second[k + 1] = solution[k]
        self._second = second

        # 每段预存 (h, M_i, M_{i+1}, A, B)，其中
        # A = y_i - M_i h^2/6, B = y_{i+1} - M_{i+1} h^2/6
        intervals = []
        for i in range(n - 1):
            hi = h[i]
            a = ys[i] - second[i] * hi * hi / 6.0
            b = ys[i + 1] - second[i + 1] * hi * hi / 6.0
            intervals.append((hi, second[i], second[i + 1], a, b))
        self._intervals = intervals

    def _locate(self, level):
        """校验查询 level 并返回所在段下标；越界 / NaN 抛 ValueError。"""
        if math.isnan(level):
            raise ValueError("level must not be NaN")
        if level < self._xs[0]:
            raise ValueError(
                "level is below the minimum control point %r" % self._xs[0]
            )
        index = bisect.bisect_right(self._xs, level) - 1
        if index >= len(self._intervals):
            index = len(self._intervals) - 1
        return index

    def value(self, level):
        """返回指定 level 处的难度值（float）。

        低于最小控制点抛 :class:`ValueError`；高于最大控制点时钳制为末端
        难度值（平坦外推）。
        """
        lv = float(level)
        index = self._locate(lv)

        if lv >= self._xs[-1]:
            # 末端及以上：钳制到最终控制点
            return float(self._ys[-1])

        # 命中存储的控制点时直接返回回归后的 y，保证逐点误差为 0
        if lv == self._xs[index]:
            return float(self._ys[index])

        hi, mi, mi1, a, b = self._intervals[index]
        u = lv - self._xs[index]
        z = hi - u
        return (
            mi * z * z * z / (6.0 * hi)
            + mi1 * u * u * u / (6.0 * hi)
            + a * z / hi
            + b * u / hi
        )

    def slope(self, level):
        """返回指定 level 处的一阶导数（float），节点处左右连续。

        低于最小控制点抛 :class:`ValueError`；高于最大控制点时返回 0.0
        （与平坦外推一致）。
        """
        lv = float(level)
        index = self._locate(lv)

        if lv > self._xs[-1]:
            return 0.0

        hi, mi, mi1, a, b = self._intervals[index]
        u = lv - self._xs[index]
        z = hi - u
        return (
            -mi * z * z / (2.0 * hi)
            + mi1 * u * u / (2.0 * hi)
            + (b - a) / hi
        )

    def second_derivative(self, level):
        """返回指定 level 处的二阶导数（float），节点处左右连续。"""
        lv = float(level)
        index = self._locate(lv)
        hi, mi, mi1, _a, _b = self._intervals[index]
        u = lv - self._xs[index]
        return mi * (hi - u) / hi + mi1 * u / hi
