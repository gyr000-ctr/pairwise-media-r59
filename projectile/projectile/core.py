"""projectile 核心 API（初始未实现，仅标准库）。"""


class Projectile:
    def __init__(self, gravity):
        """构造"""
        raise NotImplementedError

    def at(self, p0, v0, t):
        """位置"""
        raise NotImplementedError

    def time_to_height(self, p0, v0, h):
        """到达高度时间"""
        raise NotImplementedError

    def apex(self, v0):
        """最高点"""
        raise NotImplementedError
