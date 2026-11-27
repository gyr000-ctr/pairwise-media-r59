"""coverfind 核心 API（初始未实现，仅标准库）。"""


class CoverFind:
    def __init__(self, grid):
        """构造"""
        raise NotImplementedError

    def score(self, cell, threats):
        """评分"""
        raise NotImplementedError

    def best(self, threats):
        """最优点"""
        raise NotImplementedError
