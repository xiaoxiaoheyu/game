# 六子棋 · 湖畔棋社

在 19 路棋盘上，用两颗棋子安排一次攻防。与好友同屏切磋，或挑战电脑棋手，先将六颗同色棋子连成一线。

**[下载 Windows 64 位版](https://github.com/xiaoxiaoheyu/game/releases/latest/download/SixStones-Windows-x64.exe)**　·　[查看版本说明](https://github.com/xiaoxiaoheyu/game/releases/latest)　·　[反馈问题](https://github.com/xiaoxiaoheyu/game/issues)

![黄昏湖畔，黑猫与白狗在木栈道上对弈](output/ui/violet-menu.png)

## 两种对弈方式

| 模式 | 对局体验 |
| --- | --- |
| 人机挑战 | 与高级 AI 对弈。电脑会识别多条连线威胁，并计算两颗棋子的攻防配合。 |
| 双人同屏 | 两位玩家在同一台电脑上轮流落子，独立棋钟分别记录双方用时。 |

黑猫执黑，白狗执白。湖畔从黄昏过渡到星夜，进入对局后，棋盘以青色光圈标识待确认的落点，以金色光圈标识获胜连线。

![双人对局中的棋盘、选点光圈与双方棋钟](output/ui/violet-game.png)

## 开始游玩

下载并双击 `SixStones-Windows-x64.exe`。游戏内置默认主题，支持离线游玩，无需安装 Python 或注册账号。

1. 选择「开始游玩」，阅读规则后选择对战模式。系统随机分配黑白双方，每方限时 10 分钟。
2. 点击棋盘交叉点选择落点。黑方首手落一子，此后双方每手各落两子。再次点击可取消选点。
3. 选齐后点击「确认落子」，整手同时生效，确认后不可更改。

横向、纵向或斜向连成六子及以上即可获胜，无禁手。超时判负，棋盘填满仍未分出胜负则为和局。

## 棋谱与个性化

对局结束时自动保存 JSON 棋谱，也可在对局中点击「保存棋谱」。在 Windows 文件资源管理器地址栏输入 `%USERPROFILE%\.six_stones\logs` 即可查看发布版棋谱。

游戏支持替换棋子、棋盘和界面素材。详见[主题定制指南](themes/README.md)。

## 开发者资源

[源码运行、Windows 构建与棋手接口](docs/development.md)　·　[历史版本](https://github.com/xiaoxiaoheyu/game/releases)
