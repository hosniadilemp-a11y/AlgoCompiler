"""Standalone execution tracer and static variable inspector for AlgoCompiler VS Code extension."""

import json
import re
import sys
from typing import Any, Callable, Dict, List, Optional, Tuple


def format_declared_type(raw_type: str) -> str:
    """Format an internal compiler type string into a human-readable French Algo type."""
    if not raw_type:
        return "Inconnu"
    cleaned = str(raw_type).strip()
    if cleaned.endswith("_TYPE"):
        cleaned = cleaned[:-5]

    upper = cleaned.upper()
    if upper == "POINTEUR":
        return "Pointeur"
    if upper.startswith("POINTEUR_"):
        target = cleaned[9:]
        return f"Pointeur (^{format_declared_type(target)})" if target else "Pointeur"
    if upper.startswith("TABLEAU_"):
        return f"Tableau ({format_declared_type(cleaned[8:])})"
    if upper.startswith("MATRICE_"):
        return f"Matrice ({format_declared_type(cleaned[8:])})"
    if upper == "CHAINE":
        return "Chaine"
    if upper == "ENTIER":
        return "Entier"
    if upper == "REEL":
        return "Reel"
    if upper == "BOOLEEN":
        return "Booleen"
    if upper == "CARACTERE":
        return "Caractere"
    return cleaned


def format_algo_value(val: Any) -> str:
    """Format a Python runtime value into its AlgoCompiler display representation."""
    if val is None:
        return "NIL"
    if isinstance(val, bool):
        return "Vrai" if val else "Faux"
    if isinstance(val, list):
        return "[" + ", ".join(format_algo_value(item) for item in val) + "]"
    if isinstance(val, dict):
        items = [f"{k}: {format_algo_value(v)}" for k, v in val.items()]
        return "{" + ", ".join(items) + "}"
    return str(val)


def extract_static_variables(py_code: str) -> Dict[str, Dict[str, Any]]:
    """Extract declared variables, addresses, types, and sizes from transpiled Python code."""
    if not py_code:
        return {}

    match = re.search(r"^_algo_vars_info\s*=\s*(\{.*\})$", py_code, flags=re.MULTILINE)
    if not match:
        return {}

    try:
        vars_info = json.loads(match.group(1))
    except Exception:
        return {}

    static_vars: Dict[str, Dict[str, Any]] = {}
    for key, info in vars_info.items():
        if not isinstance(info, dict) or str(key).startswith("_"):
            continue
        scope = key.split(".", 1)[0] if "." in key else "global"
        addr = info.get("addr")
        static_vars[key] = {
            "name": key,
            "value": "—",
            "address": f"@{addr}" if addr is not None else "-",
            "type": format_declared_type(str(info.get("type", ""))),
            "size": info.get("size", "-"),
            "scope": scope,
            "isHeap": False,
            "initialized": False,
        }
    return static_vars


def _infer_base_size(algo_type: str, value: Any) -> Any:
    """Fallback simulated byte size when not explicitly provided by _algo_vars_info."""
    if algo_type == "Entier":
        return 4
    if algo_type == "Reel":
        return 8
    if algo_type in ("Booleen", "Caractere"):
        return 1
    if isinstance(value, list) and "Chaine" in algo_type:
        return len(value)
    if isinstance(value, list) and "Tableau" in algo_type:
        return len(value)
    if isinstance(value, str):
        return value.index("#0") if "#0" in value else len(value)
    return "-"


