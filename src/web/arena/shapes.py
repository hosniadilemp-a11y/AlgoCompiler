"""Grid shape masks, symmetric spawn placement, and connected interior walls."""

from collections import deque
import math
import random
from typing import List, Set, Tuple

from web.arena.config import (
    ADMIN_MAX_GRID_SIZE,
    ADMIN_MAX_TURNS,
    MAX_WALL_DENSITY,
    MIN_GRID_SIZE,
    MIN_TURNS,
    STUDENT_MAX_GRID_SIZE,
    STUDENT_MAX_TURNS,
    VALID_SHAPES,
)


def normalize_grid_config(
    shape: str,
    rows: int,
    cols: int,
    max_turns: int,
    wall_density: float,
    is_admin: bool = False,
) -> Tuple[str, int, int, int, float]:
    max_grid = ADMIN_MAX_GRID_SIZE if is_admin else STUDENT_MAX_GRID_SIZE
    max_t = ADMIN_MAX_TURNS if is_admin else STUDENT_MAX_TURNS

    norm_shape = str(shape or "square").strip().lower()
    if norm_shape not in VALID_SHAPES:
        norm_shape = "square"

    r = max(MIN_GRID_SIZE, min(max_grid, int(rows)))
    c = max(MIN_GRID_SIZE, min(max_grid, int(cols)))
    if norm_shape == "square":
        c = r

    t = max(MIN_TURNS, min(max_t, int(max_turns)))
    w = max(0.0, min(MAX_WALL_DENSITY, float(wall_density)))
    return norm_shape, r, c, t, w


def _build_shape_mask(rows: int, cols: int, shape: str) -> List[List[int]]:
    if shape in ("square", "rectangle"):
        return [[1 for _ in range(cols)] for _ in range(rows)]

    mask = [[0 for _ in range(cols)] for _ in range(rows)]
    if shape == "circle":
        cr = (rows - 1) / 2.0
        cc = (cols - 1) / 2.0
        rx = max(1.0, (rows - 1) / 2.0)
        ry = max(1.0, (cols - 1) / 2.0)
        for r in range(rows):
            for c in range(cols):
                dist_sq = ((r - cr) / rx) ** 2 + ((c - cc) / ry) ** 2
                if dist_sq <= 1.02:
                    mask[r][c] = 1
        return mask

    if shape == "triangle":
        center = (cols - 1) / 2.0
        max_half = (cols - 1) / 2.0
        for r in range(rows):
            frac = r / max(1, rows - 1)
            # Minimum half-width >= 1.0 so apex rows have at least 3 cells
            half_w = max(1.0, frac * max_half)
            for c in range(cols):
                if abs(c - center) <= half_w + 0.01:
                    mask[r][c] = 1
        return mask

    return [[1 for _ in range(cols)] for _ in range(rows)]


def _playable_neighbors(mask: List[List[int]], r: int, c: int) -> int:
    rows, cols = len(mask), len(mask[0])
    cnt = 0
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols and mask[nr][nc] == 1:
            cnt += 1
    return cnt


def _snap_to_playable(
    mask: List[List[int]],
    target_r: float,
    target_c: float,
    used: Set[Tuple[int, int]],
    min_neighbors: int = 2,
) -> Tuple[int, int]:
    rows, cols = len(mask), len(mask[0])
    best = None
    best_key = None
    for r in range(rows):
        for c in range(cols):
            if mask[r][c] != 1 or (r, c) in used:
                continue
            deg = _playable_neighbors(mask, r, c)
            penalty = 0 if deg >= min_neighbors else 1000
            dist = (r - target_r) ** 2 + (c - target_c) ** 2
            key = (penalty, dist, r, c)
            if best_key is None or key < best_key:
                best_key = key
                best = (r, c)
    if best is None:
        raise ValueError("Impossible de placer tous les points de depart dans la forme.")
    return best


