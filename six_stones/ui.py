from __future__ import annotations

import json
import math
import queue
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from .board import Board, Position, format_position
from .constants import BLACK, BOARD_SIZE, COLOR_NAMES, EMPTY, WHITE, WIN_LENGTH
from .game import Game, GameStatus
from .logging_utils import save_game
from .pixel_art import Artwork, LakeLights
from .players import HeuristicPlayer, HumanPlayer
from .rules import DIRECTIONS
from .theme import Theme

WIDTH, HEIGHT = 1008, 672
FONT = "Microsoft YaHei UI"
INK, CREAM, GOLD, MINT = "#201d39", "#fff2c8", "#ffbd64", "#88e0c2"


def box(canvas, x, y, w, h, color, **options):
    """阶梯切角与场景像素对齐。"""
    return canvas.create_polygon(
        x + 6,
        y,
        x + w - 6,
        y,
        x + w - 6,
        y + 3,
        x + w - 3,
        y + 3,
        x + w - 3,
        y + 6,
        x + w,
        y + 6,
        x + w,
        y + h - 6,
        x + w - 3,
        y + h - 6,
        x + w - 3,
        y + h - 3,
        x + w - 6,
        y + h - 3,
        x + w - 6,
        y + h,
        x + 6,
        y + h,
        x + 6,
        y + h - 3,
        x + 3,
        y + h - 3,
        x + 3,
        y + h - 6,
        x,
        y + h - 6,
        x,
        y + 6,
        x + 3,
        y + 6,
        x + 3,
        y + 3,
        x + 6,
        y + 3,
        fill=color,
        **options,
    )


