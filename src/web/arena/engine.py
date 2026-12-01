"""Sandboxed match execution and 5-game random qualification gate."""

import json
import os
import random
import subprocess
import sys
from typing import Any, Dict, List, Optional

from web.arena.compiler_bridge import compile_bot_safe, minimal_subprocess_env
from web.arena.config import (
    MATCH_SUBPROCESS_TIMEOUT_SECONDS,
    QUALIFICATION_COLS,
    QUALIFICATION_MATCHES,
    QUALIFICATION_MAX_TURNS,
    QUALIFICATION_ROWS,
    QUALIFICATION_SHAPE,
    QUALIFICATION_WALL_DENSITY,
)
from web.arena.shapes import normalize_grid_config
from web.arena.standard_bots import STANDARD_BOTS

_WORKER_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "sandbox_worker.py"))


def build_participant_spec_from_model(bot) -> Dict[str, Any]:
    """Convert an ArenaBot DB model into a serializable participant spec for sandbox_worker."""
    if bot.engine_kind == "python_builtin":
        return {
            "key": f"bot_{bot.id}",
            "bot_id": bot.id,
            "user_id": bot.user_id,
            "name": bot.name,
            "kind": "benchmark",
            "subtitle": f"IA · {bot.difficulty_tier or 'basic'}",
            "engine_kind": "python_builtin",
            "builtin_key": bot.builtin_key,
        }

    compiled = compile_bot_safe(bot.source_code or "", name=bot.name)
    if not compiled.success:
        raise ValueError(f"Le bot '{bot.name}' contient des erreurs de compilation.")

    return {
        "key": f"bot_{bot.id}",
        "bot_id": bot.id,
        "user_id": bot.user_id,
        "name": bot.name,
        "kind": "benchmark" if bot.is_benchmark else "student",
        "subtitle": f"IA · {bot.difficulty_tier}" if bot.is_benchmark else "Bot Étudiant (.algo)",
        "engine_kind": "algo",
        "python_code": compiled.python_code,
    }


def run_match_sandboxed(
    participants: List[Dict[str, Any]],
    rows: int = 20,
    cols: int = 20,
    grid_shape: str = "square",
    max_turns: int = 120,
    wall_density: float = 0.06,
    seed: int = 42,
    stage: str = "practice",
    title: str = "Match d'Arène",
    is_admin: bool = False,
) -> Dict[str, Any]:
    """Run a full Territory Arena match inside an isolated child subprocess."""
    norm_shape, norm_rows, norm_cols, norm_turns, norm_walls = normalize_grid_config(
        shape=grid_shape,
        rows=rows,
        cols=cols,
        max_turns=max_turns,
        wall_density=wall_density,
        is_admin=is_admin,
    )

    payload = {
        "rows": norm_rows,
        "cols": norm_cols,
        "grid_shape": norm_shape,
        "max_turns": norm_turns,
        "wall_density": norm_walls,
        "seed": int(seed),
        "stage": stage,
        "title": title,
        "participants": participants,
    }

    proc = subprocess.run(
        [sys.executable, _WORKER_PATH, "--mode", "match"],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=MATCH_SUBPROCESS_TIMEOUT_SECONDS,
        env=minimal_subprocess_env(),
    )

    stdout = (proc.stdout or "").strip()
    if proc.returncode != 0 or not stdout:
        err = (proc.stderr or "").strip() or f"Match worker failed (code {proc.returncode})"
        raise RuntimeError(f"Erreur d'exécution du match: {err[:400]}")

    return json.loads(stdout)


def run_qualification_for_bot(
    student_spec: Dict[str, Any],
    seed_base: Optional[int] = None,
) -> Dict[str, Any]:
    """Run 5 matches against 3 randomly selected Basic heuristic bots per match.

    Pass criterion: Average 1st place across the 5 matches (highest average cells
    among the 4 slots across the 5 games) AND zero runtime errors.
    """
    base = int(seed_base) if seed_base is not None else random.randint(1000, 999999)
    rng = random.Random(base)

    matches: List[Dict[str, Any]] = []
    student_key = student_spec["key"]

    student_cells_total = 0
    student_pct_total = 0.0
    student_rank_total = 0
    student_wins = 0
    student_errors = 0
    student_timeouts = 0

    opp_slot_cells = [0, 0, 0]
    match_summaries = []

    for idx in range(QUALIFICATION_MATCHES):
        chosen_basics = rng.sample(STANDARD_BOTS, 3)
        opp_specs = [
            {
                "key": f"qual_opp_{slot}_{b.bot_id}",
                "name": b.name,
                "kind": "benchmark",
                "subtitle": b.label,
                "engine_kind": "python_builtin",
                "builtin_key": b.bot_id,
            }
            for slot, b in enumerate(chosen_basics)
        ]

        # Rotate starting corner for positional fairness
        base_lineup = [student_spec] + opp_specs
        shift = idx % len(base_lineup)
        lineup = base_lineup[shift:] + base_lineup[:shift]

        match = run_match_sandboxed(
            participants=lineup,
            rows=QUALIFICATION_ROWS,
            cols=QUALIFICATION_COLS,
            grid_shape=QUALIFICATION_SHAPE,
            max_turns=QUALIFICATION_MAX_TURNS,
            wall_density=QUALIFICATION_WALL_DENSITY,
            seed=base + idx * 97 + 11,
            stage="qualification",
            title=f"Qualification {idx + 1}/{QUALIFICATION_MATCHES} · {student_spec['name']}",
            is_admin=False,
        )
        matches.append(match)

        st_row = next(s for s in match["standings"] if s["key"] == student_key)
        student_cells_total += st_row["cells"]
        student_pct_total += st_row["pct"]
        student_rank_total += st_row["rank"]
        student_errors += st_row["errors"]
        student_timeouts += st_row["timeouts"]
        if st_row["rank"] == 1:
            student_wins += 1

        opp_rows = [s for s in match["standings"] if s["key"] != student_key]
        opp_rows_sorted = sorted(opp_rows, key=lambda r: -r["cells"])
        for slot in range(min(3, len(opp_rows_sorted))):
            opp_slot_cells[slot] += opp_rows_sorted[slot]["cells"]

        match_summaries.append({
            "match_num": idx + 1,
            "match_id": match["match_id"],
            "opponents": [b.name for b in chosen_basics],
            "student_rank": st_row["rank"],
            "student_cells": st_row["cells"],
            "student_pct": st_row["pct"],
            "best_opp_cells": opp_rows_sorted[0]["cells"] if opp_rows_sorted else 0,
            "errors": st_row["errors"],
            "timeouts": st_row["timeouts"],
        })

    student_avg_cells = round(student_cells_total / QUALIFICATION_MATCHES, 1)
    student_avg_pct = round(student_pct_total / QUALIFICATION_MATCHES, 1)
    student_avg_rank = round(student_rank_total / QUALIFICATION_MATCHES, 2)
    best_opp_avg_cells = round(max(opp_slot_cells) / QUALIFICATION_MATCHES, 1)

    passed = bool(student_avg_cells > best_opp_avg_cells and student_errors == 0)

    return {
        "passed": passed,
        "student_avg_cells": student_avg_cells,
        "student_avg_pct": student_avg_pct,
        "student_avg_rank": student_avg_rank,
        "best_opponent_avg_cells": best_opp_avg_cells,
        "wins": student_wins,
        "total_matches": QUALIFICATION_MATCHES,
        "total_errors": student_errors,
        "total_timeouts": student_timeouts,
        "summaries": match_summaries,
        "matches": matches,
    }
