"""comboinput 核心 API（初始未实现，仅标准库）。"""


class ComboInput:
    def __init__(self, buffer, window, combos):
        """构造"""
        raise NotImplementedError

    def feed(self, key, t):
        """输入"""
        raise NotImplementedError

    def poll(self):
        """取匹配"""
        raise NotImplementedError

    def buffered(self):
        """缓冲内容"""
        raise NotImplementedError
