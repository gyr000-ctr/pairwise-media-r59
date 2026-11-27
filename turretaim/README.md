# turretaim

## 题面（可直接粘贴）

炮塔解析提前量（含重力）。约束：必须把命中条件化为二次方程并求解析解，与迭代解对照 ≤1e-9；判别式 <0 判为无解并退化为直接瞄准（标记 feasible=False）；对带重力的抛物线目标同样给出解析解；对静止目标精确（≤1e-9）；1 万次求解不超过 300 ms；非法弹速与非法重力可区分报错。 工作目录为仓库内的 turretaim/。 验收：cd turretaim && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd turretaim && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
