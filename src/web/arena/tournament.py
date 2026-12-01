"""Two-phase Territory Arena tournament manager with Parallel & Sequential modes and gzip DB persistence."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import gzip
import itertools
import json
import os
import threading
import uuid
from typing import Any, Dict, List, Optional

from web.arena.badges import award_tournament_badges
from web.arena.engine import run_match_sandboxed
from web.models import ArenaTournament, ArenaTournamentMatch, db

REPEATS_PER_BATTLE = 3


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _arena_max_workers() -> int:
    is_prod = os.environ.get("RENDER") == "true" or (os.environ.get("APP_ENV") or "").lower() in ("production", "prod")
    default_w = 2 if is_prod else 4
    try:
        return max(1, min(6, int(os.environ.get("ARENA_MAX_WORKERS", str(default_w)))))
    except ValueError:
        return default_w

_SESSIONS_LOCK = threading.Lock()
_ACTIVE_SESSIONS: Dict[int, "TournamentSession"] = {}


def _rotated_lineup(base_lineup: List[Dict[str, Any]], iter_idx: int) -> List[Dict[str, Any]]:
    n = len(base_lineup)
    shift = iter_idx % n
    return base_lineup[shift:] + base_lineup[:shift]


def _summarize_iteration(match: Dict[str, Any], iter_num: int) -> Dict[str, Any]:
    return {
        "iter_num": iter_num,
        "match_id": match["match_id"],
        "title": match["title"],
        "rows": match["rows"],
        "cols": match["cols"],
        "grid_shape": match["grid_shape"],
        "max_turns": match["max_turns"],
        "players": match["players"],
        "standings": match["standings"],
    }


def _compute_averaged_standings(
    opponents_meta: List[Dict[str, Any]],
    iterations: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    if not iterations:
        return []
    by_key: Dict[str, Dict[str, Any]] = {}
    for op in opponents_meta:
        by_key[op["key"]] = {
            "key": op["key"],
            "name": op["name"],
            "kind": op.get("kind", "student"),
            "user_id": op.get("user_id"),
            "cells_sum": 0,
            "pct_sum": 0.0,
            "rank_sum": 0,
            "timeouts": 0,
            "invalid_moves": 0,
            "errors": 0,
            "count": 0,
            "color": None,
        }

    for it in iterations:
        for s in it["standings"]:
            acc = by_key.get(s["key"])
            if not acc:
                continue
            acc["cells_sum"] += s["cells"]
            acc["pct_sum"] += s["pct"]
            acc["rank_sum"] += s["rank"]
            acc["timeouts"] += s["timeouts"]
            acc["invalid_moves"] += s["invalid_moves"]
            acc["errors"] += s["errors"]
            acc["count"] += 1
            if acc["color"] is None:
                acc["color"] = s["color"]

    rows = []
    for acc in by_key.values():
        cnt = max(1, acc["count"])
        rows.append({
            "key": acc["key"],
            "name": acc["name"],
            "kind": acc["kind"],
            "user_id": acc["user_id"],
            "color": acc["color"] or "#64748b",
            "avg_cells": round(acc["cells_sum"] / cnt, 1),
            "avg_pct": round(acc["pct_sum"] / cnt, 1),
            "avg_rank": round(acc["rank_sum"] / cnt, 2),
            "timeouts": acc["timeouts"],
            "invalid_moves": acc["invalid_moves"],
            "errors": acc["errors"],
            "iterations_counted": acc["count"],
        })

    rows.sort(key=lambda r: (-r["avg_cells"], r["avg_rank"], r["timeouts"], r["name"]))
    for idx, row in enumerate(rows):
        if idx > 0 and row["avg_cells"] == rows[idx - 1]["avg_cells"]:
            row["battle_rank"] = rows[idx - 1]["battle_rank"]
        else:
            row["battle_rank"] = idx + 1
    return rows


def _persist_match(
    app,
    tournament_id: int,
    stage: str,
    battle_index: int,
    iter_num: int,
    match: Dict[str, Any],
) -> None:
    payload_bytes = json.dumps(match, ensure_ascii=False).encode("utf-8")
    compressed = gzip.compress(payload_bytes, compresslevel=6)
    with app.app_context():
        row = ArenaTournamentMatch(
            tournament_id=tournament_id,
            match_uid=match["match_id"],
            stage=stage,
            battle_index=battle_index,
            iter_num=iter_num,
            title=match["title"],
            players_json=json.dumps(match["players"], ensure_ascii=False),
            standings_json=json.dumps(match["standings"], ensure_ascii=False),
            replay_gzip=compressed,
        )
        db.session.add(row)
        db.session.commit()


class TournamentSession:
    """Interactive two-phase tournament supporting Parallel and Sequential classroom modes."""

    def __init__(
        self,
        app,
        tournament_id: int,
        student_specs: List[Dict[str, Any]],
        ai_specs: List[Dict[str, Any]],
        difficulty_tier: str,
        rows: int,
        cols: int,
        grid_shape: str,
        max_turns: int,
        wall_density: float,
        seed: int,
        mode: str = "parallel",
    ) -> None:
        self.app = app
        self.tournament_id = tournament_id
        self.student_specs = student_specs
        self.ai_specs = ai_specs[:3]
        self.difficulty_tier = difficulty_tier
        self.rows = rows
        self.cols = cols
        self.grid_shape = grid_shape
        self.max_turns = max_turns
        self.wall_density = wall_density
        self.seed = seed
        self.mode = mode if mode in ("parallel", "sequential") else "parallel"

        self._lock = threading.Lock()
        self._action_event = threading.Event()
        self._pending_action: Optional[str] = None
        self._cancelled = False

        self.status = "running"
        self.current_stage = "stage1"
        self.stage1_battles: List[Dict[str, Any]] = []
        self.stage2_battles: List[Dict[str, Any]] = []
        self.standings: List[Dict[str, Any]] = []
        self.current_replay: Optional[Dict[str, Any]] = None
        self.progress = {
            "completed_iterations": 0,
            "total_iterations": 0,
            "message": "Initialisation du tournoi...",
            "waiting_for_user": False,
        }
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run_worker, daemon=True)
        self._thread.start()

    def wait(self, timeout: Optional[float] = None) -> None:
        if self._thread is not None:
            self._thread.join(timeout=timeout)

    def send_action(self, action: str) -> None:
        with self._lock:
            if action == "cancel":
                self._cancelled = True
            self._pending_action = action
            self._action_event.set()

    def _consume_action(self) -> Optional[str]:
        with self._lock:
            act = self._pending_action
            self._pending_action = None
            self._action_event.clear()
            return act

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "tournament_id": self.tournament_id,
                "status": self.status,
                "mode": self.mode,
                "current_stage": self.current_stage,
                "difficulty_tier": self.difficulty_tier,
                "rows": self.rows,
                "cols": self.cols,
                "grid_shape": self.grid_shape,
                "max_turns": self.max_turns,
                "wall_density": self.wall_density,
                "progress": dict(self.progress),
                "stage1_battles": list(self.stage1_battles),
                "stage2_battles": list(self.stage2_battles),
                "standings": list(self.standings),
                "current_replay": self.current_replay,
            }

    def _build_stage1_plans(self) -> List[Dict[str, Any]]:
        plans = []
        if not self.ai_specs:
            return plans
        for idx, st in enumerate(self.student_specs):
            lineup = [st] + self.ai_specs
            plans.append({
                "stage": "stage1",
                "battle_index": idx,
                "title": f"Phase 1 · {st['name']} vs IA ({self.difficulty_tier})",
                "lineup": lineup,
                "seed_base": self.seed + idx * 101 + 13,
            })
        return plans

    def _build_stage2_plans(self) -> List[Dict[str, Any]]:
        plans = []
        n = len(self.student_specs)
        if n < 2:
            return plans
        if n <= 4:
            plans.append({
                "stage": "stage2",
                "battle_index": 0,
                "title": f"Phase 2 · Finale Étudiants ({n} bots)",
                "lineup": list(self.student_specs),
                "seed_base": self.seed + 5000,
            })
        else:
            # Group into 4-player pods or round-robin pairs if <= 6
            if n <= 6:
                for idx, pair in enumerate(itertools.combinations(self.student_specs, 2)):
                    plans.append({
                        "stage": "stage2",
                        "battle_index": idx,
                        "title": f"Phase 2 · {pair[0]['name']} vs {pair[1]['name']}",
                        "lineup": list(pair),
                        "seed_base": self.seed + 5000 + idx * 97,
                    })
            else:
                for idx in range(0, n, 4):
                    pod = self.student_specs[idx:idx + 4]
                    if len(pod) == 1 and plans:
                        plans[-1]["lineup"].append(pod[0])
                    elif len(pod) >= 2:
                        plans.append({
                            "stage": "stage2",
                            "battle_index": len(plans),
                            "title": f"Phase 2 · Poule {len(plans) + 1}",
                            "lineup": list(pod),
                            "seed_base": self.seed + 5000 + len(plans) * 97,
                        })
        return plans

    def _execute_iteration(self, plan: Dict[str, Any], iter_idx: int) -> Dict[str, Any]:
        rotated = _rotated_lineup(plan["lineup"], iter_idx)
        match = run_match_sandboxed(
            participants=rotated,
            rows=self.rows,
            cols=self.cols,
            grid_shape=self.grid_shape,
            max_turns=self.max_turns,
            wall_density=self.wall_density,
            seed=plan["seed_base"] + iter_idx * 37,
            stage=plan["stage"],
            title=f"{plan['title']} (Itér. {iter_idx + 1}/{REPEATS_PER_BATTLE})",
            is_admin=True,
        )
        _persist_match(
            self.app,
            self.tournament_id,
            plan["stage"],
            plan["battle_index"],
            iter_idx + 1,
            match,
        )
        return match

    def _run_phase_parallel(self, plans: List[Dict[str, Any]], target_bucket: List[Dict[str, Any]]) -> None:
        if not plans:
            return
        results_by_battle: Dict[int, List[Optional[Dict[str, Any]]]] = {
            p["battle_index"]: [None] * REPEATS_PER_BATTLE for p in plans
        }
        with ThreadPoolExecutor(max_workers=_arena_max_workers()) as pool:
            futures = {}
            for plan in plans:
                for iter_idx in range(REPEATS_PER_BATTLE):
                    fut = pool.submit(self._execute_iteration, plan, iter_idx)
                    futures[fut] = (plan, iter_idx)

            for fut in as_completed(futures):
                if self._cancelled:
                    break
                plan, iter_idx = futures[fut]
                match = fut.result()
                results_by_battle[plan["battle_index"]][iter_idx] = match
                with self._lock:
                    self.progress["completed_iterations"] += 1
                    self.progress["message"] = f"Terminé : {match['title']}"
                    self.current_replay = match

        for plan in plans:
            matches = [m for m in results_by_battle[plan["battle_index"]] if m is not None]
            if not matches:
                continue
            summaries = [_summarize_iteration(m, i + 1) for i, m in enumerate(matches)]
            avg = _compute_averaged_standings(plan["lineup"], summaries)
            battle_entry = {
                "battle_id": f"{plan['stage']}_b{plan['battle_index']}",
                "title": plan["title"],
                "stage": plan["stage"],
                "iterations": summaries,
                "averaged_standings": avg,
            }
            with self._lock:
                target_bucket.append(battle_entry)

    def _run_phase_sequential(self, plans: List[Dict[str, Any]], target_bucket: List[Dict[str, Any]]) -> None:
        for p_idx, plan in enumerate(plans):
            if self._cancelled:
                return
            completed_matches: List[Dict[str, Any]] = []
            for iter_idx in range(REPEATS_PER_BATTLE):
                if self._cancelled:
                    return
                match = self._execute_iteration(plan, iter_idx)
                completed_matches.append(match)
                with self._lock:
                    self.progress["completed_iterations"] += 1
                    self.current_replay = match
                    self.progress["waiting_for_user"] = True
                    self.progress["message"] = (
                        f"{plan['title']} — Itération {iter_idx + 1}/{REPEATS_PER_BATTLE} prête."
                    )

                self._action_event.wait()
                action = self._consume_action()
                with self._lock:
                    self.progress["waiting_for_user"] = False

                if action == "cancel" or self._cancelled:
                    return
                if action == "skip_battle":
                    # Finish remaining iterations of this battle immediately
                    for rem in range(iter_idx + 1, REPEATS_PER_BATTLE):
                        rem_match = self._execute_iteration(plan, rem)
                        completed_matches.append(rem_match)
                        with self._lock:
                            self.progress["completed_iterations"] += 1
                            self.current_replay = rem_match
                    break
                if action == "finish_phase_parallel":
                    # Finish rest of this battle + remaining battles in parallel
                    for rem in range(iter_idx + 1, REPEATS_PER_BATTLE):
                        rem_match = self._execute_iteration(plan, rem)
                        completed_matches.append(rem_match)
                        with self._lock:
                            self.progress["completed_iterations"] += 1
                            self.current_replay = rem_match
                    summaries = [_summarize_iteration(m, i + 1) for i, m in enumerate(completed_matches)]
                    avg = _compute_averaged_standings(plan["lineup"], summaries)
                    with self._lock:
                        target_bucket.append({
                            "battle_id": f"{plan['stage']}_b{plan['battle_index']}",
                            "title": plan["title"],
                            "stage": plan["stage"],
                            "iterations": summaries,
                            "averaged_standings": avg,
                        })
                    self._run_phase_parallel(plans[p_idx + 1:], target_bucket)
                    return

            summaries = [_summarize_iteration(m, i + 1) for i, m in enumerate(completed_matches)]
            avg = _compute_averaged_standings(plan["lineup"], summaries)
            with self._lock:
                target_bucket.append({
                    "battle_id": f"{plan['stage']}_b{plan['battle_index']}",
                    "title": plan["title"],
                    "stage": plan["stage"],
                    "iterations": summaries,
                    "averaged_standings": avg,
                })

    def _compute_overall_standings(self) -> List[Dict[str, Any]]:
        by_key: Dict[str, Dict[str, Any]] = {}
        for st in self.student_specs:
            by_key[st["key"]] = {
                "key": st["key"],
                "bot_id": st.get("bot_id"),
                "user_id": st.get("user_id"),
                "name": st["name"],
                "stage1_pct": 0.0,
                "stage1_cells": 0.0,
                "stage1_rank": 0.0,
                "stage2_pct": 0.0,
                "stage2_cells": 0.0,
                "stage2_count": 0,
                "wins": 0,
                "points": 0.0,
            }

        for b in self.stage1_battles:
            for r in b["averaged_standings"]:
                acc = by_key.get(r["key"])
                if not acc:
                    continue
                acc["stage1_pct"] = r["avg_pct"]
                acc["stage1_cells"] = r["avg_cells"]
                acc["stage1_rank"] = r["battle_rank"]
                if r["battle_rank"] == 1:
                    acc["wins"] += 1
                    acc["points"] += 3.0
                elif r["battle_rank"] == 2:
                    acc["points"] += 1.5
                acc["points"] += r["avg_pct"] / 25.0

        for b in self.stage2_battles:
            for r in b["averaged_standings"]:
                acc = by_key.get(r["key"])
                if not acc:
                    continue
                acc["stage2_pct"] += r["avg_pct"]
                acc["stage2_cells"] += r["avg_cells"]
                acc["stage2_count"] += 1
                if r["battle_rank"] == 1:
                    acc["wins"] += 1
                    acc["points"] += 4.0
                elif r["battle_rank"] == 2:
                    acc["points"] += 2.0
                elif r["battle_rank"] == 3:
                    acc["points"] += 1.0
                acc["points"] += r["avg_pct"] / 20.0

        rows = []
        for acc in by_key.values():
            s2_cnt = max(1, acc["stage2_count"])
            avg_s2_pct = round(acc["stage2_pct"] / s2_cnt, 1) if acc["stage2_count"] else 0.0
            avg_s2_cells = round(acc["stage2_cells"] / s2_cnt, 1) if acc["stage2_count"] else 0.0
            overall_pct = round(
                (acc["stage1_pct"] + avg_s2_pct) / (2.0 if acc["stage2_count"] else 1.0), 1
            )
            rows.append({
                "key": acc["key"],
                "bot_id": acc["bot_id"],
                "user_id": acc["user_id"],
                "name": acc["name"],
                "stage1_pct": acc["stage1_pct"],
                "stage1_cells": acc["stage1_cells"],
                "stage2_pct": avg_s2_pct,
                "stage2_cells": avg_s2_cells,
                "overall_pct": overall_pct,
                "wins": acc["wins"],
                "points": round(acc["points"], 2),
            })

        rows.sort(key=lambda r: (-r["points"], -r["overall_pct"], -r["wins"], r["name"]))
        for idx, row in enumerate(rows):
            row["final_rank"] = idx + 1
        return rows

    def _run_worker(self) -> None:
        try:
            stage1_plans = self._build_stage1_plans()
            stage2_plans = self._build_stage2_plans()
            total_iters = (len(stage1_plans) + len(stage2_plans)) * REPEATS_PER_BATTLE
            with self._lock:
                self.progress["total_iterations"] = total_iters

            with self._lock:
                self.current_stage = "stage1"
                self.progress["message"] = "Phase 1 : Étudiants contre les IA de référence..."
            if self.mode == "sequential":
                self._run_phase_sequential(stage1_plans, self.stage1_battles)
            else:
                self._run_phase_parallel(stage1_plans, self.stage1_battles)

            if not self._cancelled:
                with self._lock:
                    self.current_stage = "stage2"
                    self.progress["message"] = "Phase 2 : Confrontation entre étudiants..."
                if self.mode == "sequential":
                    self._run_phase_sequential(stage2_plans, self.stage2_battles)
                else:
                    self._run_phase_parallel(stage2_plans, self.stage2_battles)

            final_standings = self._compute_overall_standings()
            final_status = "cancelled" if self._cancelled else "completed"
            with self._lock:
                self.standings = final_standings
                self.status = final_status
                self.progress["waiting_for_user"] = False
                self.progress["message"] = "Tournoi terminé !" if final_status == "completed" else "Tournoi annulé."

            with self.app.app_context():
                t = db.session.get(ArenaTournament, self.tournament_id)
                if t is not None:
                    t.status = "completed" if final_status == "completed" else "draft"
                    t.completed_at = _utcnow_naive()
                    t.standings_json = json.dumps(final_standings, ensure_ascii=False)
                    t.summary_json = json.dumps({
                        "stage1_battles": self.stage1_battles,
                        "stage2_battles": self.stage2_battles,
                    }, ensure_ascii=False)
                    db.session.commit()
                if final_status == "completed":
                    award_tournament_badges(final_standings, self.difficulty_tier)
        except Exception as exc:
            with self._lock:
                self.status = "error"
                self.progress["message"] = f"Erreur tournoi: {exc}"
            with self.app.app_context():
                t = db.session.get(ArenaTournament, self.tournament_id)
                if t is not None:
                    t.status = "draft"
                    db.session.commit()


def register_active_session(tournament_id: int, session_obj: TournamentSession) -> None:
    with _SESSIONS_LOCK:
        _ACTIVE_SESSIONS[tournament_id] = session_obj


def get_active_session(tournament_id: int) -> Optional[TournamentSession]:
    with _SESSIONS_LOCK:
        return _ACTIVE_SESSIONS.get(tournament_id)
