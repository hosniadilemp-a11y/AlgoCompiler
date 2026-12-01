"""Timeout-guarded subprocess bridge to AlgoCompiler for Territory Arena bots."""

from dataclasses import dataclass, field
import hashlib
import json
import os
import subprocess
import sys
import threading
from typing import Any, Dict, List

from web.arena.config import COMPILE_TIMEOUT_SECONDS

_WORKER_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "sandbox_worker.py"))
_COMPILE_CACHE_LOCK = threading.Lock()
_COMPILE_CACHE: Dict[str, "CompiledBotResult"] = {}

STARTER_BOT_TEMPLATE = """// ================================================================
// MON PREMIER BOT - TERRITORY ARENA (Niveau Débutant L1)
// ================================================================
// Paramètres reçus par votre fonction à chaque tour :
//   grille[x][y] : contenu de la case (ligne x, colonne y)
//                    0     = case LIBRE (à capturer !)
//                    -1    = MUR ou zone hors de la grille (interdit)
//                    monId = déjà MA case
//                    autre = case d'un adversaire
//   N, M         : dimensions de la grille (lignes 0..N-1, colonnes 0..M-1)
//   x, y         : ma position actuelle sur la grille
//   monId        : mon numéro de joueur (1, 2, 3 ou 4)
//   tour         : numéro du tour actuel
//
// Valeur à retourner (direction du prochain pas) :
//   1 = Haut   (ligne x - 1, colonne y)
//   2 = Bas    (ligne x + 1, colonne y)
//   3 = Gauche (ligne x, colonne y - 1)
//   4 = Droite (ligne x, colonne y + 1)
// ================================================================

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Debut
    // 1. Chercher une case LIBRE (0) juste à côté de moi

    // Case en HAUT (x - 1, y)
    Si (x - 1 >= 0) Et (grille[x - 1][y] = 0) Alors
        Retourner(1);
    Fsi

    // Case à DROITE (x, y + 1)
    Si (y + 1 < M) Et (grille[x][y + 1] = 0) Alors
        Retourner(4);
    Fsi

    // Case en BAS (x + 1, y)
    Si (x + 1 < N) Et (grille[x + 1][y] = 0) Alors
        Retourner(2);
    Fsi

    // Case à GAUCHE (x, y - 1)
    Si (y - 1 >= 0) Et (grille[x][y - 1] = 0) Alors
        Retourner(3);
    Fsi

    // 2. Si aucune case libre n'est à côté, se déplacer sur mon territoire (monId)
    Si (x + 1 < N) Et (grille[x + 1][y] = monId) Alors
        Retourner(2);
    Fsi
    Si (y + 1 < M) Et (grille[x][y + 1] = monId) Alors
        Retourner(4);
    Fsi
    Si (x - 1 >= 0) Et (grille[x - 1][y] = monId) Alors
        Retourner(1);
    Fsi

    // Par défaut : aller à Gauche
    Retourner(3);
Fin;
"""


@dataclass
class CompiledBotResult:
    name: str
    code_hash: str
    success: bool
    python_code: str = ""
    errors: List[Dict[str, Any]] = field(default_factory=list)


def compute_code_hash(source_code: str) -> str:
    return hashlib.sha256((source_code or "").encode("utf-8")).hexdigest()


def minimal_subprocess_env() -> Dict[str, str]:
    """Return a clean environment containing zero application secrets (Windows & Linux/Render safe)."""
    env: Dict[str, str] = {"PYTHONIOENCODING": "utf-8"}
    if sys.platform == "win32":
        for key in ("SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP"):
            val = os.environ.get(key)
            if val:
                env[key] = val
    else:
        env["PATH"] = "/usr/local/bin:/usr/bin:/bin"
        env["HOME"] = "/tmp"
        env["TMPDIR"] = "/tmp"
    return env


def compile_bot_safe(source_code: str, name: str = "Bot") -> CompiledBotResult:
    """Compile a student .algo bot inside a timeout-guarded isolated subprocess."""
    code_hash = compute_code_hash(source_code)
    with _COMPILE_CACHE_LOCK:
        cached = _COMPILE_CACHE.get(code_hash)
    if cached is not None:
        return CompiledBotResult(
            name=name,
            code_hash=code_hash,
            success=cached.success,
            python_code=cached.python_code,
            errors=list(cached.errors),
        )

    payload = json.dumps({"source_code": source_code or ""}, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [sys.executable, _WORKER_PATH, "--mode", "compile"],
            input=payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=COMPILE_TIMEOUT_SECONDS,
            env=minimal_subprocess_env(),
        )
    except subprocess.TimeoutExpired:
        return CompiledBotResult(
            name=name,
            code_hash=code_hash,
            success=False,
            errors=[{
                "line": 1,
                "column": 0,
                "type": "Compile Timeout",
                "message": "Compilation expirée (erreur de syntaxe ou boucle dans le parseur).",
            }],
        )
    except Exception as exc:
        return CompiledBotResult(
            name=name,
            code_hash=code_hash,
            success=False,
            errors=[{
                "line": 0,
                "column": 0,
                "type": "Compile Error",
                "message": str(exc),
            }],
        )

    stdout = (proc.stdout or "").strip()
    if not stdout:
        err_msg = (proc.stderr or "").strip() or f"Worker exited with code {proc.returncode}"
        return CompiledBotResult(
            name=name,
            code_hash=code_hash,
            success=False,
            errors=[{"line": 0, "column": 0, "type": "Compile Error", "message": err_msg[:400]}],
        )

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return CompiledBotResult(
            name=name,
            code_hash=code_hash,
            success=False,
            errors=[{"line": 0, "column": 0, "type": "Compile Error", "message": "Réponse invalide du compilateur."}],
        )

    result = CompiledBotResult(
        name=name,
        code_hash=code_hash,
        success=bool(data.get("success")),
        python_code=str(data.get("python_code") or ""),
        errors=list(data.get("errors") or []),
    )
    with _COMPILE_CACHE_LOCK:
        if len(_COMPILE_CACHE) > 256:
            _COMPILE_CACHE.clear()
        _COMPILE_CACHE[code_hash] = result
    return result
