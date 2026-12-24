"""独立棋手进程。每行接收一局的完整落点历史，返回当前手的坐标。"""

import json
import sys

from .board import Board, format_position, parse_position
from .constants import BLACK, opponent
from .players import HeuristicPlayer
from .rules import commit_turn, has_won, validate_turn


def respond(request):
    if not isinstance(request, dict) or not isinstance(request.get("turns"), list):
        raise ValueError("请提供按先后顺序排列的 turns 数组")
    budget = request.get("time_ms", 1250)
    if type(budget) is not int or not 10 <= budget <= 60000:
        raise ValueError("time_ms 应为 10 到 60000 之间的整数")
    board = Board()
    color = BLACK
    count = 1
    for turn in request["turns"]:
        if not isinstance(turn, list) or len(turn) != count:
            raise ValueError(f"当前手需要 {count} 个坐标")
        moves = [parse_position(pos) for pos in turn]
        validate_turn(board, moves, count)
        board = commit_turn(board, moves, color)
        if has_won(board, color, moves) or board.is_full():
            raise ValueError("对局已结束")
        color = opponent(color)
        count = 2

    player = HeuristicPlayer("高级 AI")
    player.color = color
    moves = player.choose_turn(board, count, seconds=budget / 1000)
    validate_turn(board, moves, count)
    return {"moves": [format_position(pos) for pos in moves]}


if __name__ == "__main__":
    for line in sys.stdin.buffer:
        try:
            result = respond(json.loads(line))
        except (ValueError, RecursionError) as error:
            result = {"error": str(error)}
        print(json.dumps(result), flush=True)
