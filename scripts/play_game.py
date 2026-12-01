#!/usr/bin/env python3
"""
Interactive Neon Tic-Tac-Toe Engine for Pranjal3125's GitHub Profile README.
Triggered by GitHub Issues (`game:move:<1-9>` or `game:reset`) via GitHub Actions.
Uses Python standard library only.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "game_state.json"
README_FILE = ROOT / "README.md"
REPO = "Pranjal3125/Pranjal3125"

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]


def default_state() -> dict:
    return {
        "board": [""] * 9,
        "status": "ACTIVE",  # ACTIVE, PLAYER_WIN, AI_WIN, DRAW
        "visitors_wins": 0,
        "ai_wins": 0,
        "draws": 0,
        "last_event": "Fresh board ready! Click any glowing cell (1-9) to challenge @Pranjal3125's AI.",
        "recent_players": [],
    }


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return default_state()


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def check_winner(board: list[str]) -> str | None:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if all(cell != "" for cell in board):
        return "DRAW"
    return None


def pick_ai_move(board: list[str]) -> int:
    empty = [i for i, v in enumerate(board) if v == ""]
    # 1. Win immediately if possible
    for i in empty:
        board[i] = "O"
        if check_winner(board) == "O":
            board[i] = ""
            return i
        board[i] = ""
    # 2. Block player's immediate win
    for i in empty:
        board[i] = "X"
        if check_winner(board) == "X":
            board[i] = ""
            return i
        board[i] = ""
    # 3. Take center most of the time, else strategic corner/random so visitors have a fighting chance!
    if 4 in empty and random.random() < 0.75:
        return 4
    corners = [i for i in (0, 2, 6, 8) if i in empty]
    if corners:
        return random.choice(corners)
    return random.choice(empty)


def apply_move(state: dict, cell_1based: int, player: str) -> str:
    if state["status"] != "ACTIVE":
        state["board"] = [""] * 9
        state["status"] = "ACTIVE"

    idx = cell_1based - 1
    if not (0 <= idx <= 8):
        return f"Invalid cell `{cell_1based}` — pick a cell from 1 to 9."
    if state["board"][idx] != "":
        return f"Cell `{cell_1based}` is already occupied! Pick an open cell."

    state["board"][idx] = "X"
    if player and player not in state["recent_players"]:
        state["recent_players"] = ([player] + state["recent_players"])[:5]

    res = check_winner(state["board"])
    if res == "X":
        state["status"] = "PLAYER_WIN"
        state["visitors_wins"] += 1
        state["last_event"] = f"🏆 @{player} defeated the Neon AI on cell #{cell_1based}! Click Reset to play again."
        return state["last_event"]
    if res == "DRAW":
        state["status"] = "DRAW"
        state["draws"] += 1
        state["last_event"] = f"🤝 Draw game finished by @{player}! Click Reset for a rematch."
        return state["last_event"]

    ai_idx = pick_ai_move(state["board"])
    state["board"][ai_idx] = "O"
    res = check_winner(state["board"])
    if res == "O":
        state["status"] = "AI_WIN"
        state["ai_wins"] += 1
        state["last_event"] = f"🤖 Neon AI countered on cell #{ai_idx + 1} and won against @{player}! Click Reset for revenge."
        return state["last_event"]
    if res == "DRAW":
        state["status"] = "DRAW"
        state["draws"] += 1
        state["last_event"] = f"🤝 Neon AI blocked on cell #{ai_idx + 1} — Draw! Click Reset for a rematch."
        return state["last_event"]

    state["last_event"] = f"⚡ @{player} played **X** on cell `#{cell_1based}` → AI countered **O** on `#{ai_idx + 1}`. Your move!"
    return state["last_event"]


def render_game_markdown(state: dict) -> str:
    board = state["board"]
    is_active = state["status"] == "ACTIVE"

    rows_html = []
    for r in range(3):
        cells = []
        for c in range(3):
            idx = r * 3 + c
            num = idx + 1
            val = board[idx]
            if val == "X":
                cells.append('<img src="./assets/tile-x.svg" width="64" alt="X" />')
            elif val == "O":
                cells.append('<img src="./assets/tile-o.svg" width="64" alt="O" />')
            else:
                if is_active:
                    url = (
                        f"https://github.com/{REPO}/issues/new"
                        f"?title=game%3Amove%3A{num}"
                        f"&body=Click+%22Submit+new+issue%22+to+drop+your+Cyan+X+on+cell+{num}!"
                    )
                    cells.append(f'<a href="{url}"><img src="./assets/tile-{num}.svg" width="64" alt="Play {num}" /></a>')
                else:
                    cells.append(f'<img src="./assets/tile-{num}.svg" width="64" alt="{num}" />')
        rows_html.append("  " + " &nbsp; ".join(cells) + " <br />")

    reset_url = (
        f"https://github.com/{REPO}/issues/new"
        "?title=game%3Areset&body=Click+%22Submit+new+issue%22+to+reset+the+Neon+Tic-Tac-Toe+board!"
    )
    players = ", ".join(f"[@{p}](https://github.com/{p})" for p in state["recent_players"]) or "_Be the first challenger!_"

    return "\n".join([
        "<!-- GAME:START -->",
        '<div align="center">',
        "",
        "<sub>Click any glowing cell (`1`–`9`) → submit the pre-filled issue → **Neon AI plays back automatically!**</sub>",
        "",
        "<br />",
        "",
        *rows_html,
        "",
        "<br />",
        "",
        f"> {state['last_event']}",
        "",
        f"![Visitors](https://img.shields.io/badge/Visitors%20(X)-{state['visitors_wins']}-00F0FF?style=flat-square&labelColor=090D18) "
        f"![Draws](https://img.shields.io/badge/Draws-{state['draws']}-A855F7?style=flat-square&labelColor=090D18) "
        f"![Neon AI](https://img.shields.io/badge/Neon%20AI%20(O)-{state['ai_wins']}-FF2E97?style=flat-square&labelColor=090D18) "
        f"[![Reset Board](https://img.shields.io/badge/↻%20Reset%20Board-Click%20Here-111827?style=flat-square&logo=github)]({reset_url})",
        "",
        f"<sub>Recent Challengers: {players}</sub>",
        "",
        "</div>",
        "<!-- GAME:END -->",
    ])


def update_readme(state: dict) -> None:
    if not README_FILE.exists():
        return
    txt = README_FILE.read_text(encoding="utf-8")
    block = render_game_markdown(state)
    new_txt, count = re.subn(r"<!-- GAME:START -->.*?<!-- GAME:END -->", block, txt, flags=re.DOTALL)
    if count > 0:
        README_FILE.write_text(new_txt, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--move", type=int, default=None)
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--init", action="store_true")
    parser.add_argument("--player", default="visitor")
    args = parser.parse_args()

    state = load_state()
    if args.init:
        state = default_state()
        save_state(state)
        update_readme(state)
        print("Initialized fresh Neon Tic-Tac-Toe state.")
        return

    if args.reset:
        state["board"] = [""] * 9
        state["status"] = "ACTIVE"
        state["last_event"] = f"🔄 Board reset by @{args.player}! Click any cell (1-9) to start a new match."
        msg = state["last_event"]
    elif args.move is not None:
        msg = apply_move(state, args.move, args.player)
    else:
        msg = "No action specified."

    save_state(state)
    update_readme(state)
    print(msg)


if __name__ == "__main__":
    main()
