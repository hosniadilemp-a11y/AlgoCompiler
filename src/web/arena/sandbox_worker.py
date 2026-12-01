"""Isolated child-process worker for safe AlgoCompiler compilation and match execution.

Invoked via:
    python sandbox_worker.py --mode compile
    python sandbox_worker.py --mode match

Reads a single JSON payload from stdin and writes a single JSON response to stdout.
Never inherits application secrets (launched with minimal allowlisted env).
"""

import ast
import builtins
import json
import os
import re
import sys
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

# Ensure AlgoCompiler/src is importable
_THIS_DIR = os.path.abspath(os.path.dirname(__file__))
_SRC_DIR = os.path.abspath(os.path.join(_THIS_DIR, "..", ".."))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from web.arena.config import (
    MAX_LOOP_STEPS_PER_TURN,
    NO_CAPTURE_STOP_TURNS,
    TURN_TIMEOUT_SECONDS,
)
from web.arena.shapes import build_shaped_grid
from web.arena.standard_bots import STANDARD_BOTS_BY_ID

PLAYER_COLORS = [
    "#38bdf8",  # Sky blue (P1)
    "#f97316",  # Orange (P2)
    "#a855f7",  # Purple (P3)
    "#22c55e",  # Emerald (P4)
]

DIR_DELTAS = {
    1: (-1, 0),  # Haut
    2: (1, 0),   # Bas
    3: (0, -1),  # Gauche
    4: (0, 1),   # Droite
}

FORBIDDEN_IMPORTS = frozenset({
    "os", "sys", "subprocess", "socket", "shutil", "pathlib", "ctypes",
    "importlib", "builtins", "urllib", "http", "requests", "pickle", "marshal",
})

FORBIDDEN_ATTRS = frozenset({
    "__class__", "__bases__", "__subclasses__", "__mro__", "__globals__",
    "__builtins__", "__import__", "__code__", "__closure__", "__loader__",
    "__spec__", "__dict__",
})

FORBIDDEN_CALLS = frozenset({
    "open", "eval", "exec", "compile", "__import__", "breakpoint",
})


class BotTurnTimeoutError(TimeoutError):
    """Raised when a bot exceeds its per-turn loop or time budget."""


class _LoopGuardInjector(ast.NodeTransformer):
    """Injects a lightweight step/timeout check at the top of every loop body."""

    def _guard_stmt(self) -> ast.Expr:
        return ast.Expr(value=ast.Call(func=ast.Name(id="_arena_tick", ctx=ast.Load()), args=[], keywords=[]))

    def visit_While(self, node: ast.While) -> ast.AST:
        self.generic_visit(node)
        node.body.insert(0, self._guard_stmt())
        return node

    def visit_For(self, node: ast.For) -> ast.AST:
        self.generic_visit(node)
        node.body.insert(0, self._guard_stmt())
        return node


class _SecurityASTValidator(ast.NodeVisitor):
    """Rejects unsafe imports, dunder attribute access, and dangerous calls in compiled Python."""

    def __init__(self) -> None:
        self.violations: List[str] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            root = alias.name.split(".")[0]
            if root not in ("math", "random"):
                self.violations.append(f"Import interdit dans le sandbox: '{alias.name}'")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        root = (node.module or "").split(".")[0]
        if root not in ("math", "random"):
            self.violations.append(f"Import interdit dans le sandbox: '{node.module}'")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr in FORBIDDEN_ATTRS:
            self.violations.append(f"Attribut interdit dans le sandbox: '{node.attr}'")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
            self.violations.append(f"Appel interdit dans le sandbox: '{node.func.id}'")
        self.generic_visit(node)


def _wrap_if_needed(source_code: str) -> tuple:
    has_algo = bool(re.search(r"^\s*algorithme\b", source_code, flags=re.IGNORECASE | re.MULTILINE))
    if has_algo:
        return source_code, 0
    wrapped = (
        "Algorithme ArenaBot;\n"
        f"{source_code.rstrip()}\n"
        "Debut\n"
        "    Ecrire(\"\");\n"
        "Fin.\n"
    )
    return wrapped, 1


