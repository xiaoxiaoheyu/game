"""湖畔主题的位图资源和菜单光效。运行时只需要 Tk。"""

import math
import tkinter as tk
from pathlib import Path

from .constants import BLACK, WHITE

DEFAULT = Path(__file__).resolve().parents[1] / "themes" / "default"


def load_png(root, folder, name):
    """可选皮肤素材缺失或损坏时返回 None，由调用者决定回退方式。"""
    if not isinstance(name, str) or not name:
        return None
    try:
        return tk.PhotoImage(master=root, file=str(folder / name))
    except (OSError, tk.TclError):
        return None


class Artwork:
    """每个窗口保留一份图片引用，切换菜单和对局时不重复解码。"""

    def __init__(self, root, folder, theme):
        def sprite(name):
            path = f"assets/{name}.png"
            if folder.resolve() != DEFAULT:
                custom = load_png(root, folder, path)
                if custom:
                    return custom
            return tk.PhotoImage(master=root, file=str(DEFAULT / path))

        self.sunset = sprite("dusk")
        self.night = sprite("night")
        self.banner = sprite("evening")
        self.title = sprite("wisteria")
        self.spark = sprite("glint")
        self.selection = sprite("select")
        self.victory = sprite("victory")
        self.buttons = (sprite("shade"), sprite("lit"))
        self.small_buttons = (sprite("small-shade"), sprite("small-lit"))
        self.portraits = {BLACK: sprite("kitten"), WHITE: sprite("puppy")}
        self.board = load_png(root, folder, theme.board_image)
        self.pieces = {}
        for color, name in ((BLACK, theme.black_image), (WHITE, theme.white_image)):
            piece = load_png(root, folder, name)
            if piece:
                self.pieces[color] = piece


class LakeLights:
    """在远景上叠加少量动光，避开角色、棋盘和菜单热区。"""

    def __init__(self, scene, spark):
        self.scene = scene
        self.glints = [scene.create_image(0, 0, image=spark) for _ in range(6)]
        self.ripples = [scene.create_rectangle(0, 0, 0, 0, outline="") for _ in range(14)]
        self.fireflies = [scene.create_rectangle(0, 0, 0, 0, outline="") for _ in range(22)]

    def animate(self, t, night):
        c = self.scene
        # 让闪光依次亮起，避免同一时刻铺满天空。
        for i, (x, y) in enumerate(
            ((407, 78), (531, 144), (792, 70), (872, 181), (690, 369), (324, 541))
        ):
            visible = (t + i * 1.4) % 4.1 < 0.25
            c.coords(self.glints[i], x, y)
            c.itemconfigure(self.glints[i], state="normal" if visible else "hidden")

        # 反光带在两只动物之间。每条波纹随波峰变短直至消失。
        for i, item in enumerate(self.ripples):
            phase = i * 2.4 + t * 2
            x = 680 + round(16 * math.sin(i * 34 + t * 0.75))
            y = 322 + i * (10 if night else 13)
            width = round(14 * max(0, math.cos(phase)))
            c.coords(item, x - width, y, x + width, y + 2)
            c.itemconfigure(item, fill="#adfaff" if night else "#fff5ac")

        for i, item in enumerate(self.fireflies):
            # 以绝对时间定位，短暂卡顿后不会堆积动画帧。
            x = (i * 149 + 20 * math.sin(t * 0.8 + i)) % 1008
            y = 655 - (t * (7 + i % 5) + i * 81) % 535
            if (x > 358 and 307 < y < 612) or (night and 505 < y < 563):
                c.itemconfigure(item, state="hidden")
                continue
            light = math.sin(t * 2 + i * 7)
            size = 4 if light > 0.8 else 2
            c.coords(item, round(x), round(y), round(x) + size, round(y) + size)
            c.itemconfigure(
                item,
                state="hidden" if light < -0.4 else "normal",
                fill="#fffbb2" if light > 0.55 else "#ffb967",
            )
