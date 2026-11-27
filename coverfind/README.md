# coverfind

## 题面（可直接粘贴）

掩体评分与选点。约束：候选点按到威胁的视线阻断程度打分，分数与逐射线采样一致（≤1%）；遮挡权重随距离衰减且和为 1（≤1e-12）；返回最优点且与暴力枚举一致（≤1e-9）；候选点自身必须可站立（非阻挡格）；1 万格不超过 500 ms；非法网格可区分报错。 工作目录为仓库内的 coverfind/。 验收：cd coverfind && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd coverfind && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
