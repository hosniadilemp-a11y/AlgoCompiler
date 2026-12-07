#!/usr/bin/env python3
"""Standalone CLI bridge between the AlgoCompiler VS Code extension and AlgoCompiler.

Bundles `compiler/` and `ply/` alongside this script so users only need Python 3.

Usage:
    python compiler_cli.py --check <file.algo | ->
    python compiler_cli.py --transpile <file.algo | ->
    python compiler_cli.py --run <file.algo> [--trace-out <trace.jsonl>]
"""

import argparse
import builtins
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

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
        from compiler.debugger import extract_static_variables

        source = _read_source(file_arg)
        py_code, errors = _compile_source(source)
        success = len(errors) == 0 and (bool(py_code) or not source.strip())
        variables = extract_static_variables(py_code) if (success and py_code) else {}
        result = {
            "success": success,
            "errors": errors,
            "variables": variables,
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
            "variables": {},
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


def _write_trace_event(trace_fp: Any, event_obj: Dict[str, Any]) -> None:
    if trace_fp is None:
        return
    try:
        trace_fp.write(json.dumps(event_obj, ensure_ascii=False) + "\n")
        trace_fp.flush()
    except Exception:
        pass


def cmd_run(file_arg: str, trace_out: Optional[str] = None) -> int:
    abs_path = os.path.abspath(file_arg)
    file_name = os.path.basename(abs_path)
    print(f"=== AlgoCompiler : {file_name} ===")

    trace_fp = None
    if trace_out:
        try:
            trace_dir = os.path.dirname(os.path.abspath(trace_out))
            if trace_dir:
                os.makedirs(trace_dir, exist_ok=True)
            trace_fp = open(trace_out, "w", encoding="utf-8")
            _write_trace_event(trace_fp, {"type": "start", "file": file_name})
        except OSError:
            trace_fp = None

    try:
        try:
            source = _read_source(abs_path)
        except OSError as exc:
            err_msg = f"Erreur de lecture du fichier : {exc}"
            print(err_msg, file=sys.stderr)
            _write_trace_event(trace_fp, {"type": "error", "message": err_msg})
            return 1

        py_code, errors = _compile_source(source)
        if errors:
            print("\nErreurs de compilation :", file=sys.stderr)
            for err in errors:
                print(
                    f"  Ligne {err['line']}: [{err['type']}] {err['message']}",
                    file=sys.stderr,
                )
            first = errors[0]
            _write_trace_event(
                trace_fp,
                {
                    "type": "error",
                    "message": f"Ligne {first['line']}: [{first['type']}] {first['message']}",
                },
            )
            return 1

        if not py_code.strip():
            print("(Programme vide)")
            _write_trace_event(trace_fp, {"type": "done", "variables": {}})
            return 0

        # Change working directory to the .algo file's folder so file I/O (Chapter 10) works naturally
        orig_cwd = os.getcwd()
        file_dir = os.path.dirname(abs_path)
        if file_dir:
            os.chdir(file_dir)

        tracer = None
        exec_globals: Dict[str, Any] = {"__name__": "__main__"}
        try:
            if trace_fp is not None:
                from compiler.debugger import TraceRunner, extract_runtime_snapshot

                tracer = TraceRunner()
                step_counter = [0]

                def on_step(step: Dict[str, Any]) -> None:
                    variables = step.get("variables", {})
                    if not variables:
                        return
                    step_counter[0] += 1
                    _write_trace_event(
                        trace_fp,
                        {
                            "type": "step",
                            "index": step_counter[0],
                            "variables": variables,
                        },
                    )

                def traced_input(prompt: Any = "") -> str:
                    snapshot = extract_runtime_snapshot(exec_globals)
                    if not snapshot and tracer.last_variables:
                        snapshot = tracer.last_variables
                    step_counter[0] += 1
                    _write_trace_event(
                        trace_fp,
                        {
                            "type": "step",
                            "index": step_counter[0],
                            "variables": snapshot,
                            "waitingInput": True,
                        },
                    )
                    return builtins.input(prompt)

                exec_globals["input"] = traced_input
                tracer.run(py_code, exec_globals, on_step=on_step)
                final_snapshot = extract_runtime_snapshot(exec_globals)
                if not final_snapshot and tracer.last_variables:
                    final_snapshot = tracer.last_variables
                _write_trace_event(trace_fp, {"type": "done", "variables": final_snapshot})
            else:
                compiled_obj = compile(py_code, f"{file_name} (AlgoCompiler)", "exec")
                exec(compiled_obj, exec_globals)

            print("\n=== Exécution terminée avec succès ===")
            return 0
        except KeyboardInterrupt:
            print("\n=== Exécution interrompue par l'utilisateur ===", file=sys.stderr)
            if trace_fp is not None:
                from compiler.debugger import extract_runtime_snapshot

                snap = extract_runtime_snapshot(exec_globals) or (tracer.last_variables if tracer else {})
                _write_trace_event(
                    trace_fp,
                    {
                        "type": "error",
                        "message": "Exécution interrompue par l'utilisateur.",
                        "variables": snap,
                    },
                )
            return 130
        except Exception as exc:
            try:
                from compiler.french_exception_translator import translate_exception

                friendly = translate_exception(exc)
            except Exception:
                friendly = f"{type(exc).__name__}: {exc}"
            print(f"\nErreur d'exécution : {friendly}", file=sys.stderr)
            if trace_fp is not None:
                from compiler.debugger import extract_runtime_snapshot

                snap = extract_runtime_snapshot(exec_globals) or (tracer.last_variables if tracer else {})
                _write_trace_event(
                    trace_fp,
                    {
                        "type": "error",
                        "message": friendly,
                        "variables": snap,
                    },
                )
            return 1
        finally:
            os.chdir(orig_cwd)
    finally:
        if trace_fp is not None:
            try:
                trace_fp.close()
            except Exception:
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description="AlgoCompiler CLI for VS Code")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", metavar="FILE", help="Check syntax/semantics and print JSON diagnostics")
    group.add_argument("--transpile", metavar="FILE", help="Print generated Python code")
    group.add_argument("--run", metavar="FILE", help="Compile and execute interactively")
    parser.add_argument(
        "--trace-out",
        metavar="TRACE_FILE",
        default=None,
        help="Write JSONL execution trace snapshots for the VS Code inspector",
    )
    args = parser.parse_args()

    if args.check is not None:
        return cmd_check(args.check)
    if args.transpile is not None:
        return cmd_transpile(args.transpile)
    if args.run is not None:
        return cmd_run(args.run, trace_out=args.trace_out)
    return 1


if __name__ == "__main__":
    sys.exit(main())