class Button(tk.Canvas):
    def __init__(self, parent, text, command, images, primary=False):
        self.images = images
        width, height = images[0].width(), images[0].height()
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent["bg"],
            highlightthickness=0,
            cursor="hand2",
            takefocus=True,
        )
        self.command, self.text = command, text
        self.w, self.h = width, height
        self.primary, self.enabled = primary, True
        self.hover = self.pressed = False
        for event, active in (("Enter", True), ("Leave", False)):
            self.bind("<" + event + ">", lambda e, active=active: self.highlight(active))
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<ButtonRelease-1>", self.release)
        self.bind("<FocusIn>", lambda e: self.paint())
        self.bind("<FocusOut>", lambda e: self.paint())
        for key in ("<Return>", "<space>"):
            self.bind(key, lambda e: self.invoke())
        self.paint()

    def highlight(self, active):
        self.hover = active
        self.pressed = False
        self.paint()

    def press(self, event):
        if self.enabled:
            self.focus_set()
            self.pressed = True
            self.paint()

    def release(self, event):
        inside = 0 <= event.x < self.w and 0 <= event.y < self.h
        self.pressed = False
        self.paint()
        if inside:
            self.invoke()

    def invoke(self):
        if self.enabled:
            self.command()

    def set_state(self, enabled, text=None):
        if enabled != self.enabled or (text is not None and text != self.text):
            self.text = text or self.text
            self.enabled = enabled
            self.configure(cursor="hand2" if enabled else "arrow", takefocus=enabled)
            self.paint()

    def paint(self):
        self.delete("all")
        hot = self.enabled and (self.hover or self.focus_get() == self)
        lit = self.enabled and (self.primary or hot)
        y = 2 if self.pressed else (-2 if hot else 0)
        fg = (INK if lit else CREAM) if self.enabled else "#9892ba"
        self.create_image(self.w // 2, self.h // 2 + y, image=self.images[lit])
        self.create_text(
            self.w // 2 - (0 if self.primary else 4),
            self.h // 2 - 2 + y,
            text=self.text,
            fill=fg,
            font=(FONT, -18 if self.primary else -15, "bold"),
        )


class SixStonesApp:
    def __init__(self, root: tk.Tk, theme: Theme, theme_dir: Path):
        self.root, self.theme = root, theme
        self.preferences_path = Path.home() / ".six_stones" / "preferences.json"
        self.current = None
        root.title("六子棋  ·  湖畔棋社")
        root.resizable(False, False)
        root.configure(bg=INK)
        self.art = Artwork(root, theme_dir, theme)
        if BLACK in self.art.pieces:
            root.iconphoto(True, self.art.pieces[BLACK])
        self.show_main_menu()

    def show(self, widget):
        if self.current is not None:
            self.current.destroy()
        self.current = widget
        widget.pack()

    def show_main_menu(self):
        scene = tk.Canvas(self.root, width=WIDTH, height=HEIGHT, bg=INK, highlightthickness=0)
        self.show(scene)
        self.scene = scene
        self.backdrop = self.art.sunset.copy()
        scene.create_image(0, 0, image=self.backdrop, anchor="nw")
        self.lights = LakeLights(scene, self.art.spark)
        self.modes = False
        self.revealed = WIDTH
        self.menu(False)
        self.started = time.monotonic()
        self.animate()

    def menu(self, modes):
        scene = self.scene
        scene.delete("menu")
        if modes != self.modes:
            self.modes = modes
            self.revealed = 0
            self.transition_start = time.monotonic()
        self.index = 0
        items = (
            [("人机挑战", self.challenge), ("双人同屏", self.friends), ("返回", self.show_home)]
            if modes
            else [
                ("开始游玩", self.enter_play_menu),
                ("游玩规则", self.show_rules_notice),
                ("退出游戏", self.root.destroy),
            ]
        )
        self.actions = items
        self.pointer_y = 332
        scene.create_image(188, 157, image=self.art.title, tags="menu")
        scene.create_text(
            188,
            245,
            text="选 择 对 手" if modes else "C O N N E C T    S I X",
            font=(FONT, -17, "bold"),
            fill=CREAM,
            tags="menu",
        )
        for x in (75, 301):
            scene.create_image(x, 245, image=self.art.spark, tags="menu")
        for i, (title, _) in enumerate(items):
            y = 306 + i * 65
            tag = f"item{i}"
            tags = ("menu", tag)
            scene.create_image(188, y + 27, image=self.art.buttons[0], tags=(*tags, f"face{i}"))
            scene.create_text(
                188,
                y + 25,
                text=title,
                font=(FONT, -21, "bold"),
                fill=CREAM,
                tags=(*tags, f"label{i}"),
            )
            scene.tag_bind(tag, "<Enter>", lambda e, i=i: self.select(i))
            scene.tag_bind(tag, "<Leave>", lambda e: scene.configure(cursor=""))
            scene.tag_bind(tag, "<ButtonRelease-1>", lambda e, i=i: self.activate(i))
        scene.create_image(
            29, 332, image=self.art.spark, state="disabled", tags=("menu", "pointer")
        )
        if modes:
            scene.create_text(
                188,
                534,
                text="随机执色    ·    每方 10 分钟",
                font=(FONT, -15, "bold"),
                fill=CREAM,
                tags="menu",
            )
        scene.bind("<Up>", lambda e: self.select((self.index - 1) % 3, False))
        scene.bind("<Down>", lambda e: self.select((self.index + 1) % 3, False))
        scene.bind("<Return>", lambda e: self.activate(self.index))
        scene.bind("<space>", lambda e: self.activate(self.index))
        scene.bind("<Escape>", lambda e: self.show_home() if modes else None)
        scene.focus_set()
        self.select(0, False)
        self.entered = time.monotonic()

    def select(self, index, mouse=True):
        self.index = index
        if mouse:
            self.scene.configure(cursor="hand2")
        for i in range(3):
            self.scene.itemconfigure(f"face{i}", image=self.art.buttons[index == i])
            self.scene.itemconfigure(f"label{i}", fill=INK if index == i else CREAM)

    def activate(self, index):
        self.actions[index][1]()

    def animate(self):
        """只更新本帧新揭开的场景条带，输入和动画共用 Tk 事件循环。"""
        scene = self.scene
        now = time.monotonic()
        age = now - self.entered
        t = now - self.started
        if self.revealed < WIDTH:
            source = self.art.night if self.modes else self.art.sunset
            edge = round(WIDTH * (1 - max(0, 1 - (now - self.transition_start) / 0.45) ** 2))
            # 由右向左扫过湖面。切换途中返回时从当前画面继续。
            if edge > self.revealed:
                x = WIDTH - edge
                scene.tk.call(
                    str(self.backdrop),
                    "copy",
                    str(source),
                    "-from",
                    x,
                    0,
                    WIDTH - self.revealed,
                    HEIGHT,
                    "-to",
                    x,
                    0,
                )
                self.revealed = edge
        self.lights.animate(t, self.modes)
        self.pointer_y += (332 + 65 * self.index - self.pointer_y) * 0.45
        scene.coords("pointer", 33 + round(4 * math.sin(5 * t)), round(self.pointer_y))
        for i in range(3):
            progress = min(1, max(0, (age - i * 0.045) * 3.8))
            x = 188 - round(32 * (1 - progress) ** 3)
            scene.coords(f"face{i}", x, 333 + i * 65)
            scene.coords(f"label{i}", x, 331 + i * 65)
        scene.after(40, self.animate)

    def show_home(self):
        self.menu(False)

    def show_play_menu(self):
        self.menu(True)

    def enter_play_menu(self):
        try:
            pref = json.loads(self.preferences_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pref = {}
        if isinstance(pref, dict) and pref.get("hide_play_rules") is True:
            self.show_play_menu()
        else:
            self.show_rules_notice(entering=True)

    def show_rules_notice(self, entering=False):
        dialog = tk.Toplevel(self.root)
        dialog.title("游玩规则")
        dialog.transient(self.root)
        dialog.configure(bg=INK, padx=32, pady=26)
        dialog.resizable(False, False)
        header = tk.Frame(dialog, bg=INK)
        header.pack(pady=(0, 12))
        tk.Label(header, image=self.art.portraits[BLACK], bg=INK).pack(side="left")
        tk.Label(header, text="游玩规则", font=(FONT, -24, "bold"), bg=INK, fg=GOLD).pack(
            side="left", padx=18
        )
        tk.Label(header, image=self.art.portraits[WHITE], bg=INK).pack(side="left")
        for rule in (
            "随机执色，黑猫先落 1 子，白狗随后。",
            "此后每手选 2 个交叉点，一起确认。",
            "再次点击可取消选择，确认后不能悔棋。",
            "横、竖或斜向连成至少 6 子获胜。",
            "棋盘下满未分胜负则和棋，每方限时 10 分钟。",
        ):
            tk.Label(dialog, text=rule, font=(FONT, -16), fg=CREAM, bg=INK).pack(anchor="w", pady=5)
        hide = tk.BooleanVar()
        if entering:
            tk.Checkbutton(
                dialog,
                text="以后不再显示",
                variable=hide,
                bg=INK,
                fg=MINT,
                activebackground=INK,
                activeforeground=CREAM,
                selectcolor=INK,
                font=(FONT, -15),
            ).pack(anchor="w", pady=8)

        def accept():
            if hide.get():
                try:
                    self.preferences_path.parent.mkdir(parents=True, exist_ok=True)
                    self.preferences_path.write_text('{"hide_play_rules":true}', encoding="utf-8")
                except OSError:
                    messagebox.showwarning("设置未保存", "无法保存偏好设置。", parent=dialog)
            dialog.destroy()
            self.scene.focus_set()
            if entering:
                self.show_play_menu()

        button = Button(dialog, "我知道了", accept, self.art.buttons, primary=True)
        button.pack(pady=(14, 0))
        dialog.update_idletasks()
        x = self.root.winfo_rootx() + (WIDTH - dialog.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + (HEIGHT - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")
        dialog.grab_set()
        button.focus_set()

    def challenge(self):
        self.start_game(HumanPlayer("玩家"), HeuristicPlayer("高级 AI"), "人机挑战")

    def friends(self):
        self.start_game(HumanPlayer("玩家 A"), HumanPlayer("玩家 B"), "双人同屏")

    def start_game(self, player_a, player_b, title):
        game = Game(player_a, player_b, total_time=600)
        self.show(GameView(self, game, title))


class GameView(tk.Frame):
    CELL = 32
    MARGIN = 34

    def __init__(self, app, game, title):
        super().__init__(app.root, bg=app.theme.background_color, width=WIDTH, height=HEIGHT)
        self.app, self.game, self.theme = app, game, app.theme
        self.selected: list[Position] = []
        self.running = True
        self.thinking = False
        self.results = queue.Queue()
        self.hover_position = None
        self.canvas = tk.Canvas(self, width=644, height=644, bg=self["bg"], highlightthickness=0)
        self.canvas.place(x=14, y=14)
        self.canvas.bind("<Motion>", self.on_board_hover)
        self.canvas.bind("<Leave>", self.clear_hover)
        self.canvas.bind("<Button-1>", self.on_board_click)
        self.surface()
        self.panel = tk.Canvas(
            self, width=320, height=644, bg=self.theme.panel_color, highlightthickness=0
        )
        self.panel.place(x=674, y=14)
        panel = self.panel
        panel.create_image(0, 0, image=app.art.banner, anchor="nw")
        for dx, dy, color in ((-2, 0, INK), (2, 0, INK), (0, -2, INK), (0, 2, INK), (0, 0, CREAM)):
            panel.create_text(
                20 + dx, 37 + dy, text=title, font=(FONT, -25, "bold"), fill=color, anchor="w"
            )
        for color, y in ((BLACK, 124), (WHITE, 220)):
            box(panel, 16, y - 43, 288, 86, self.theme.background_color, tags=f"card{color}")
            panel.create_image(63, y, image=app.art.portraits[color], tags=f"avatar{color}")
            panel.create_text(
                117,
                y - 18,
                text=COLOR_NAMES[color] + "  /  " + game.players[color].name,
                fill=self.theme.text_color,
                font=(FONT, -16, "bold"),
                anchor="w",
            )
            panel.create_text(
                115,
                y + 14,
                fill=self.theme.text_color,
                font=("Consolas", -33, "bold"),
                anchor="w",
                tags=f"clock{color}",
            )
        panel.create_image(282, 124, image=app.art.spark, tags="turn")
        panel.create_text(
            160, 305, font=(FONT, -21, "bold"), fill=self.theme.accent_color, tags="status"
        )
        panel.create_text(160, 343, font=(FONT, -16), fill=self.theme.text_color, tags="selection")
        panel.create_text(160, 381, font=(FONT, -15), fill=self.theme.muted_text_color, tags="last")
        self.confirm_button = Button(
            panel, "确认落子", self.submit_human, app.art.buttons, primary=True
        )
        self.clear_button = Button(panel, "重新选择", self.clear_selection, app.art.small_buttons)
        self.pause_button = Button(panel, "暂停", self.toggle, app.art.small_buttons)
        for button, x, y in (
            (self.confirm_button, 160, 445),
            (self.clear_button, 89, 510),
            (self.pause_button, 231, 510),
            (Button(panel, "保存棋谱", self.save, app.art.small_buttons), 89, 567),
            (Button(panel, "回主菜单", self.leave, app.art.small_buttons), 231, 567),
        ):
            panel.create_window(x, y, window=button)
        panel.create_text(
            160,
            617,
            text="首手一子    /    此后双子    /    六连胜",
            fill=self.theme.muted_text_color,
            font=(FONT, -14),
        )
        self.drop_offset = 0
        self.last_drop = self.start = time.monotonic()
        self.draw()
        self.game.start_current_clock()
        self.tick()

    def point(self, row, col):
        return self.MARGIN + col * self.CELL, self.MARGIN + row * self.CELL

    def surface(self):
        c, t = self.canvas, self.theme
        box(c, 0, 0, 644, 644, t.board_alt_color)
        box(c, 4, 4, 636, 633, t.board_color)
        if self.app.art.board:
            c.create_image(0, 0, image=self.app.art.board, anchor="nw")
        else:
            c.create_line(9, 6, 635, 6, fill=t.grass_highlight_color, width=3)
        for i in range(BOARD_SIZE):
            p = self.point(i, i)[0]
            c.create_line(34, p, 610, p, fill=t.line_color)
            c.create_line(p, 34, p, 610, fill=t.line_color)
            for x, y, name in ((p, 16, chr(65 + i)), (16, p, str(i + 1))):
                c.create_text(x, y, text=name, font=("Consolas", -13, "bold"), fill="#643e39")
        for row in (3, 9, 15):
            for col in (3, 9, 15):
                x, y = self.point(row, col)
                c.create_rectangle(x - 3, y - 3, x + 3, y + 3, fill="#744039", outline="")
        for x in (13, 630):
            for y in (13, 627):
                c.create_rectangle(x - 3, y - 3, x + 3, y + 3, fill=t.board_alt_color, outline="")

    def can_play(self):
        return (
            self.running
            and self.game.status == GameStatus.RUNNING
            and isinstance(self.game.players[self.game.current_color], HumanPlayer)
        )

    def draw(self):
        g, c = self.game, self.canvas
        c.delete("stone")
        for r, row in enumerate(g.board.grid):
            for col, color in enumerate(row):
                if color != EMPTY:
                    self.stone((r, col), color, last=(r, col) in g.last_moves)
        for pos in self.selected:
            self.stone(pos, g.current_color, selected=True)
        if self.drop_offset:
            self.canvas.move("drop", 0, self.drop_offset)
        self.refresh_panel()

    def stone(self, pos, color, selected=False, last=False):
        x, y = self.point(*pos)
        c = self.canvas
        if selected:
            ring = c.create_image(x, y, image=self.app.art.selection, tags="stone")
            # 光圈略宽于一格，始终放在相邻角色下方。
            c.tag_lower(ring, "stone")
        tags = ("stone", "drop") if last else ("stone",)
        if color in self.app.art.pieces:
            c.create_image(x, y, image=self.app.art.pieces[color], tags=tags)
        else:
            c.create_oval(
                x - 13,
                y - 13,
                x + 13,
                y + 13,
                outline="#633534",
                fill=self.theme.black_color if color == BLACK else self.theme.white_color,
                tags=tags,
            )
        if last and self.game.status == GameStatus.RUNNING:
            c.create_rectangle(
                x + 9, y + 9, x + 15, y + 15, fill="#f03d37", outline=CREAM, tags=tags
            )

    def refresh_panel(self):
        g, p, t = self.game, self.panel, self.theme
        active = g.status == GameStatus.RUNNING
        count = g.expected_stones if active else 0
        for color in (BLACK, WHITE):
            p.itemconfigure(
                f"card{color}",
                fill=t.shadow_color if g.current_color == color else t.background_color,
            )
        status = f"第 {g.turn_number} 手   ·   {COLOR_NAMES[g.current_color]}行棋"
        positions = "   ".join(map(format_position, self.selected))
        hint = (
            f"已选 {len(self.selected)} / {count}    {positions}"
            if positions
            else f"请选择 {count} 个落点"
        )
        if not active:
            status = "和棋" if not g.winner else COLOR_NAMES[g.winner] + "获胜"
            hint = {GameStatus.DRAW: "棋盘已满", GameStatus.TIMEOUT: "对方超时"}.get(
                g.status, "六子连珠"
            )
        elif not self.running:
            status, hint = "已暂停", "继续后恢复计时"
        elif not self.can_play():
            hint = "电脑思考中"
        p.itemconfigure("status", text=status)
        p.itemconfigure("selection", text=hint)
        p.itemconfigure(
            "last",
            text=(
                "上一手   " + "   ".join(map(format_position, g.last_moves))
                if g.last_moves
                else "黑方先行"
            ),
        )
        self.confirm_button.set_state(self.can_play() and len(self.selected) == count)
        self.clear_button.set_state(self.can_play() and bool(self.selected))
        self.pause_button.set_state(active, "暂停" if self.running or not active else "继续")

    def locate(self, event):
        return round((event.y - self.MARGIN) / self.CELL), round(
            (event.x - self.MARGIN) / self.CELL
        )

    def clear_hover(self, event=None):
        self.canvas.delete("hover")
        self.hover_position = None

    def on_board_hover(self, event):
        pos = self.locate(event)
        if pos == self.hover_position:
            return
        self.clear_hover()
        if (
            self.can_play()
            and self.game.board.is_empty(*pos)
            and pos not in self.selected
            and len(self.selected) < self.game.expected_stones
        ):
            self.hover_position = pos
            x, y = self.point(*pos)
            for a in (-1, 1):
                for b in (-1, 1):
                    self.canvas.create_line(
                        x + 6 * a,
                        y + 13 * b,
                        x + 13 * a,
                        y + 13 * b,
                        x + 13 * a,
                        y + 6 * b,
                        fill="#924137",
                        width=3,
                        tags="hover",
                    )

    def on_board_click(self, event):
        pos = self.locate(event)
        if not self.can_play() or not self.game.board.is_empty(*pos):
            return
        self.clear_hover()
        if pos in self.selected:
            self.selected.remove(pos)
        elif len(self.selected) < self.game.expected_stones:
            self.selected.append(pos)
            self.pulse(pos)
        self.draw()

    def pulse(self, pos):
        """选中时四角短暂向外展开，动画与棋盘逻辑互不阻塞。"""
        x, y = self.point(*pos)
        tag = f"pulse{pos[0]}_{pos[1]}"

        def step(frame):
            self.canvas.delete(tag)
            if frame == 6 or pos not in self.selected:
                return
            d = 12 + frame * 2
            for a in (-1, 1):
                for b in (-1, 1):
                    self.canvas.create_rectangle(
                        x + a * d - 1,
                        y + b * d - 1,
                        x + a * d + 2,
                        y + b * d + 2,
                        fill=CREAM,
                        outline="",
                        tags=tag,
                    )
            self.after(32, step, frame + 1)

        step(0)

    def clear_selection(self):
        self.selected.clear()
        self.draw()

    def submit_human(self):
        if self.can_play() and len(self.selected) == self.game.expected_stones:
            self.commit(self.selected[:])

    def commit(self, moves, *, animate_drop=False):
        try:
            self.game.submit_turn(moves)
        except TimeoutError:
            self.finish()
            return
        except ValueError as err:
            self.toggle()
            messagebox.showerror("落子失败", str(err), parent=self)
            return
        self.selected.clear()
        self.clear_hover()
        self.last_drop = time.monotonic()
        # 玩家选点时棋子已经就位，确认时只撤下光圈。仅电脑新落的棋子从上方入场。
        self.drop_offset = -12 if animate_drop else 0
        self.draw()
        if self.game.status != GameStatus.RUNNING:
            self.finish()
        else:
            self.game.start_current_clock()

    def advance(self):
        g = self.game
        player = g.players[g.current_color]
        board, count = g.board.copy(), g.expected_stones
        budget = max(0.005, min(1.25, g.clocks[g.current_color].remaining() / 20))
        results = self.results
        self.thinking = True

        def calculate():
            # 线程只接触棋盘副本，Tk 主线程负责检查棋钟、暂停和提交。
            try:
                if isinstance(player, HeuristicPlayer):
                    moves = player.choose_turn(board, count, seconds=budget)
                else:
                    moves = player.choose_turn(board, count)
                results.put(moves)
            except Exception as err:
                results.put(err)

        threading.Thread(target=calculate, daemon=True).start()

    def tick(self):
        g, p = self.game, self.panel
        elapsed = time.monotonic() - self.start
        age = time.monotonic() - self.last_drop
        if self.running and g.check_timeout():
            self.finish()
        if self.running and not self.can_play():
            if not self.thinking:
                self.advance()
            elif not self.results.empty() and (
                age > 0.32 or g.clocks[g.current_color].remaining() < 1
            ):
                value = self.results.get_nowait()
                self.thinking = False
                if isinstance(value, Exception):
                    self.toggle()
                    messagebox.showerror("计算中断", str(value), parent=self)
                else:
                    self.commit(value, animate_drop=True)
                    age = 0
            elif self.thinking:
                p.itemconfigure("selection", text="电脑思考中" + "·" * (int(elapsed * 4) % 4))

        # 换手标记滑动、棋子落下和角色起伏都由同一帧循环驱动。
        if self.drop_offset:
            offset = -round(12 * max(0, 1 - age / 0.19) ** 2)
            self.canvas.move("drop", 0, offset - self.drop_offset)
            self.drop_offset = offset
        progress = 1 - max(0, 1 - age / 0.28) ** 3 if self.running and g.turn_number > 1 else 1
        y = 124 + 96 * (progress if g.current_color == WHITE else 1 - progress)
        p.coords("turn", 282, round(y))
        for color in (BLACK, WHITE):
            left = math.ceil(g.clocks[color].remaining())
            p.itemconfigure(
                f"clock{color}",
                text=f"{left//60:02d}:{left%60:02d}",
                fill="#ff957d" if left <= 30 else self.theme.text_color,
            )
            active = self.running and g.current_color == color
            lift = round(1.5 * (1 + math.sin(elapsed * 3))) if active else 0
            p.coords(f"avatar{color}", 63, (124 if color == BLACK else 220) - lift)
        if g.status == GameStatus.RUNNING or age < 0.35:
            self.after(40, self.tick)

    def toggle(self):
        if self.game.status != GameStatus.RUNNING:
            return
        self.running = not self.running
        if self.running:
            self.game.start_current_clock()
        else:
            self.game.clocks[self.game.current_color].stop()
            self.clear_hover()
        self.refresh_panel()

    def finish(self):
        self.running = False
        self.selected.clear()
        self.clear_hover()
        self.drop_offset = 0
        self.draw()
        if self.game.status in (GameStatus.BLACK_WIN, GameStatus.WHITE_WIN):
            self.highlight_win()
        self.save(automatic=True)

    def highlight_win(self):
        """从最后两个落点沿四条轴找完整连线，逐点亮起，长连也完整展示。"""
        board = self.game.board
        for r, c in self.game.last_moves:
            for dr, dc in DIRECTIONS:
                run = [(r, c)]
                for sign in (-1, 1):
                    i, j = r + dr * sign, c + dc * sign
                    while Board.inside(i, j) and board.get(i, j) == self.game.winner:
                        if sign < 0:
                            run.insert(0, (i, j))
                        else:
                            run.append((i, j))
                        i, j = i + dr * sign, j + dc * sign
                if len(run) >= WIN_LENGTH:
                    for k, pos in enumerate(run):
                        x, y = self.point(*pos)
                        self.after(95 * k, self.light_stone, x, y)
                    return

    def light_stone(self, x, y):
        # 将胜利底色插在网格和棋子之间，保留完整的猫耳和狗脸。
        tile = self.canvas.create_image(x, y, image=self.app.art.victory)
        self.canvas.tag_lower(tile, "stone")

    def save(self, automatic=False):
        try:
            path = save_game(self.game)
        except OSError as error:
            messagebox.showerror("棋谱未保存", str(error), parent=self)
            return
        if automatic:
            self.panel.itemconfigure("last", text="棋谱已自动保存")
        else:
            messagebox.showinfo("棋谱已保存", str(path), parent=self)

    def leave(self):
        self.running = False
        self.game.clocks[self.game.current_color].stop()
        self.app.show_main_menu()
