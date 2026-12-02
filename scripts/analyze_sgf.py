#!/usr/bin/env python3
"""Review a Go game (SGF) with KataGo's Analysis Engine.

Parses an SGF file, sends one analysis query per position to
`katago analysis`, and prints a plain-text report: a per-move table
(played move, Black's winrate, score lead, the engine's top move),
a winrate trend list, and the biggest winrate drops (likely mistakes).

Standard library only. Report language can be switched with
--lang en|zh|ja.

Example:
    python3 scripts/analyze_sgf.py game.sgf \\
        --katago /path/to/katago \\
        --model /path/to/model.bin.gz \\
        --config configs/analysis_example.cfg \\
        --visits 100 --lang en --out report.txt
"""

import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sgf_parser import load_sgf  # noqa: E402

STRINGS = {
    "en": {
        "description": "Review a Go game (SGF) with KataGo's Analysis Engine.",
        "title": "KataGo game review",
        "black": "Black",
        "white": "White",
        "players": "Players",
        "board": "Board",
        "komi": "Komi",
        "result": "Result",
        "moves": "Moves",
        "not_recorded": "(not recorded)",
        "table_heading": "Per-move table",
        "col_move": "Move",
        "col_color": "Color",
        "col_played": "Played",
        "col_winrate": "Winrate (Black)",
        "col_score": "Score lead (Black)",
        "col_engine": "Engine top move",
        "trend_heading": "Winrate trend (Black)",
        "after_start": "start",
        "after_move": "after move {n}",
        "drops_heading": "Biggest winrate drops",
        "no_drops": "No winrate drops found.",
        "drop": "drop",
        "engine_preferred": "engine preferred",
        "played": "played",
        "err_missing": "Error: file not found: {what}: {path}",
        "err_no_moves": "Error: no moves found in the SGF file: {path}",
        "err_engine_exit": "Error: the analysis engine exited before answering all queries.",
        "err_engine_start": "Error: could not start the analysis engine: {msg}",
        "err_bad_sgf": "Error: could not parse the SGF file: {msg}",
    },
    "zh": {
        "description": "使用 KataGo 分析引擎复盘一盘围棋（SGF）。",
        "title": "KataGo 棋局复盘报告",
        "black": "黑棋",
        "white": "白棋",
        "players": "对局者",
        "board": "棋盘",
        "komi": "贴目",
        "result": "结果",
        "moves": "手数",
        "not_recorded": "（未记录）",
        "table_heading": "逐手一览",
        "col_move": "手数",
        "col_color": "颜色",
        "col_played": "落子",
        "col_winrate": "胜率（黑）",
        "col_score": "目数差（黑）",
        "col_engine": "引擎首选",
        "trend_heading": "胜率走势（黑）",
        "after_start": "开局",
        "after_move": "第 {n} 手后",
        "drops_heading": "胜率下降最大的几手",
        "no_drops": "没有发现胜率下降。",
        "drop": "下降",
        "engine_preferred": "引擎首选",
        "played": "实际落子",
        "err_missing": "错误：找不到文件：{what}：{path}",
        "err_no_moves": "错误：SGF 文件中没有棋步：{path}",
        "err_engine_exit": "错误：分析引擎在回答全部查询前退出了。",
        "err_engine_start": "错误：无法启动分析引擎：{msg}",
        "err_bad_sgf": "错误：无法解析 SGF 文件：{msg}",
    },
    "ja": {
        "description": "KataGo の解析エンジンで囲碁の棋譜（SGF）を検討します。",
        "title": "KataGo 棋譜検討レポート",
        "black": "黒",
        "white": "白",
        "players": "対局者",
        "board": "盤面",
        "komi": "コミ",
        "result": "結果",
        "moves": "手数",
        "not_recorded": "（記録なし）",
        "table_heading": "一手ごとの一覧",
        "col_move": "手数",
        "col_color": "色",
        "col_played": "着手",
        "col_winrate": "勝率（黒）",
        "col_score": "リード（黒）",
        "col_engine": "エンジンの最善手",
        "trend_heading": "勝率の推移（黒）",
        "after_start": "開始時",
        "after_move": "{n} 手目まで",
        "drops_heading": "勝率が大きく下がった手",
        "no_drops": "勝率の低下は見つかりませんでした。",
        "drop": "低下",
        "engine_preferred": "エンジンの推奨手",
        "played": "実際の着手",
        "err_missing": "エラー：ファイルが見つかりません：{what}：{path}",
        "err_no_moves": "エラー：SGF ファイルに手がありません：{path}",
        "err_engine_exit": "エラー：解析エンジンがすべての問い合わせに答える前に終了しました。",
        "err_engine_start": "エラー：解析エンジンを起動できませんでした：{msg}",
        "err_bad_sgf": "エラー：SGF ファイルを解析できませんでした：{msg}",
    },
}


