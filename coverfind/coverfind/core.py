"""coverfind 核心 API（仅使用 Python 标准库）。

语义约定
--------
- 网格按行存储：``grid[y][x]``，``0`` 表示可站立格，``1`` 表示阻挡格。
- 单元格 ``(x, y)`` 占据单位方块 ``[x, x+1) x [y, y+1)``，中心点为
  ``(x + 0.5, y + 0.5)``。
- 威胁形如 ``((x, y), strength)``：``strength`` 为非负有限数。
- 评分（视线阻断程度）：对每条 "威胁 -> 候选点" 的射线在两端点之间均匀
  采样 ``samples`` 个内部点；采样点落入阻挡格即产生遮挡。每个采样点的
  原始遮挡权重为 ``1 / (1 + d)``，``d`` 为该点到威胁的欧氏距离（格为
  单位长度），权重随距离衰减，归一化后每条射线上的权重和恰为 1。
- 多威胁时按威胁强度归一化得到威胁权重（和为 1），候选点得分为各射线
  阻断程度的加权平均，因此得分始终落在 ``[0, 1]``。
- ``best`` 在所有可站立格上做穷举 argmax（行主序，并列保留首个），与
  暴力枚举逐格比较的结果完全一致。

所有非法输入均抛出 :class:`CoverFindError` 的子类（同时也是
:class:`ValueError`），不同错误类别可区分捕获。
"""

import math

__all__ = [
    "CoverFind",
    "CoverFindError",
    "GridError",
    "CellError",
    "ThreatError",
]


class CoverFindError(ValueError):
    """coverfind 所有可区分报错的基类（同时是 ValueError）。"""


class GridError(CoverFindError):
    """非法网格（空、非矩形、含非 0/1 值等）。"""


class CellError(CoverFindError):
    """非法查询格 / 候选点（坐标类型错误或越界）。"""


class ThreatError(CoverFindError):
    """非法威胁（位置越界、强度非有限数或为负等）。"""


def _is_pair_of_ints(value):
    return (
        isinstance(value, (tuple, list))
        and len(value) == 2
        and isinstance(value[0], int)
        and isinstance(value[1], int)
    )


