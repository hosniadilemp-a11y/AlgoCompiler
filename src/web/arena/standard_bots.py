"""Basic heuristic Python bots used for student practice and the 5-game qualification gate."""

import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Tuple

DIRS = [
    (1, -1, 0),  # Haut
    (2, 1, 0),   # Bas
    (3, 0, -1),  # Gauche
    (4, 0, 1),   # Droite
]


@dataclass(frozen=True)
class StandardBotSpec:
    bot_id: str
    name: str
    label: str
    description: str
    difficulty: str
    factory: Callable[[int], Callable[[List[List[int]], int, int, int, int, int, int], int]]


def _valid_moves(
    grid: List[List[int]], rows: int, cols: int, x: int, y: int, mon_id: int
) -> List[Tuple[int, int, int]]:
    """Only free (0) or own (mon_id) cells are valid destinations."""
    res = []
    for d, dx, dy in DIRS:
        nx, ny = x + dx, y + dy
        if 0 <= nx < rows and 0 <= ny < cols and grid[nx][ny] in (0, mon_id):
            res.append((d, nx, ny))
    return res


def _make_touriste(seed: int):
    rng = random.Random(seed)

    def _fn(grid, rows, cols, x, y, mon_id, tour):
        moves = _valid_moves(grid, rows, cols, x, y, mon_id)
        if not moves:
            return 1
        return rng.choice(moves)[0]

    return _fn


def _make_mur(seed: int):
    state = {"dir_idx": seed % 4}
    clockwise = [4, 2, 3, 1]

    def _fn(grid, rows, cols, x, y, mon_id, tour):
        delta_map = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}
        for offset in range(4):
            idx = (state["dir_idx"] + offset) % 4
            d = clockwise[idx]
            dx, dy = delta_map[d]
            nx, ny = x + dx, y + dy
            if 0 <= nx < rows and 0 <= ny < cols and grid[nx][ny] in (0, mon_id):
                state["dir_idx"] = idx
                return d
        return 1

    return _fn


def _make_zigzag(seed: int):
    rng = random.Random(seed)

    def _fn(grid, rows, cols, x, y, mon_id, tour):
        moves = _valid_moves(grid, rows, cols, x, y, mon_id)
        if not moves:
            return 1
        preferred = (
            (1 if (tour // 3 + seed) % 2 == 0 else 2)
            if tour % 2 == 0
            else (4 if (tour // 4 + seed) % 2 == 0 else 3)
        )
        for m in moves:
            if m[0] == preferred:
                return m[0]
        return rng.choice(moves)[0]

    return _fn


def _make_glouton(seed: int):
    rng = random.Random(seed)

    def _fn(grid, rows, cols, x, y, mon_id, tour):
        moves = _valid_moves(grid, rows, cols, x, y, mon_id)
        if not moves:
            return 1
        neutral = [m for m in moves if grid[m[1]][m[2]] == 0]
        if neutral and rng.random() < 0.75:
            return rng.choice(neutral)[0]
        return rng.choice(moves)[0]

    return _fn


def _make_prudent(seed: int):
    rng = random.Random(seed)

    def _fn(grid, rows, cols, x, y, mon_id, tour):
        moves = _valid_moves(grid, rows, cols, x, y, mon_id)
        if not moves:
            return 1
        cx, cy = rows // 2, cols // 2
        if rng.random() < 0.5:
            moves.sort(key=lambda m: (0 if grid[m[1]][m[2]] == 0 else 1, abs(m[1] - cx) + abs(m[2] - cy)))
            return moves[0][0]
        return rng.choice(moves)[0]

    return _fn


STANDARD_BOTS: List[StandardBotSpec] = [
    StandardBotSpec(
        bot_id="std_touriste",
        name="Le Touriste",
        label="Basique · Aléatoire",
        description="Se déplace au hasard sur les cases libres ou son territoire.",
        difficulty="basic",
        factory=_make_touriste,
    ),
    StandardBotSpec(
        bot_id="std_mur",
        name="Le Mur",
        label="Basique · Périphérie",
        description="Longe les bords et les obstacles dans le sens horaire.",
        difficulty="basic",
        factory=_make_mur,
    ),
    StandardBotSpec(
        bot_id="std_zigzag",
        name="Le Zigzag",
        label="Basique · Balayage simple",
        description="Alterne horizontalement et verticalement sans analyser les voisins.",
        difficulty="basic",
        factory=_make_zigzag,
    ),
    StandardBotSpec(
        bot_id="std_glouton",
        name="Le Glouton",
        label="Basique · Voisin Libre",
        description="Cherche une case libre adjacente dans 75% des cas.",
        difficulty="basic",
        factory=_make_glouton,
    ),
    StandardBotSpec(
        bot_id="std_prudent",
        name="Le Prudent",
        label="Basique · Centre",
        description="Alterne entre mouvement aléatoire et attirance vers le centre.",
        difficulty="basic",
        factory=_make_prudent,
    ),
]

STANDARD_BOTS_BY_ID: Dict[str, StandardBotSpec] = {b.bot_id: b for b in STANDARD_BOTS}
