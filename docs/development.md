# 开发与集成指南

## 从源码运行

```powershell
python main.py
```

可选参数：

```powershell
python main.py --theme themes/default/theme.json
```

从源码运行时，棋谱默认保存在当前工作目录的 `logs` 文件夹。

## 构建 Windows 单文件版

使用带有 Tk 的 Windows x64 Python 3.13，在项目根目录执行以下命令，生成 `dist/SixStones-Windows-x64.exe`。

```powershell
python -m pip install pyinstaller==6.22.3
python build_windows.py
```

## 电脑棋手

人机挑战只有一个高级 AI。它扫描四个方向的六格窗口，先找本手能完成的连线，再检查对手下一手的所有直接胜法。防守时会寻找能同时封住多条线的组合。其余候选用双子协同评分排序，按整手做限宽 Alpha-Beta 搜索，最多向前搜索六手。默认思考预算为每手 1.25 秒，界面会根据剩余棋钟缩短预算。搜索范围有限，不能保证必胜。

## 对接其他程序

在项目根目录执行 `python -m six_stones.bot`。进程从标准输入逐行读取 JSON，每行独立计算，向标准输出写一行 JSON 并刷新。由外部裁判分配黑白、维护棋钟并决定何时调用本程序。无需打开图形界面。

- 黑方开局输入 `{"turns":[]}`，返回 `{"moves":["J10"]}`。
- 白方首手输入 `{"turns":[["J10"]],"time_ms":1250}`，返回本手两个坐标。
- 此后按黑白交替顺序传入双方完整历史，例如 `{"turns":[["J10"],["I9","K9"]]}`。每个子数组是一整手棋。
- 可选的 `time_ms` 为搜索预算，范围 10–60000 毫秒，默认 1250。裁判需另外预留进程启动、历史校验及通信时间。
- 非法数据或已结束的棋局返回 `{"error":"错误说明"}`，进程继续读取下一行。

Python 项目也可直接创建 `six_stones.players.HeuristicPlayer`，设置 `color` 为 `BLACK` 或 `WHITE`，调用 `choose_turn(board, stone_count)` 获取从零开始的行列坐标列表。

## 测试

`python -m unittest discover -s tests -v`
