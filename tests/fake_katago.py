#!/usr/bin/env python3
"""A fake KataGo Analysis Engine for tests.

Reads line-delimited JSON queries on stdin and replies with one JSON
line per query. The values are deterministic functions of the number
of moves in the query, so tests can predict them. Any command-line
arguments (analysis -model X -config Y) are ignored.
"""

import json
import sys


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        query = json.loads(line)
        n = len(query.get("moves", []))
        winrate = 0.5 + ((n * 7) % 20 - 10) / 100.0
        score_lead = ((n * 13) % 17 - 8) / 2.0
        response = {
            "id": query.get("id"),
            "rootInfo": {
                "winrate": winrate,
                "scoreLead": score_lead,
                "currPlayer": "B" if n % 2 == 0 else "W",
            },
            "moveInfos": [
                {"move": "Q16", "winrate": winrate, "scoreLead": score_lead}
            ],
        }
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