def extract_runtime_snapshot(
    exec_globals: Dict[str, Any],
    frame_locals: Optional[Dict[str, Any]] = None,
    func_name: str = "<module>",
) -> Dict[str, Dict[str, Any]]:
    """Build a snapshot of all visible variables and heap allocations in the current frame."""
    local_vars: Dict[str, Dict[str, Any]] = {}
    mem_map = exec_globals.get("_algo_vars_info", {})
    pointer_cls = exec_globals.get("Pointer")
    is_global = func_name == "<module>"

    vars_to_process: List[Tuple[str, Any, str, str, str]] = []
    if is_global:
        source_locals = frame_locals if frame_locals is not None else exec_globals
        for k, v in source_locals.items():
            vars_to_process.append((k, v, k, k, "global"))
    else:
        for k, v in exec_globals.items():
            if k in mem_map and "." not in k:
                vars_to_process.append((k, v, k, k, "global"))
        if frame_locals is not None:
            for k, v in frame_locals.items():
                vars_to_process.append((k, v, f"{func_name}.{k}", f"{func_name}.{k}", func_name))

    for original_k, v, map_key, display_key, scope in vars_to_process:
        if original_k.startswith("_"):
            continue
        if original_k in ("builtins", "__builtins__", "sys", "Pointer", "input", "print"):
            continue
        if callable(v):
            continue

        var_address = "-"
        python_type = type(v).__name__
        algo_type = python_type
        if python_type == "int":
            algo_type = "Entier"
        elif python_type == "float":
            algo_type = "Reel"
        elif python_type == "bool":
            algo_type = "Booleen"
        elif python_type == "str":
            algo_type = "Chaine"
        elif python_type == "list":
            algo_type = "Tableau"
        elif python_type == "dict":
            algo_type = "Enregistrement"

        if map_key in mem_map:
            info = mem_map[map_key]
            if info.get("addr") is not None:
                var_address = f"@{info['addr']}"
            if info.get("type"):
                algo_type = format_declared_type(str(info["type"]))
                if isinstance(v, list) and not any(
                    tag in algo_type for tag in ("Tableau", "Matrice", "Chaine", "Pointeur")
                ):
                    if v and isinstance(v[0], list):
                        algo_type = f"Matrice ({algo_type})"
                    else:
                        algo_type = f"Tableau ({algo_type})"

        is_pointer = (pointer_cls is not None and isinstance(v, pointer_cls)) or python_type == "Pointer"
        if is_pointer:
            if not algo_type.startswith("Pointeur"):
                algo_type = "Pointeur"
            var_size = mem_map[map_key].get("size", 1) if map_key in mem_map else 1
            local_vars[display_key] = {
                "name": display_key,
                "value": str(v),
                "address": var_address,
                "type": algo_type,
                "size": var_size,
                "scope": scope,
                "isHeap": False,
                "initialized": True,
            }
            continue

        var_size = _infer_base_size(algo_type, v)
        if map_key in mem_map and "size" in mem_map[map_key]:
            var_size = mem_map[map_key]["size"]

        local_vars[display_key] = {
            "name": display_key,
            "value": format_algo_value(v),
            "address": var_address,
            "type": algo_type,
            "size": var_size,
            "scope": scope,
            "isHeap": False,
            "initialized": True,
        }

    # Include dynamic heap blocks (_algo_heap)
    algo_heap = exec_globals.get("_algo_heap", {})
    if isinstance(algo_heap, dict) and algo_heap:
        ptr_types: Dict[int, str] = {}
        all_vars = dict(exec_globals)
        if frame_locals is not None:
            all_vars.update(frame_locals)

        for k, v in all_vars.items():
            heap_addr = getattr(v, "_heap_addr", None)
            if heap_addr:
                lookup_k = k if k in mem_map else f"{func_name}.{k}"
                if lookup_k in mem_map:
                    ptype = str(mem_map[lookup_k].get("type", ""))
                    if ptype.upper().startswith("POINTEUR_"):
                        ptr_types[int(heap_addr)] = ptype[9:]

        for _ in range(2):
            for heap_addr_key, heap_val in algo_heap.items():
                try:
                    h_addr = int(heap_addr_key)
                except (TypeError, ValueError):
                    continue
                if h_addr in ptr_types and isinstance(heap_val, list):
                    base = ptr_types[h_addr]
                    if base.upper().startswith("POINTEUR_"):
                        subtype = base[9:]
                        for item in heap_val:
                            item_addr = getattr(item, "_heap_addr", None)
                            if item_addr:
                                ptr_types[int(item_addr)] = subtype

        algo_heap_types = exec_globals.setdefault("_algo_heap_types", {})
        for addr, ptype in ptr_types.items():
            algo_heap_types[addr] = ptype
        ptr_types = algo_heap_types

        algo_record_sizes = exec_globals.get("_algo_record_sizes", {})

        for heap_addr_key, heap_val in algo_heap.items():
            try:
                heap_addr_int = int(heap_addr_key)
            except (TypeError, ValueError):
                continue

            if isinstance(heap_val, dict):
                rec_type_name = "Enregistrement"
                if heap_addr_int in ptr_types:
                    bt = ptr_types[heap_addr_int]
                    rec_type_name = bt[9:] if bt.upper().startswith("POINTEUR_") else bt

                actual_byte_size = algo_record_sizes.get(rec_type_name, len(heap_val) * 4)
                fields_to_format = list(heap_val.items())[:4]
                field_summary = ", ".join(
                    f"{fk}={format_algo_value(fv)}" for fk, fv in fields_to_format
                )
                if len(heap_val) > 4:
                    field_summary += ", ..."

                local_vars[f"heap_{heap_addr_key}"] = {
                    "name": f"Tas @{heap_addr_key}",
                    "value": f"{{{field_summary}}}",
                    "address": f"@{heap_addr_key}",
                    "type": rec_type_name,
                    "size": actual_byte_size,
                    "scope": "heap",
                    "isHeap": True,
                    "initialized": True,
                }
                continue

            if isinstance(heap_val, list):
                dyn_type = "Dynamique"
                info = mem_map.get(f"_heap_{heap_addr_key}", {})
                elem_size = info.get("element_size", 1)

                if heap_addr_int in ptr_types:
                    base_type = ptr_types[heap_addr_int]
                    if base_type.upper().startswith("POINTEUR_"):
                        dyn_type = "^" + base_type[9:]
                    else:
                        dyn_type = format_declared_type(base_type)

                logical_count = len(heap_val)
                if dyn_type == "Caractere":
                    display_type = "Tableau (Caractere)"
                    display_val = format_algo_value(heap_val)
                elif logical_count == 1:
                    display_type = f"Valeur ({dyn_type})"
                    display_val = format_algo_value(heap_val[0]) if heap_val else "NIL"
                else:
                    display_type = f"Tableau ({dyn_type})"
                    display_val = format_algo_value(heap_val)

                local_vars[f"heap_{heap_addr_key}"] = {
                    "name": f"Tas @{heap_addr_key}",
                    "value": display_val,
                    "address": f"@{heap_addr_key}",
                    "type": display_type,
                    "size": len(heap_val) * elem_size,
                    "scope": "heap",
                    "isHeap": True,
                    "initialized": True,
                }

    return local_vars