class ToolError(Exception):
    pass


def build_queries(game, visits, rules, komi):
    """One KataGo analysis query per position (0 = initial position)."""
    queries = []
    first_player = game.moves[0][0] if game.moves else "B"
    for i in range(len(game.moves) + 1):
        queries.append({
            "id": f"q{i}",
            "initialPlayer": first_player,
            "moves": [[color, loc] for color, loc in game.moves[:i]],
            "rules": rules,
            "komi": komi,
            "boardXSize": game.size_x,
            "boardYSize": game.size_y,
            "maxVisits": visits,
            "includeOwnership": False,
        })
    return queries


def run_engine(katago, model, config, queries):
    """Send all queries, return {id: response}. Raises ToolError."""
    try:
        proc = subprocess.Popen(
            [katago, "analysis", "-model", model, "-config", config],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True,
        )
    except OSError as e:
        raise ToolError(("engine_start", str(e)))
    try:
        for q in queries:
            proc.stdin.write(json.dumps(q) + "\n")
        proc.stdin.close()
    except (BrokenPipeError, OSError):
        proc.kill()
        raise ToolError(("engine_exit", None))
    responses = {}
    for _ in queries:
        line = proc.stdout.readline()
        if not line:
            proc.kill()
            raise ToolError(("engine_exit", None))
        line = line.strip()
        if not line:
            continue
        try:
            resp = json.loads(line)
        except json.JSONDecodeError:
            proc.kill()
            raise ToolError(("engine_exit", None))
        responses[resp.get("id")] = resp
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
    return responses


def position_stats(responses, count):
    """For each position: (black winrate, black score lead, top move)."""
    stats = []
    for i in range(count):
        resp = responses.get(f"q{i}", {})
        root = resp.get("rootInfo", {})
        winrate = float(root.get("winrate", 0.5))
        score = float(root.get("scoreLead", 0.0))
        infos = resp.get("moveInfos") or []
        top = infos[0].get("move", "-") if infos else "-"
        stats.append((winrate, score, top))
    return stats


def biggest_drops(game, stats, limit=5):
    """Top moves by how much the mover's winrate fell (percentage points)."""
    drops = []
    for idx, (color, loc) in enumerate(game.moves):
        before_wr, _, engine_top = stats[idx]      # position before the move
        after_wr = stats[idx + 1][0]               # position after the move
        mover_before = before_wr if color == "B" else 1.0 - before_wr
        mover_after = after_wr if color == "B" else 1.0 - after_wr
        drop = (mover_before - mover_after) * 100.0
        drops.append({
            "move_no": idx + 1, "color": color, "played": loc,
            "drop": drop, "engine_top": engine_top,
        })
    drops.sort(key=lambda d: d["drop"], reverse=True)
    return drops[:limit]


def bar(winrate, width=20):
    filled = int(round(winrate * width))
    return "#" * filled + "-" * (width - filled)


