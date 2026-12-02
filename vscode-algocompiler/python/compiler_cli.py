#!/usr/bin/env python3
"""Standalone CLI bridge between the AlgoCompiler VS Code extension and AlgoCompiler.

Bundles `compiler/` and `ply/` alongside this script so users only need Python 3.

Usage:
    python compiler_cli.py --check <file.algo | ->
    python compiler_cli.py --transpile <file.algo | ->
    python compiler_cli.py --run <file.algo>
"""

import argparse
import json
import os
import re
import sys
import traceback
from typing import Any, Dict, List, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

# Ensure UTF-8 I/O on Windows terminals
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _read_source(file_arg: str) -> str:
    if file_arg == "-":
        return sys.stdin.read()
    with open(file_arg, "r", encoding="utf-8-sig") as f:
        return f.read()


def _wrap_arena_bot_if_needed(source: str) -> Tuple[str, int]:
    """If the file defines a standalone ChoisirDirection bot without Algorithme header,
    wrap it so diagnostics still validate syntax/types cleanly."""
    has_algo = bool(re.search(r"^\s*algorithme\b", source, flags=re.IGNORECASE | re.MULTILINE))
    has_bot = bool(re.search(r"^\s*fonction\s+choisirdirection\b", source, flags=re.IGNORECASE | re.MULTILINE))
    if has_algo or not has_bot:
        return source, 0
    wrapped = (
        "Algorithme ArenaBotPreview;\n"
        f"{source.rstrip()}\n"
        "Debut\n"
        "    Ecrire(\"Bot Territory Arena pret.\");\n"
        "Fin.\n"
    )
    return wrapped, 1


def _compile_source(source: str) -> Tuple[str, List[Dict[str, Any]]]:
    from compiler.parser import compile_algo

    if not source.strip():
        return "", []

    wrapped, line_offset = _wrap_arena_bot_if_needed(source)
    py_code, raw_errors = compile_algo(wrapped)

    errors: List[Dict[str, Any]] = []
    for err in raw_errors or []:
        if isinstance(err, dict):
            item = {
                "line": int(err.get("line") or 1),
                "column": int(err.get("column") or 0),
                "type": str(err.get("type") or "Erreur"),
                "message": str(err.get("message") or "Erreur de compilation"),
            }
        else:
            item = {
                "line": 1,
                "column": 0,
                "type": "Erreur",
                "message": str(err),
            }
        if line_offset and item["line"] > line_offset:
            item["line"] -= line_offset
        errors.append(item)

    return py_code or "", errors


def cmd_check(file_arg: str) -> int:
    try:
        source = _read_source(file_arg)
        py_code, errors = _compile_source(source)
        result = {
            "success": len(errors) == 0 and (bool(py_code) or not source.strip()),
            "errors": errors,
        }
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as exc:
        result = {
            "success": False,
            "errors": [
                {
                    "line": 1,
                    "column": 0,
                    "type": "Erreur Compilateur",
                    "message": str(exc),
                }
            ],
        }
        print(json.dumps(result, ensure_ascii=False))
        return 0


def cmd_transpile(file_arg: str) -> int:
    source = _read_source(file_arg)
    py_code, errors = _compile_source(source)
    if errors:
        for err in errors:
            print(
                f"[Ligne {err['line']}] {err['type']}: {err['message']}",
                file=sys.stderr,
            )
        return 1
    print(py_code)
    return 0


def cmd_run(file_arg: str) -> int:
    abs_path = os.path.abspath(file_arg)
    file_name = os.path.basename(abs_path)
    print(f"=== AlgoCompiler : {file_name} ===")
    try:
        source = _read_source(abs_path)
    except OSError as exc:
        print(f"Erreur de lecture du fichier : {exc}", file=sys.stderr)
        return 1

    py_code, errors = _compile_source(source)
    if errors:
        print("\nErreurs de compilation :", file=sys.stderr)
        for err in errors:
            print(
                f"  Ligne {err['line']}: [{err['type']}] {err['message']}",
                file=sys.stderr,
            )
        return 1

    if not py_code.strip():
        print("(Programme vide)")
        return 0

    # Change working directory to the .algo file's folder so file I/O (Chapter 10) works naturally
    orig_cwd = os.getcwd()
    file_dir = os.path.dirname(abs_path)
    if file_dir:
        os.chdir(file_dir)

    try:
        exec_globals: Dict[str, Any] = {"__name__": "__main__"}
        compiled_obj = compile(py_code, f"{file_name} (AlgoCompiler)", "exec")
        exec(compiled_obj, exec_globals)
        print("\n=== Exécution terminée avec succès ===")
        return 0
    except KeyboardInterrupt:
        print("\n=== Exécution interrompue par l'utilisateur ===", file=sys.stderr)
        return 130
    except Exception as exc:
        try:
            from compiler.french_exception_translator import translate_exception
            friendly = translate_exception(exc)
        except Exception:
            friendly = f"{type(exc).__name__}: {exc}"
        print(f"\nErreur d'exécution : {friendly}", file=sys.stderr)
        return 1
    finally:
        os.chdir(orig_cwd)


def main() -> int:
    parser = argparse.ArgumentParser(description="AlgoCompiler CLI for VS Code")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", metavar="FILE", help="Check syntax/semantics and print JSON diagnostics")
    group.add_argument("--transpile", metavar="FILE", help="Print generated Python code")
    group.add_argument("--run", metavar="FILE", help="Compile and execute interactively")
    args = parser.parse_args()

    if args.check is not None:
        return cmd_check(args.check)
    if args.transpile is not None:
        return cmd_transpile(args.transpile)
    if args.run is not None:
        return cmd_run(args.run)
    return 1


if __name__ == "__main__":
    sys.exit(main())