def _handle_compile(payload: Dict[str, Any]) -> Dict[str, Any]:
    from compiler.parser import compile_algo

    source_code = str(payload.get("source_code") or "")
    if not source_code.strip():
        return {
            "success": False,
            "python_code": "",
            "errors": [{"line": 1, "column": 0, "type": "Arena Error", "message": "Le code source est vide."}],
        }

    # Pre-check raw source for obvious Python injection attempts in comments/strings isn't needed
    # because compile_algo parses the Algo grammar; we validate the resulting Python AST strictly.
    wrapped_source, line_offset = _wrap_if_needed(source_code)
    py_code, raw_errors = compile_algo(wrapped_source)

    errors: List[Dict[str, Any]] = []
    for err in raw_errors or []:
        adjusted = dict(err)
        if line_offset and isinstance(adjusted.get("line"), int) and adjusted["line"] > line_offset:
            adjusted["line"] -= line_offset
        errors.append(adjusted)

    if errors or not py_code:
        return {"success": False, "python_code": "", "errors": errors}

    try:
        tree = ast.parse(py_code)
    except SyntaxError as exc:
        return {
            "success": False,
            "python_code": "",
            "errors": [{"line": exc.lineno or 0, "column": 0, "type": "Python Syntax Error", "message": str(exc)}],
        }

    validator = _SecurityASTValidator()
    validator.visit(tree)
    if validator.violations:
        return {
            "success": False,
            "python_code": "",
            "errors": [
                {"line": 1, "column": 0, "type": "Security Sandbox Error", "message": msg}
                for msg in validator.violations
            ],
        }

    # Verify ChoisirDirection function exists in AST
    has_entry = any(
        isinstance(n, ast.FunctionDef) and n.name.lower() == "choisirdirection"
        for n in ast.walk(tree)
    )
    if not has_entry:
        return {
            "success": False,
            "python_code": "",
            "errors": [{
                "line": 1,
                "column": 0,
                "type": "Arena Error",
                "message": "Fonction 'ChoisirDirection' introuvable.",
            }],
        }

    tree = _LoopGuardInjector().visit(tree)
    ast.fix_missing_locations(tree)
    guarded_code = ast.unparse(tree)
    return {"success": True, "python_code": guarded_code, "errors": []}


def _silent_noop(*_args: Any, **_kwargs: Any) -> None:
    return None


def _safe_input(*_args: Any, **_kwargs: Any) -> str:
    return ""


def _make_safe_builtins() -> Dict[str, Any]:
    orig_import = builtins.__import__

    def _secure_import(name, globals=None, locals=None, fromlist=(), level=0):
        root = str(name).split(".")[0]
        if root not in ("math", "random"):
            raise ImportError(f"Security Sandbox: Import of module '{name}' is strictly prohibited.")
        return orig_import(name, globals, locals, fromlist, level)

    allowed = {
        "abs": builtins.abs,
        "all": builtins.all,
        "any": builtins.any,
        "bool": builtins.bool,
        "chr": builtins.chr,
        "dict": builtins.dict,
        "divmod": builtins.divmod,
        "enumerate": builtins.enumerate,
        "float": builtins.float,
        "getattr": builtins.getattr,
        "globals": builtins.globals,
        "hasattr": builtins.hasattr,
        "id": builtins.id,
        "int": builtins.int,
        "isinstance": builtins.isinstance,
        "len": builtins.len,
        "list": builtins.list,
        "max": builtins.max,
        "min": builtins.min,
        "object": builtins.object,
        "ord": builtins.ord,
        "pow": builtins.pow,
        "range": builtins.range,
        "round": builtins.round,
        "set": builtins.set,
        "sorted": builtins.sorted,
        "str": builtins.str,
        "sum": builtins.sum,
        "super": builtins.super,
        "tuple": builtins.tuple,
        "type": builtins.type,
        "zip": builtins.zip,
        "print": _silent_noop,
        "input": _safe_input,
        "__import__": _secure_import,
        "__build_class__": builtins.__build_class__,
        "Exception": builtins.Exception,
        "EOFError": builtins.EOFError,
        "IndexError": builtins.IndexError,
        "KeyError": builtins.KeyError,
        "NameError": builtins.NameError,
        "RuntimeError": builtins.RuntimeError,
        "StopIteration": builtins.StopIteration,
        "TypeError": builtins.TypeError,
        "ValueError": builtins.ValueError,
        "ZeroDivisionError": builtins.ZeroDivisionError,
        "True": True,
        "False": False,
        "None": None,
    }
    return allowed


