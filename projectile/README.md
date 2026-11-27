# projectile

## 题面（可直接粘贴）

抛射体解析弹道与命中判定。约束：给定初速与仰角的位置与解析式 ≤1e-9；命中平面时间用解析解且与二分法对照 ≤1e-6；必须计算最高点与航程并与解析式一致；阻力可配时用数值积分且与解析（无阻力）在小阻力下差 ≤1%；1 万次不超过 400 ms；非法重力与非法初速可区分报错。 工作目录为仓库内的 projectile/。 验收：cd projectile && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd projectile && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
