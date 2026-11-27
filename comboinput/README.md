# comboinput

## 题面（可直接粘贴）

连招匹配（AC 自动机）。约束：多模式匹配必须用 AC 自动机而不是逐条比较，匹配结果与逐条暴力一致（≤1e-12）；重叠匹配按最长优先且成功匹配的输入被消费、失败不消费；时间窗按输入时间戳判定（窗口外不得匹配）；缓冲溢出淘汰最旧且计数可测；10 万次输入不超过 300 ms；非法窗口可区分报错。 工作目录为仓库内的 comboinput/。 验收：cd comboinput && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd comboinput && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