def _build_sandboxed_bot_fn(guarded_code: str, max_steps: int, turn_timeout: float) -> Callable:
    safe_builtins = _make_safe_builtins()
    namespace: Dict[str, Any] = {"__builtins__": safe_builtins, "__name__": "__arena_bot__"}
    budget = {"steps": 0, "deadline": 0.0}

    def _arena_tick() -> None:
        budget["steps"] += 1
        if budget["steps"] > max_steps:
            raise BotTurnTimeoutError("Limite d'iterations par tour depassee (boucle infinie ?)")
        if (budget["steps"] & 1023) == 0 and time.perf_counter() > budget["deadline"]:
            raise BotTurnTimeoutError("Temps maximal par tour depasse")

    namespace["_arena_tick"] = _arena_tick
    # Allow module-level top code to execute within a generous startup budget
    budget["steps"] = 0
    budget["deadline"] = time.perf_counter() + 1.0
    exec(compile(guarded_code, "<algo_bot>", "exec"), namespace)
    namespace["_b_print"] = _silent_noop
    if "_algo_ecrire" in namespace:
        namespace["_algo_ecrire"] = _silent_noop

    fn = namespace.get("ChoisirDirection")
    if not callable(fn):
        for k, v in namespace.items():
            if k.lower() == "choisirdirection" and callable(v):
                fn = v
                break
    if not callable(fn):
        raise ValueError("Fonction 'ChoisirDirection' introuvable.")

    def _safe_entry(grid, n, m, x, y, mon_id, tour):
        budget["steps"] = 0
        budget["deadline"] = time.perf_counter() + turn_timeout
        return int(fn(grid, n, m, x, y, mon_id, tour))

    return _safe_entry


