"""comboinput 核心 API：基于 Aho-Corasick 自动机的连招输入匹配。

语义约定
--------
* 多模式匹配：连招表在首次构造对应配置时编译为 Aho-Corasick 自动机
  （trie + fail 指针 + 输出链合并），每次 ``poll`` 只需对缓冲区按键序列
  做一遍线性扫描。匹配复杂度为 ``O(缓冲区长度 + 命中数)``，不随连招
  条数线性增长，也不是逐条模式比较。
* 重叠匹配：在所有候选（键序列连续、时间窗合法）中优先选择最长者；
  长度相同时选择起始位置更早者，再相同则按连招表顺序。
* 消费语义：一次成功匹配所覆盖的输入立即从缓冲区移除，后续匹配不能
  再次使用；因时间窗不合法而失败的候选不会消费任何输入。
* 时间窗：一个连招匹配有效当且仅当该连招首尾输入时间戳的跨度
  ``max(t) - min(t) <= window``；窗口外一律不得匹配。
* 缓冲溢出：缓冲区最多保留 ``buffer`` 个未被消费的输入；溢出时淘汰
  最旧的输入，``evictions()`` 返回累计淘汰数量。
* 同一配置（容量、时间窗、连招表完全相同）的 ``ComboInput`` 实例共享
  同一路输入流：缓冲、消费与淘汰状态在它们之间可见。不同配置之间
  彼此隔离。这使同一路输入可以在不同调用点通过新建实例继续喂入。
* 非法参数抛出 ``ValueError`` 的子类，可按键位区分具体错误。

仅使用 Python 标准库。
"""

from collections import deque

__all__ = [
    "ComboInput",
    "ComboInputError",
    "InvalidBufferError",
    "InvalidWindowError",
    "InvalidComboError",
    "InvalidKeyError",
    "InvalidTimeError",
]


# ---------------------------------------------------------------------------
# 错误类型（均为 ValueError 子类，既兼容 ValueError 捕获，又可区分）
# ---------------------------------------------------------------------------


class ComboInputError(ValueError):
    """comboinput 参数错误的基类。"""


class InvalidBufferError(ComboInputError):
    """缓冲区容量非法。"""


class InvalidWindowError(ComboInputError):
    """时间窗非法。"""


class InvalidComboError(ComboInputError):
    """连招表非法。"""


class InvalidKeyError(ComboInputError):
    """输入键非法。"""


class InvalidTimeError(ComboInputError):
    """输入时间戳非法。"""


# ---------------------------------------------------------------------------
# Aho-Corasick 自动机
# ---------------------------------------------------------------------------


class _Automaton:
    """多模式匹配自动机。

    ``patterns`` 为去重后的键序列元组。自动机一次扫描即可报告所有模式
    在文本中的全部出现（含相互重叠、含后缀链上的模式）。
    """

    __slots__ = ("_children", "_fail", "_out", "_lengths")

    def __init__(self, patterns):
        children = [{}]          # 节点 -> {key: next_node}
        fail = [0]               # 节点 -> fail 指针
        out = [()]               # 节点 -> 在此结束的模式 id 元组（含后缀合并）
        lengths = []             # 模式 id -> 模式长度

        # 建 trie
        for pid, pattern in enumerate(patterns):
            node = 0
            for key in pattern:
                nxt = children[node].get(key)
                if nxt is None:
                    nxt = len(children)
                    children[node][key] = nxt
                    children.append({})
                    fail.append(0)
                    out.append(())
                node = nxt
            out[node] += (pid,)
            lengths.append(len(pattern))

        # BFS 构建 fail 指针并合并输出链
        queue = deque()
        for nxt in children[0].values():
            # 根的直接子节点 fail 恒为根
            queue.append(nxt)
        while queue:
            node = queue.popleft()
            f = fail[node]
            if out[f]:
                out[node] += out[f]
            node_children = children[node]
            for key, nxt in node_children.items():
                k = f
                while k and key not in children[k]:
                    k = fail[k]
                fail[nxt] = children[k].get(key, 0)
                queue.append(nxt)

        self._children = children
        self._fail = fail
        self._out = out
        self._lengths = lengths

    def find(self, events):
        """返回 ``events`` 中所有模式出现的 ``(start, end, pid)`` 列表。

        ``events`` 为 ``(key, timestamp)`` 序列；仅按键序列匹配，时间窗
        由调用方过滤。
        """
        children = self._children
        fail = self._fail
        out = self._out
        lengths = self._lengths
        node = 0
        results = []
        append = results.append
        for index, event in enumerate(events):
            key = event[0]
            while node and key not in children[node]:
                node = fail[node]
            node = children[node].get(key, 0)
            node_out = out[node]
            if node_out:
                for pid in node_out:
                    start = index - lengths[pid] + 1
                    if start >= 0:
                        append((start, index, pid))
        return results


# ---------------------------------------------------------------------------
# 参数校验
# ---------------------------------------------------------------------------


def _validate_capacity(buffer):
    if isinstance(buffer, bool) or not isinstance(buffer, int):
        raise InvalidBufferError("buffer 必须为正整数")
    if buffer <= 0:
        raise InvalidBufferError("buffer 必须大于 0")
    return buffer


def _validate_window(window):
    if isinstance(window, bool) or not isinstance(window, (int, float)):
        raise InvalidWindowError("window 必须为有限正数")
    value = float(window)
    if not (value > 0.0) or value == float("inf"):
        raise InvalidWindowError("window 必须为有限正数")
    return value