class TraceRunner:
    """Execute transpiled AlgoCompiler code under sys.settrace and emit deduplicated snapshots."""

    def __init__(self, max_steps: int = 50000, max_snapshots: int = 500):
        self.steps: List[Dict[str, Any]] = []
        self.step_count = 0
        self.max_steps = max_steps
        self.max_snapshots = max_snapshots
        self.on_step: Optional[Callable[[Dict[str, Any]], None]] = None
        self.last_snapshot_key: Optional[str] = None
        self.last_variables: Dict[str, Dict[str, Any]] = {}

    def trace_calls(self, frame: Any, event: str, arg: Any) -> Any:
        if event != "call":
            return None
        co = frame.f_code
        if co.co_filename != "<string>" or co.co_name.startswith("_") or co.co_name == "Pointer":
            return None
        return self.trace_lines

    def trace_lines(self, frame: Any, event: str, arg: Any) -> Any:
        self.step_count += 1
        if self.step_count > self.max_steps:
            raise RuntimeError("Limite d'exécution dépassée (possible boucle infinie)")

        if event not in ("line", "return"):
            return self.trace_lines

        co = frame.f_code
        if co.co_filename != "<string>" or co.co_name.startswith("_") or co.co_name == "Pointer":
            return None

        if "_algo_vars_info" not in frame.f_globals:
            return self.trace_lines

        try:
            snapshot = extract_runtime_snapshot(
                frame.f_globals,
                frame_locals=frame.f_locals,
                func_name=co.co_name,
            )
            snapshot_key = json.dumps(snapshot, sort_keys=True, ensure_ascii=False)
            if snapshot_key != self.last_snapshot_key:
                self.last_snapshot_key = snapshot_key
                self.last_variables = snapshot
                if len(self.steps) < self.max_snapshots:
                    step = {
                        "line": frame.f_lineno,
                        "variables": snapshot,
                        "event": event,
                    }
                    self.steps.append(step)
                    if self.on_step is not None:
                        self.on_step(step)
        except Exception:
            pass

        return self.trace_lines

    def run(
        self,
        code: str,
        exec_globals: Dict[str, Any],
        on_step: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> List[Dict[str, Any]]:
        self.steps = []
        self.step_count = 0
        self.on_step = on_step
        self.last_snapshot_key = None
        self.last_variables = {}

        compiled = compile(code, "<string>", "exec")
        sys.settrace(self.trace_calls)
        try:
            exec(compiled, exec_globals)
        finally:
            sys.settrace(None)

        return self.steps
