"""Configuration constants for Territory Arena inside AlgoCompiler."""

MIN_GRID_SIZE = 8
STUDENT_MAX_GRID_SIZE = 30
ADMIN_MAX_GRID_SIZE = 40

DEFAULT_ROWS = 20
DEFAULT_COLS = 20
DEFAULT_MAX_TURNS = 120
MIN_TURNS = 20
STUDENT_MAX_TURNS = 300
ADMIN_MAX_TURNS = 500

NO_CAPTURE_STOP_TURNS = 50
DEFAULT_WALL_DENSITY = 0.06
MAX_WALL_DENSITY = 0.25

COMPILE_TIMEOUT_SECONDS = 5.0
MATCH_SUBPROCESS_TIMEOUT_SECONDS = 25.0
TURN_TIMEOUT_SECONDS = 0.08
MAX_LOOP_STEPS_PER_TURN = 150_000

MAX_BOTS_PER_STUDENT = 3

VALID_SHAPES = ("square", "rectangle", "triangle", "circle")
SHAPE_LABELS = {
    "square": "Carré",
    "rectangle": "Rectangle",
    "triangle": "Triangle",
    "circle": "Cercle",
}

DIFFICULTY_TIERS = ("basic", "medium", "hard", "super_hard")
DIFFICULTY_LABELS = {
    "basic": "Basique (Heuristiques)",
    "medium": "Moyen (GPT / Mistral)",
    "hard": "Difficile (DeepSeek / Gemini)",
    "super_hard": "Super Difficile (Claude)",
}

QUALIFICATION_MATCHES = 5
QUALIFICATION_ROWS = 20
QUALIFICATION_COLS = 20
QUALIFICATION_SHAPE = "square"
QUALIFICATION_MAX_TURNS = 120
QUALIFICATION_WALL_DENSITY = 0.06

PRACTICE_MIN_INTERVAL_SECONDS = 2.0
PRACTICE_MAX_PER_WINDOW = 25
PRACTICE_WINDOW_SECONDS = 600