def build_report(game, stats, drops, s):
    lines = []
    lines.append(s["title"])
    lines.append("=" * 60)
    lines.append(f"{s['players']}: {s['black']} {game.black_name} / "
                 f"{s['white']} {game.white_name}")
    board_size = (f"{game.size_x}" if game.size_x == game.size_y
                  else f"{game.size_x}x{game.size_y}")
    lines.append(f"{s['board']}: {board_size}   {s['komi']}: {game.komi:g}   "
                 f"{s['moves']}: {len(game.moves)}")
    lines.append(f"{s['result']}: {game.result or s['not_recorded']}")
    lines.append("")
    lines.append(s["table_heading"])
    lines.append("-" * 60)
    header = (f"{s['col_move']:>4}  {s['col_color']:<6} {s['col_played']:<7} "
              f"{s['col_winrate']:>16} {s['col_score']:>18}  {s['col_engine']}")
    lines.append(header)
    for idx, (color, loc) in enumerate(game.moves):
        winrate, score, _ = stats[idx + 1]
        engine_top = stats[idx][2]
        color_name = s["black"] if color == "B" else s["white"]
        lines.append(
            f"{idx + 1:>4}  {color_name:<6} {loc:<7} "
            f"{winrate * 100:>15.1f}% {score:>18.1f}  {engine_top}")
    lines.append("")
    lines.append(s["trend_heading"])
    lines.append("-" * 60)
    for i, (winrate, _, _) in enumerate(stats):
        if i == 0:
            label = s["after_start"]
        else:
            label = s["after_move"].format(n=i)
        lines.append(f"{label:>12}: [{bar(winrate)}] {winrate * 100:5.1f}%")
    lines.append("")
    lines.append(s["drops_heading"])
    lines.append("-" * 60)
    shown = [d for d in drops if d["drop"] > 0]
    if not shown:
        lines.append(s["no_drops"])
    for d in shown:
        color_name = s["black"] if d["color"] == "B" else s["white"]
        lines.append(
            f"{s['col_move']} {d['move_no']} ({color_name}): "
            f"{s['played']} {d['played']}, {s['drop']} {d['drop']:.1f}, "
            f"{s['engine_preferred']} {d['engine_top']}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--lang", choices=["en", "zh", "ja"], default="en")
    known, _ = pre.parse_known_args(argv)
    s = STRINGS[known.lang]

    parser = argparse.ArgumentParser(description=s["description"])
    parser.add_argument("sgf", help="SGF file to review")
    parser.add_argument("--katago", required=True, help="path to the katago binary")
    parser.add_argument("--model", required=True, help="path to a KataGo net (.bin.gz)")
    parser.add_argument("--config", required=True, help="path to an analysis config file")
    parser.add_argument("--visits", type=int, default=100,
                        help="maxVisits per position (default: 100)")
    parser.add_argument("--rules", default="chinese",
                        help="rules for analysis (default: chinese)")
    parser.add_argument("--komi", type=float, default=None,
                        help="komi override (default: from the SGF)")
    parser.add_argument("--lang", choices=["en", "zh", "ja"], default="en",
                        help="report language: en, zh or ja (default: en)")
    parser.add_argument("--out", default=None,
                        help="also write the report to this file")
    args = parser.parse_args(argv)
    s = STRINGS[args.lang]

    for what, path in (("SGF", args.sgf), ("katago", args.katago),
                       ("model", args.model), ("config", args.config)):
        if not os.path.isfile(path):
            print(s["err_missing"].format(what=what, path=path), file=sys.stderr)
            return 1
    try:
        game = load_sgf(args.sgf)
    except (OSError, ValueError) as e:
        print(s["err_bad_sgf"].format(msg=e), file=sys.stderr)
        return 1
    if not game.moves:
        print(s["err_no_moves"].format(path=args.sgf), file=sys.stderr)
        return 1

    komi = args.komi if args.komi is not None else game.komi
    queries = build_queries(game, args.visits, args.rules, komi)
    try:
        responses = run_engine(args.katago, args.model, args.config, queries)
    except ToolError as e:
        kind, msg = e.args[0]
        if kind == "engine_start":
            print(s["err_engine_start"].format(msg=msg), file=sys.stderr)
        else:
            print(s["err_engine_exit"], file=sys.stderr)
        return 1

    stats = position_stats(responses, len(game.moves) + 1)
    drops = biggest_drops(game, stats)
    report = build_report(game, stats, drops, s)
    sys.stdout.write(report)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