class CoverFind:
    def __init__(self, grid, samples=12):
        """构造掩体评分器。

        参数
        ----
        grid: 二维 0/1 序列（``grid[y][x]``），必须非空且为矩形。
        samples: 每条射线上的内部均匀采样点数，正整数。
        """
        if not isinstance(grid, (list, tuple)) or len(grid) == 0:
            raise GridError("grid 必须是非空的二维序列")
        height = len(grid)
        width = None
        for row in grid:
            if not isinstance(row, (list, tuple)) or len(row) == 0:
                raise GridError("grid 的每一行必须是非空序列")
            if width is None:
                width = len(row)
            elif len(row) != width:
                raise GridError("grid 必须是矩形（各行长度一致）")
            for value in row:
                # bool 是 int 的子类，False/True 等价于 0/1，允许通过。
                if not isinstance(value, int) or value not in (0, 1):
                    raise GridError("grid 单元格只能是 0 或 1")

        if not isinstance(samples, int) or isinstance(samples, bool) or samples <= 0:
            raise GridError("samples 必须是正整数")

        self.grid = grid
        self.width = width
        self.height = height
        self.samples = samples

    # ------------------------------------------------------------------ #
    # 校验
    # ------------------------------------------------------------------ #
    def _validate_cell(self, cell):
        if not _is_pair_of_ints(cell):
            raise CellError("cell 必须是两个整数坐标，例如 (x, y)")
        x, y = cell
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise CellError("cell 坐标越界: %r" % (cell,))
        return x, y

    def _validate_threats(self, threats):
        if not isinstance(threats, (list, tuple)):
            raise ThreatError("threats 必须是 ((x, y), strength) 序列")
        validated = []
        for threat in threats:
            if not isinstance(threat, (list, tuple)) or len(threat) != 2:
                raise ThreatError("每个威胁必须是 ((x, y), strength)")
            position, strength = threat
            if not _is_pair_of_ints(position):
                raise ThreatError("威胁位置必须是两个整数坐标")
            x, y = position
            if not (0 <= x < self.width and 0 <= y < self.height):
                raise ThreatError("威胁位置越界: %r" % (position,))
            if not isinstance(strength, (int, float)):
                raise ThreatError("威胁强度必须是数值")
            # bool 是 int 的子类，按 0/1 处理。
            strength = float(strength)
            if not math.isfinite(strength):
                raise ThreatError("威胁强度必须是有限数（不能是 NaN/inf）")
            if strength < 0.0:
                raise ThreatError("威胁强度不能为负")
            validated.append((x, y, strength))
        return validated

    # ------------------------------------------------------------------ #
    # 权重
    # ------------------------------------------------------------------ #
    def weights(self, threats):
        """返回各威胁的归一化强度权重（list[float]，和恰为 1）。

        空威胁列表返回 ``[]``；所有强度均为 0 时退化为均匀权重。
        """
        validated = self._validate_threats(threats)
        return self._threat_weights(validated)

    @staticmethod
    def _threat_weights(validated):
        """按威胁强度归一化（和恰为 1）；全零时退化为均匀权重。"""
        count = len(validated)
        if count == 0:
            return []
        raw = [item[2] for item in validated]
        total = math.fsum(raw)
        if total <= 0.0:
            return [1.0 / count] * count
        normalized = [value / total for value in raw]
        # 补偿浮点舍入，保证求和结果恰为 1.0。
        normalized[-1] = 1.0 - math.fsum(normalized[:-1])
        return normalized

    # ------------------------------------------------------------------ #
    # 单射线：逐采样点的视线阻断程度
    # ------------------------------------------------------------------ #
    def _blockage(self, tx, ty, cx, cy):
        """威胁 (tx, ty) 到候选点 (cx, cy) 的视线阻断程度，取值 [0, 1]。"""
        dx = cx - tx
        dy = cy - ty
        length = math.hypot(dx, dy)
        if length == 0.0:
            # 威胁与候选点重合，没有内部采样点，不存在遮挡。
            return 0.0

        grid = self.grid
        n = self.samples
        denom = n + 1
        # 威胁所在单元格中心。
        txc = tx + 0.5
        tyc = ty + 0.5

        weighted_blocked = 0.0
        weight_total = 0.0
        for k in range(1, n + 1):
            t = k / denom
            px = txc + dx * t
            py = tyc + dy * t
            # d 为采样点到威胁的欧氏距离，随射线方向线性增长。
            raw_weight = 1.0 / (1.0 + t * length)
            weight_total += raw_weight
            # 采样点坐标恒为非负，int() 向零取整即半开方块的 floor。
            gx = int(px)
            gy = int(py)
            if grid[gy][gx] == 1:
                weighted_blocked += raw_weight
        return weighted_blocked / weight_total

    # ------------------------------------------------------------------ #
    # 评分
    # ------------------------------------------------------------------ #
    def _score_validated(self, x, y, validated, threat_weights):
        if not validated:
            return 0.0
        total = 0.0
        for index, (tx, ty, _strength) in enumerate(validated):
            total += threat_weights[index] * self._blockage(tx, ty, x, y)
        # 钳制到 [0, 1]，消除浮点舍入可能造成的微小越界。
        if total <= 0.0:
            return 0.0
        if total >= 1.0:
            return 1.0
        return float(total)

    def score(self, cell, threats):
        """候选点相对一组威胁的掩体评分，float，取值 [0, 1]。

        阻挡格也允许查询（仅 ``best`` 会排除阻挡格）；射线采样不含端点，
        因此候选点自身是否为阻挡格不影响采样结果。
        """
        x, y = self._validate_cell(cell)
        validated = self._validate_threats(threats)
        threat_weights = self._threat_weights(validated)
        return self._score_validated(x, y, validated, threat_weights)

    # ------------------------------------------------------------------ #
    # 选点
    # ------------------------------------------------------------------ #
    def best(self, threats):
        """返回评分最高的可站立格 ``(x, y)``。

        对全部可站立格做穷举（行主序），并列时保留最先遇到的格，因此与
        暴力枚举的 argmax 结果逐位一致且确定性可复现。威胁列表为空时所有
        格评分均为 0，返回行主序第一个可站立格。
        """
        validated = self._validate_threats(threats)
        threat_weights = self._threat_weights(validated)

        grid = self.grid
        best_cell = None
        best_score = -1.0
        for y in range(self.height):
            row = grid[y]
            for x in range(self.width):
                if row[x] != 0:
                    continue  # 阻挡格不可站立，不能作为候选点。
                value = self._score_validated(x, y, validated, threat_weights)
                if value > best_score:
                    best_score = value
                    best_cell = (x, y)

        if best_cell is None:
            raise CoverFindError("网格中没有可站立的候选格")
        return best_cell
