"""turretaim 核心 API（初始未实现，仅标准库）。"""


class TurretAim:
    def solve(self, turret, target, vel, speed):
        """提前量解"""
        raise NotImplementedError

    def iterations(self):
        """迭代次数"""
        raise NotImplementedError

    def feasible(self):
        """是否可解"""
        raise NotImplementedError
