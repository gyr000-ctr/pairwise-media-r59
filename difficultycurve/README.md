# difficultycurve

## 题面（可直接粘贴）

难度曲线（C2 连续 + 保序回归）。约束：曲线必须 C2 连续（二阶差分有界，数值校验）；非单调控制点必须用 PAVA 保序回归自动单调化而不是报错，且回归结果与解析式 ≤1e-9；曲线通过回归后的控制点（≤1e-9）；斜率连续；1 万次查询不超过 200 ms；空控制点可区分报错。 工作目录为仓库内的 difficultycurve/。 验收：cd difficultycurve && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd difficultycurve && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
