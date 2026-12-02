#!/usr/bin/env python3
"""A small SGF parser (main line only), standard library only.

Parses the subset of SGF that scripts/analyze_sgf.py needs:
game info (SZ, KM, PB, PW, RE) and the B/W moves of the main line,
including passes. Variations are ignored: at a branch point the
first variation is followed, which is the main line by convention.

Board coordinates: KataGo / GTP style, e.g. "Q16" or "pass".
SGF columns run a-s left to right; board columns run A-T left to
right skipping "I". SGF rows run top to bottom; board rows are
numbered from the bottom.
"""

from dataclasses import dataclass, field

BOARD_COLUMNS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"  # no "I", as usual in Go


@dataclass
class Game:
    size_x: int = 19
    size_y: int = 19
    komi: float = 7.5
    black_name: str = "Black"
    white_name: str = "White"
    result: str = ""
    # Each move is (color, location) with color "B"/"W" and location
    # in board coordinates ("Q16") or "pass".
    moves: list = field(default_factory=list)


def sgf_to_board(coord, size_x=19, size_y=19):
    """Convert an SGF coordinate like "pd" to board style ("Q16").

    An empty value and "tt" (on boards up to 19x19) are passes.
    Returns "pass" for a pass, otherwise e.g. "Q16".
    """
    if coord is None:
        return "pass"
    coord = coord.strip().lower()
    if coord == "" or (coord == "tt" and size_x <= 19 and size_y <= 19):
        return "pass"
    if len(coord) != 2:
        raise ValueError(f"bad SGF coordinate: {coord!r}")
    x = ord(coord[0]) - ord("a")
    y_from_top = ord(coord[1]) - ord("a")
    if not (0 <= x < size_x and 0 <= y_from_top < size_y):
        raise ValueError(f"SGF coordinate off the board: {coord!r}")
    column = BOARD_COLUMNS[x]
    row = size_y - y_from_top
    return f"{column}{row}"


def _tokenize(text):
    """Split SGF text into '(', ')', ';' and ('PROP', name, [values])."""
    tokens = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in "();":
            tokens.append(ch)
            i += 1
        elif ch.isspace():
            i += 1
        elif ch.isalpha():
            j = i
            while j < n and text[j].isalpha():
                j += 1
            name = text[i:j]
            values = []
            i = j
            while i < n and text[i] == "[":
                i += 1
                buf = []
                while i < n and text[i] != "]":
                    if text[i] == "\\" and i + 1 < n:
                        i += 1  # escaped character, keep it literally
                    buf.append(text[i])
                    i += 1
                i += 1  # skip ']'
                values.append("".join(buf))
            tokens.append(("PROP", name, values))
        else:
            i += 1  # skip stray characters
    return tokens


class _Node:
    __slots__ = ("props", "children")

    def __init__(self):
        self.props = []      # list of (name, [values])
        self.children = []   # list of _Tree


class _Tree:
    __slots__ = ("nodes",)

    def __init__(self):
        self.nodes = []      # list of _Node, in order


def _parse_tree(tokens, pos):
    """Parse '(' sequence ')' starting at pos; return (_Tree, new_pos)."""
    tree = _Tree()
    assert tokens[pos] == "("
    pos += 1
    current = None
    while pos < len(tokens) and tokens[pos] != ")":
        tok = tokens[pos]
        if tok == ";":
            current = _Node()
            tree.nodes.append(current)
            pos += 1
        elif tok == "(":
            child, pos = _parse_tree(tokens, pos)
            if current is None:
                current = _Node()
                tree.nodes.append(current)
            current.children.append(child)
        elif isinstance(tok, tuple):
            if current is None:
                current = _Node()
                tree.nodes.append(current)
            current.props.append((tok[1], tok[2]))
            pos += 1
        else:
            pos += 1
    return tree, pos + 1  # skip ')'


def _main_line_nodes(tree):
    """Yield nodes along the main line (first variation at each branch)."""
    for node in tree.nodes:
        yield node
    # A branch hangs off the last node of a sequence in our parser.
    if tree.nodes:
        last = tree.nodes[-1]
        if last.children:
            yield from _main_line_nodes(last.children[0])


def parse_sgf(text):
    """Parse SGF text and return a Game (main line only)."""
    tokens = _tokenize(text)
    game = Game()
    start = tokens.index("(") if "(" in tokens else None
    if start is None:
        return game
    tree, _ = _parse_tree(tokens, start)
    for node in _main_line_nodes(tree):
        for name, values in node.props:
            if not values:
                continue
            value = values[0]
            if name == "SZ":
                parts = value.split(":")
                try:
                    game.size_x = int(parts[0])
                    game.size_y = int(parts[1]) if len(parts) > 1 else game.size_x
                except ValueError:
                    pass
            elif name == "KM":
                try:
                    game.komi = float(value)
                except ValueError:
                    pass
            elif name == "PB":
                game.black_name = value
            elif name == "PW":
                game.white_name = value
            elif name == "RE":
                game.result = value
            elif name in ("B", "W"):
                loc = sgf_to_board(value, game.size_x, game.size_y)
                game.moves.append((name, loc))
    return game


def load_sgf(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return parse_sgf(f.read())
