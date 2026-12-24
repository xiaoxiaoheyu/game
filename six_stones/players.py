from __future__ import annotations

from itertools import combinations
from time import perf_counter

from .board import Board, Position
from .constants import BLACK, WHITE, BOARD_SIZE, WIN_LENGTH
from .rules import DIRECTIONS


class Player:
    """棋手颜色由 Game 在开局时统一分配。"""

    def __init__(self, name: str):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("棋手名称不能为空")
        self.name = name
        self.color: int | None = None


class HumanPlayer(Player):
    """真人回合由界面提交落点。"""


def _windows():
    """预先列出四个方向的所有六格窗口。每个交叉点占整数的一位。"""
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            for dr, dc in DIRECTIONS:
                if Board.inside(r + dr * (WIN_LENGTH - 1), c + dc * (WIN_LENGTH - 1)):
                    yield sum(
                        1 << ((r + i * dr) * BOARD_SIZE + c + i * dc) for i in range(WIN_LENGTH)
                    )


WINDOWS = tuple(_windows())
FULL = (1 << BOARD_SIZE**2) - 1
CENTER = BOARD_SIZE // 2
CENTRALITY = {
    1 << (r * BOARD_SIZE + c): BOARD_SIZE - abs(r - CENTER) - abs(c - CENTER)
    for r in range(BOARD_SIZE)
    for c in range(BOARD_SIZE)
}
WIN = 100_000_000
# 对同一个六格窗口，增加一颗棋子的边际价值。四子起即有下一手胜点。
WEIGHT = (0, 3, 32, 290, 2600, 5600, WIN)


def _bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def _threats(own, other):
    """一个无对方棋子的窗口缺一或两点时，其空位集就是一步胜法。"""
    return {
        line & ~own
        for line in WINDOWS
        if not line & other and (line & own).bit_count() >= WIN_LENGTH - 2
    }


def _covers(threats):
    """枚举能同时封住所有威胁的最小落点集，包括交叉点一子双防。"""
    if not threats:
        return [0]
    covers = []
    for first in _bits(min(threats, key=int.bit_count)):
        rest = [line for line in threats if not line & first]
        if not rest:
            covers.append(first)
        else:
            shared = rest[0]
            for line in rest[1:]:
                shared &= line
            covers.extend(first | second for second in _bits(shared))
    return covers


def _rank(own, other, count):
    """整手候选排序。胜负点扫描全盘，只有安静局面的扩展点会被截断。"""
    empty = FULL ^ (own | other)
    if not empty:
        return [], 0
    wins = _threats(own, other)
    for move in wins:
        if 0 < move.bit_count() <= count:
            if move.bit_count() < count and empty ^ move:
                move |= next(_bits(empty ^ move))
            return [move], WIN

    threats = _threats(other, own)
    covers = [m for m in _covers(threats) if m.bit_count() <= count]
    points = {}
    bonus = {}
    value = 0
    for line in WINDOWS:
        a, b = line & own, line & other
        if bool(a) == bool(b):
            continue
        n = (a or b).bit_count()
        if n >= WIN_LENGTH:
            continue
        value += WEIGHT[n] if a else -WEIGHT[n]
        holes = list(_bits(line ^ (a or b)))
        weight = WEIGHT[n + 1] - WEIGHT[n]
        for p in holes:
            points[p] = points.get(p, CENTRALITY[p]) + weight
        # 同一窗口中双子协同的额外收益。防守只需堵一个空位，避免重复计分。
        if n >= 2:
            extra = WEIGHT[n + 2] - WEIGHT[n + 1] - weight if a else -weight
            for x, y in combinations(holes, 2):
                key = x | y
                bonus[key] = bonus.get(key, 0) + extra

    if len(points) < 2:
        for p in _bits(empty):
            points.setdefault(p, CENTRALITY[p])
    top = sorted(points, key=points.get, reverse=True)[:18]
    if count == 1 or empty.bit_count() == 1:
        return sorted(covers if threats and covers else top, key=points.get, reverse=True), value

    if threats and covers:
        pairs = set()
        for block in covers:
            if block.bit_count() == 2:
                pairs.add(block)
            else:
                pairs.update(block | p for p in top if p != block)
    else:
        pairs = {x | y for x, y in combinations(top, 2)}
        pairs.update(bonus)
        if threats:
            # 无法全部防住时仍须合法提交，优先覆盖最多的胜法。
            value = -WIN

    def score(pair):
        x = pair & -pair
        covered = sum(bool(pair & line) for line in threats) if threats and not covers else 0
        return covered * WIN + points[x] + points[pair ^ x] + bonus.get(pair, 0)

    return sorted(pairs, key=score, reverse=True), value


def _search(own, other, depth, alpha, beta, deadline, ply=0, preferred=0):
    """按整手进行限宽 Alpha-Beta 搜索，得分始终从当前行棋方看。"""
    if perf_counter() >= deadline:
        raise TimeoutError
    if depth == 0:
        # 叶结点只估值，不再生成下一手的全部组合。
        value = 0
        for line in WINDOWS:
            a, b = line & own, line & other
            if not b:
                n = a.bit_count()
                if n >= WIN_LENGTH - 2:
                    return WIN - ply, 0
                value += WEIGHT[n]
            elif not a:
                value -= WEIGHT[b.bit_count()]
        return value, 0

    moves, value = _rank(own, other, 2)
    if not moves:
        return 0, 0
    if abs(value) == WIN:
        return (value - ply if value > 0 else value + ply), moves[0]

    if preferred in moves:
        moves.remove(preferred)
        moves.insert(0, preferred)
    best, choice = -WIN, moves[0]
    for move in moves[: 28 if not ply else 9 if ply == 1 else 5]:
        # 对方两子也无法同时封住，下一次轮到己方必胜。先检查对方有无即胜。
        after = own | move
        threats = _threats(after, other)
        if threats and not _covers(threats) and not _threats(other, after):
            return WIN - ply - 2, move
        reply, _ = _search(other, after, depth - 1, -beta, -alpha, deadline, ply + 1)
        if -reply > best:
            best, choice = -reply, move
        alpha = max(alpha, best)
        if alpha >= beta:
            break
    return best, choice


class HeuristicPlayer(Player):
    """单一电脑棋手。可由裁判程序直接调用，不依赖图形界面。"""

    def choose_turn(self, board: Board, stone_count: int, *, seconds=1.25) -> list[Position]:
        if self.color not in (BLACK, WHITE):
            raise RuntimeError("电脑棋手尚未分配黑白颜色")
        if type(stone_count) is not int or stone_count not in (1, 2):
            raise ValueError("每回合只能选择 1 或 2 颗棋子")
        deadline = perf_counter() + seconds
        own = other = 0
        for r, row in enumerate(board.grid):
            for c, color in enumerate(row):
                bit = 1 << (r * BOARD_SIZE + c)
                if color == self.color:
                    own |= bit
                elif color:
                    other |= bit
        if not own and not other and stone_count == 1:
            return [(CENTER, CENTER)]
        moves, value = _rank(own, other, stone_count)
        if not moves:
            return []
        choice = moves[0]
        # 超出预算时只使用上一次完整搜索的结果，不让半层评估影响选点。
        if stone_count == 2 and len(moves) > 1 and abs(value) < WIN:
            for depth in range(1, 7):
                try:
                    value, choice = _search(
                        own, other, depth, -WIN, WIN, deadline, preferred=choice
                    )
                except TimeoutError:
                    break
                if abs(value) >= WIN - 10:
                    break
        return [divmod(p.bit_length() - 1, BOARD_SIZE) for p in _bits(choice)]