def _compute_spawns(mask: List[List[int]], shape: str, player_count: int) -> List[Tuple[int, int]]:
    rows, cols = len(mask), len(mask[0])
    if shape in ("square", "rectangle"):
        corners = [
            (0, 0),
            (rows - 1, cols - 1),
            (0, cols - 1),
            (rows - 1, 0),
        ]
        return corners[:player_count]

    if shape == "circle":
        cr = (rows - 1) / 2.0
        cc = (cols - 1) / 2.0
        rx = max(1.0, (rows - 1) / 2.0) * 0.72
        ry = max(1.0, (cols - 1) / 2.0) * 0.72
        # NW, SE, NE, SW — balanced diagonals
        angles = [
            -3 * math.pi / 4,
            math.pi / 4,
            -math.pi / 4,
            3 * math.pi / 4,
        ]
        spawns: List[Tuple[int, int]] = []
        used: Set[Tuple[int, int]] = set()
        for ang in angles[:player_count]:
            tr = cr + rx * math.sin(ang)
            tc = cc + ry * math.cos(ang)
            pt = _snap_to_playable(mask, tr, tc, used, min_neighbors=2)
            spawns.append(pt)
            used.add(pt)
        return spawns

    if shape == "triangle":
        center = (cols - 1) / 2.0
        targets = [
            (1.0, center),                  # Top apex interior
            (float(rows - 1), float(cols - 1)),  # Bottom-right
            (float(rows - 1), 0.0),         # Bottom-left
            (float(rows - 1), center),      # Bottom-center
        ]
        spawns = []
        used = set()
        for tr, tc in targets[:player_count]:
            pt = _snap_to_playable(mask, tr, tc, used, min_neighbors=2)
            spawns.append(pt)
            used.add(pt)
        return spawns

    return [(0, 0), (rows - 1, cols - 1), (0, cols - 1), (rows - 1, 0)][:player_count]


def _spawns_connected(grid: List[List[int]], spawns: List[Tuple[int, int]]) -> bool:
    if len(spawns) <= 1:
        return True
    rows, cols = len(grid), len(grid[0])
    start = spawns[0]
    if grid[start[0]][start[1]] == -1:
        return False
    seen = {start}
    q = deque([start])
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in seen and grid[nr][nc] != -1:
                seen.add((nr, nc))
                q.append((nr, nc))
    return all(sp in seen for sp in spawns)


def build_shaped_grid(
    rows: int,
    cols: int,
    shape: str,
    wall_density: float,
    seed: int,
    player_count: int = 4,
) -> Tuple[List[List[int]], List[List[int]], List[Tuple[int, int]]]:
    """Build initial grid (-1 outside shape or interior wall, 0 playable), shape_mask, and spawns."""
    mask = _build_shape_mask(rows, cols, shape)
    grid = [[0 if mask[r][c] == 1 else -1 for c in range(cols)] for r in range(rows)]
    spawns = _compute_spawns(mask, shape, player_count)

    if wall_density <= 0.0:
        return grid, mask, spawns

    protected: Set[Tuple[int, int]] = set()
    for sr, sc in spawns:
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                nr, nc = sr + dr, sc + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    protected.add((nr, nc))

    playable_count = sum(mask[r][c] for r in range(rows) for c in range(cols))
    target_walls = int(playable_count * wall_density)

    candidates = []
    seen_pairs: Set[Tuple[Tuple[int, int], Tuple[int, int]]] = set()
    for r in range(rows):
        for c in range(cols):
            if mask[r][c] != 1 or (r, c) in protected:
                continue
            if shape == "triangle":
                # Mirror horizontally across vertical symmetry axis
                mr, mc = r, cols - 1 - c
            else:
                # Point-symmetric mirroring
                mr, mc = rows - 1 - r, cols - 1 - c

            if mask[mr][mc] != 1 or (mr, mc) in protected:
                pair = ((r, c), (r, c))
            else:
                p1, p2 = ((r, c), (mr, mc)) if (r, c) <= (mr, mc) else ((mr, mc), (r, c))
                pair = (p1, p2)

            if pair not in seen_pairs:
                seen_pairs.add(pair)
                candidates.append(pair)

    rng = random.Random(seed)
    rng.shuffle(candidates)

    placed = 0
    for p1, p2 in candidates:
        if placed >= target_walls:
            break
        r1, c1 = p1
        r2, c2 = p2
        grid[r1][c1] = -1
        added = 1
        if p1 != p2 and placed + 1 < target_walls:
            grid[r2][c2] = -1
            added = 2

        if not _spawns_connected(grid, spawns):
            grid[r1][c1] = 0
            if added == 2:
                grid[r2][c2] = 0
            continue
        placed += added

    return grid, mask, spawns
