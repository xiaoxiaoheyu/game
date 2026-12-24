# 主题定制指南

从项目源码的 `themes` 目录复制 `default` 文件夹，将副本命名为 `my-theme`。修改副本中的 `theme.json` 或替换对应图片即可创建新主题。

- `black_image`、`white_image`：棋子 PNG 文件路径，默认使用像素黑猫 cat-stone.png 和像素白狗 dog-stone.png，推荐 32×32 透明图片。
- `board_image`：棋盘底图默认使用 644×644 的 `assets/maple.png`，不含网格。左上角交叉点为 (34, 34)，间距 32 像素。
- `board_color`、`board_alt_color`：棋盘底色和外框颜色。
- `grass_highlight_color`：棋盘顶部高光颜色（保留旧字段名以兼容已有主题）。
- 图片路径相对于对应 `theme.json` 所在目录。
- 棋子路径留空或图片无法解码时，程序按配置的颜色绘制圆形棋子。棋盘图片留空时使用纯色底板。

Windows 发布版可将 `my-theme` 文件夹放在程序旁，在该目录打开 PowerShell 并运行以下命令。

```powershell
.\SixStones-Windows-x64.exe --theme .\my-theme\theme.json
```

从源码启动时，可在项目根目录运行 `python main.py --theme themes/my-theme/theme.json`。

如需恢复原版动物棋子，把 `black_image` 设为 `assets/black_cat.png`，`white_image` 设为 `assets/white_dog.png`。

## 湖畔场景

想替换界面图片时，在自定义主题的 `assets` 目录放入同名 PNG。下表中的图片缺失时使用默认主题。请保持原尺寸和透明区域，避免遮挡文字或相邻落点。

| 文件名 | 像素尺寸 | 用途 |
| --- | --- | --- |
| dusk.png、night.png | 1008×672 | 主菜单、选择对手，左侧预留菜单空间 |
| kitten.png、puppy.png | 82×82 | 棋钟和规则弹窗的透明全身像 |
| wisteria.png、evening.png | 362×121、320×80 | 标题和对局横幅 |
| lit.png、shade.png | 272×54 | 大按钮的高亮与常规状态 |
| small-lit.png、small-shade.png | 132×44 | 对局操作按钮 |
| select.png、victory.png | 40×40 | 选择和获胜光圈，显示在棋子后方 |
| glint.png | 16×18 | 菜单光点、换手标识 |