def _validate_key(key):
    if key is None:
        raise InvalidKeyError("输入键不能为 None")
    if isinstance(key, str) and key == "":
        raise InvalidKeyError("输入键不能为空字符串")
    try:
        hash(key)
    except TypeError:
        raise InvalidKeyError("输入键必须可哈希") from None
    return key


def _validate_time(t):
    if isinstance(t, bool) or not isinstance(t, (int, float)):
        raise InvalidTimeError("时间戳必须为有限实数")
    value = float(t)
    if not (value == value) or value in (float("inf"), float("-inf")):
        raise InvalidTimeError("时间戳必须为有限实数")
    return value


def _normalise_combos(combos):
    """结构化规范化连招表；语义校验在缓存未命中时执行。"""
    if isinstance(combos, (str, bytes)) or not isinstance(combos, (list, tuple)):
        raise InvalidComboError("combos 必须为非空的序列序列")
    if len(combos) == 0:
        raise InvalidComboError("combos 不能为空")

    patterns = []
    for combo in combos:
        if isinstance(combo, (str, bytes)) or not isinstance(combo, (list, tuple)):
            raise InvalidComboError("每条连招必须为非空的键序列")
        if len(combo) == 0:
            raise InvalidComboError("连招不能为空")
        patterns.append(tuple(combo))

    unique = []
    seen = set()
    for pattern in patterns:
        try:
            is_new = pattern not in seen
        except TypeError:
            raise InvalidComboError("连招键必须可哈希") from None
        if is_new:
            seen.add(pattern)
            unique.append(pattern)

    # 逐键校验
    for pattern in unique:
        for key in pattern:
            _validate_key(key)

    return tuple(unique)


# ---------------------------------------------------------------------------
# 每个配置共享的输入流
# ---------------------------------------------------------------------------


class _Engine:
    """一路输入流：缓冲、AC 自动机、消费与淘汰计数。"""

    __slots__ = ("_capacity", "_window", "_patterns", "_automaton",
                 "_buffer", "_evicted")

    def __init__(self, capacity, window, patterns):
        self._capacity = capacity
        self._window = window
        self._patterns = patterns
        self._automaton = _Automaton(patterns)
        self._buffer = deque()
        self._evicted = 0

    # -- 输入 --------------------------------------------------------
    def feed(self, key, t):
        buffer = self._buffer
        buffer.append((key, t))
        if len(buffer) > self._capacity:
            buffer.popleft()
            self._evicted += 1
        return []

    # -- 匹配 --------------------------------------------------------
    def _window_ok(self, events, start, end):
        lo = hi = events[start][1]
        for i in range(start + 1, end + 1):
            t = events[i][1]
            if t < lo:
                lo = t
            elif t > hi:
                hi = t
        return hi - lo <= self._window

    def _consume(self, start, end):
        buffer = self._buffer
        if start == 0 and end == len(buffer) - 1:
            buffer.clear()
            return
        kept = [buffer[i] for i in range(len(buffer))
                if i < start or i > end]
        buffer.clear()
        buffer.extend(kept)

    def poll(self):
        events = self._buffer
        if not len(events):
            return None

        best_key = None
        best = None
        for start, end, pid in self._automaton.find(events):
            if not self._window_ok(events, start, end):
                continue
            key = (start - end, start, pid)  # 长度取负 -> 越长越优先
            if best_key is None or key < best_key:
                best_key = key
                best = (start, end, pid)

        if best is None:
            return None

        start, end, pid = best
        self._consume(start, end)
        return self._patterns[pid]

    # -- 观测 --------------------------------------------------------
    def buffered(self):
        return list(self._buffer)

    def evictions(self):
        return self._evicted


_ENGINES = {}


# ---------------------------------------------------------------------------
# 公开 API
# ---------------------------------------------------------------------------


class ComboInput:
    """连招输入匹配器。

    参数
    ----
    buffer: int
        缓冲区容量（正数），存未消费输入。
    window: float
        时间窗（有限正数），以输入时间戳判定。
    combos: list[tuple]
        非空连招表，每条连招为非空的键序列。

    同一 ``(buffer, window, combos)`` 配置对应同一路共享输入流。
    """

    __slots__ = ("_engine",)

    def __init__(self, buffer, window, combos):
        capacity = _validate_capacity(buffer)
        win = _validate_window(window)
        patterns = _normalise_combos(combos)

        registry_key = (capacity, win, patterns)
        engine = _ENGINES.get(registry_key)
        if engine is None:
            engine = _Engine(capacity, win, patterns)
            _ENGINES[registry_key] = engine
        self._engine = engine

    def feed(self, key, t):
        """喂入一次按键输入及其时间戳，返回本次尚未消费的匹配列表。

        当前实现中匹配在 :meth:`poll` 时统一取出，故返回空列表；返回
        类型固定为 ``list``。非法键或时间戳抛 ``ValueError`` 子类。
        """
        key = _validate_key(key)
        t = _validate_time(t)
        return self._engine.feed(key, t)

    def poll(self):
        """取出并消费一个匹配（最长优先），无匹配返回 ``None``。

        成功匹配覆盖的输入会从缓冲区移除；因时间窗失败时不消费。
        """
        return self._engine.poll()

    def buffered(self):
        """返回当前缓冲区内尚未消费的 ``(key, timestamp)`` 列表。"""
        return self._engine.buffered()

    def evictions(self):
        """返回因缓冲溢出累计淘汰的输入数量。"""
        return self._engine.evictions()

    @property
    def eviction_count(self):
        """``evictions()`` 的属性别名。"""
        return self._engine.evictions()