def _handle_match(payload: Dict[str, Any]) -> Dict[str, Any]:
    rows = int(payload["rows"])
    cols = int(payload["cols"])
    grid_shape = str(payload.get("grid_shape") or "square")
    max_turns = int(payload["max_turns"])
    wall_density = float(payload["wall_density"])
    seed = int(payload["seed"])
    stage = str(payload.get("stage") or "practice")
    title = str(payload.get("title") or "Match d'Arène")
    participants_spec = payload["participants"]

    if not (2 <= len(participants_spec) <= 4):
        raise ValueError("Une partie nécessite entre 2 et 4 participants.")

    grid, shape_mask, starts = build_shaped_grid(
        rows=rows,
        cols=cols,
        shape=grid_shape,
        wall_density=wall_density,
        seed=seed,
        player_count=len(participants_spec),
    )
    initial_grid = [row[:] for row in grid]

    # Build callables for each participant
    bot_fns: List[Optional[Callable]] = []
    init_errors: List[Optional[str]] = []
    for idx, spec in enumerate(participants_spec):
        engine_kind = spec.get("engine_kind", "algo")
        if engine_kind == "python_builtin":
            bkey = spec.get("builtin_key")
            std = STANDARD_BOTS_BY_ID.get(bkey)
            if std is None:
                bot_fns.append(None)
                init_errors.append(f"Bot standard inconnu: {bkey}")
            else:
                bot_fns.append(std.factory(seed + idx * 17))
                init_errors.append(None)
        else:
            py_code = spec.get("python_code") or ""
            try:
                fn = _build_sandboxed_bot_fn(py_code, MAX_LOOP_STEPS_PER_TURN, TURN_TIMEOUT_SECONDS)
                bot_fns.append(fn)
                init_errors.append(None)
            except Exception as exc:
                bot_fns.append(None)
                init_errors.append(f"InitError: {exc}")

    positions: Dict[int, List[int]] = {}
    stats: Dict[int, Dict[str, Any]] = {}
    players_meta = []

    for idx, spec in enumerate(participants_spec):
        pid = idx + 1
        sx, sy = starts[idx]
        grid[sx][sy] = pid
        positions[pid] = [sx, sy]
        stats[pid] = {
            "timeouts": 0,
            "invalid_moves": 0,
            "errors": 1 if init_errors[idx] else 0,
            "last_error": init_errors[idx],
        }
        players_meta.append({
            "id": pid,
            "key": spec["key"],
            "name": spec["name"],
            "kind": spec.get("kind", "student"),
            "subtitle": spec.get("subtitle", ""),
            "color": PLAYER_COLORS[idx],
            "start": [sx, sy],
        })

    wall_count = sum(1 for r in range(rows) for c in range(cols) if grid[r][c] == -1)
    paintable_cells = max(1, rows * cols - wall_count)

    def _compute_scores() -> Dict[str, int]:
        counts = {str(i + 1): 0 for i in range(len(participants_spec))}
        for r in range(rows):
            for c in range(cols):
                v = grid[r][c]
                if v > 0:
                    counts[str(v)] += 1
        return counts

    frames = [{
        "turn": 0,
        "positions": {str(pid): list(pos) for pid, pos in positions.items()},
        "scores": _compute_scores(),
        "changes": [[starts[i][0], starts[i][1], i + 1] for i in range(len(participants_spec))],
        "actions": {},
        "timeouts": [],
    }]

    stagnant_turns = 0
    stop_reason = "max_turns"
    pids = [i + 1 for i in range(len(participants_spec))]

    for turn in range(1, max_turns + 1):
        intended: Dict[int, Optional[tuple]] = {}
        actions: Dict[str, int] = {}
        turn_timeouts: List[int] = []

        for idx in range(len(participants_spec)):
            pid = idx + 1
            fn = bot_fns[idx]
            if fn is None:
                intended[pid] = None
                actions[str(pid)] = 0
                continue

            px, py = positions[pid]
            grid_copy = [row[:] for row in grid]
            try:
                raw_dir = fn(grid_copy, rows, cols, px, py, pid, turn)
                direction = int(raw_dir)
                if direction not in (1, 2, 3, 4):
                    stats[pid]["errors"] += 1
                    stats[pid]["last_error"] = f"Direction invalide: {raw_dir}"
                    intended[pid] = None
                    actions[str(pid)] = 0
                    continue
            except BotTurnTimeoutError as exc:
                stats[pid]["timeouts"] += 1
                stats[pid]["last_error"] = str(exc)
                turn_timeouts.append(pid)
                intended[pid] = None
                actions[str(pid)] = 0
                continue
            except Exception as exc:
                stats[pid]["errors"] += 1
                stats[pid]["last_error"] = f"{type(exc).__name__}: {exc}"
                intended[pid] = None
                actions[str(pid)] = 0
                continue

            dx, dy = DIR_DELTAS[direction]
            nx, ny = px + dx, py + dy
            actions[str(pid)] = direction
            if 0 <= nx < rows and 0 <= ny < cols and grid[nx][ny] in (0, pid):
                intended[pid] = (nx, ny)
            else:
                stats[pid]["invalid_moves"] += 1
                intended[pid] = None

        # Strict collision resolution
        target_counts: Dict[tuple, int] = {}
        for pos in intended.values():
            if pos is not None:
                target_counts[pos] = target_counts.get(pos, 0) + 1

        allowed: Dict[int, bool] = {
            pid: (intended[pid] is not None and target_counts[intended[pid]] == 1)
            for pid in pids
        }

        current_pos = {pid: tuple(positions[pid]) for pid in pids}
        for i, p1 in enumerate(pids):
            if not allowed[p1]:
                continue
            for p2 in pids[i + 1:]:
                if not allowed[p2]:
                    continue
                if intended[p1] == current_pos[p2] and intended[p2] == current_pos[p1]:
                    allowed[p1] = False
                    allowed[p2] = False

        changed = True
        while changed:
            changed = False
            occupied_stationary = {current_pos[pid] for pid in pids if not allowed[pid]}
            for pid in pids:
                if allowed[pid] and intended[pid] in occupied_stationary:
                    allowed[pid] = False
                    changed = True

        changes: List[List[int]] = []
        for pid in pids:
            if allowed[pid]:
                tx, ty = intended[pid]
                positions[pid] = [tx, ty]
                if grid[tx][ty] != pid:
                    grid[tx][ty] = pid
                    changes.append([tx, ty, pid])

        frames.append({
            "turn": turn,
            "positions": {str(pid): list(pos) for pid, pos in positions.items()},
            "scores": _compute_scores(),
            "changes": changes,
            "actions": actions,
            "timeouts": turn_timeouts,
        })

        if changes:
            stagnant_turns = 0
        else:
            stagnant_turns += 1
            if stagnant_turns >= NO_CAPTURE_STOP_TURNS:
                stop_reason = "no_capture_limit"
                break

    final_scores = _compute_scores()
    standings = []
    for idx, meta in enumerate(players_meta):
        pid = idx + 1
        cells = final_scores[str(pid)]
        pct = round((cells / paintable_cells) * 100.0, 1)
        standings.append({
            "id": pid,
            "key": meta["key"],
            "name": meta["name"],
            "kind": meta["kind"],
            "color": meta["color"],
            "cells": cells,
            "pct": pct,
            "timeouts": stats[pid]["timeouts"],
            "invalid_moves": stats[pid]["invalid_moves"],
            "errors": stats[pid]["errors"],
            "last_error": stats[pid]["last_error"],
        })

    standings.sort(key=lambda s: (-s["cells"], s["timeouts"], s["errors"], s["name"]))
    for rank_idx, row in enumerate(standings):
        if rank_idx > 0 and row["cells"] == standings[rank_idx - 1]["cells"]:
            row["rank"] = standings[rank_idx - 1]["rank"]
        else:
            row["rank"] = rank_idx + 1

    match_id = f"{stage}_{uuid.uuid4().hex[:10]}"
    return {
        "match_id": match_id,
        "stage": stage,
        "title": title,
        "rows": rows,
        "cols": cols,
        "grid_shape": grid_shape,
        "shape_mask": shape_mask,
        "max_turns": max_turns,
        "turns_played": len(frames) - 1,
        "stop_reason": stop_reason,
        "wall_density": wall_density,
        "paintable_cells": paintable_cells,
        "seed": seed,
        "initial_grid": initial_grid,
        "players": players_meta,
        "frames": frames,
        "standings": standings,
    }


def main() -> None:
    mode = "compile"
    if len(sys.argv) >= 3 and sys.argv[1] == "--mode":
        mode = sys.argv[2]

    raw = sys.stdin.read()
    payload = json.loads(raw) if raw.strip() else {}

    if mode == "compile":
        result = _handle_compile(payload)
    elif mode == "match":
        result = _handle_match(payload)
    else:
        result = {"success": False, "error": f"Unknown mode: {mode}"}

    sys.stdout.write(json.dumps(result, ensure_ascii=False))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
