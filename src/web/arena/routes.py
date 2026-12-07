"""Flask Blueprint for Territory Arena (/arena and /arena/api/*)."""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import functools
import gzip
import json
import threading
import time
from typing import Any, Dict, List, Optional

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user
from sqlalchemy.orm import defer, joinedload

from web.arena.ai_roster import seed_default_ai_roster
from web.arena.badges import award_arena_badge
from web.arena.compiler_bridge import STARTER_BOT_TEMPLATE, compile_bot_safe, compute_code_hash
from web.arena.config import (
    ADMIN_MAX_GRID_SIZE,
    ADMIN_MAX_TURNS,
    DEFAULT_COLS,
    DEFAULT_MAX_TURNS,
    DEFAULT_ROWS,
    DEFAULT_WALL_DENSITY,
    DIFFICULTY_LABELS,
    DIFFICULTY_TIERS,
    MAX_BOTS_PER_STUDENT,
    MAX_WALL_DENSITY,
    MIN_GRID_SIZE,
    MIN_TURNS,
    PRACTICE_MAX_PER_WINDOW,
    PRACTICE_MIN_INTERVAL_SECONDS,
    PRACTICE_WINDOW_SECONDS,
    SHAPE_LABELS,
    STUDENT_MAX_GRID_SIZE,
    STUDENT_MAX_TURNS,
    VALID_SHAPES,
)
from web.arena.engine import (
    build_participant_spec_from_model,
    run_match_sandboxed,
    run_qualification_for_bot,
)
from web.arena.shapes import build_shaped_grid, normalize_grid_config
from web.arena.tournament import TournamentSession, get_active_session, register_active_session
from web.models import ArenaBot, ArenaStudentMatch, ArenaTournament, ArenaTournamentMatch, User, db

arena_bp = Blueprint("arena", __name__, url_prefix="/arena")

_RATE_LOCK = threading.Lock()
_PRACTICE_TIMESTAMPS: Dict[int, deque] = {}
_STUDY_YEARS_CACHE: Dict[str, Any] = {"expires_at": 0.0, "years": []}


def _get_study_years_cached() -> List[str]:
    now = time.monotonic()
    if _STUDY_YEARS_CACHE["expires_at"] > now and _STUDY_YEARS_CACHE["years"]:
        return list(_STUDY_YEARS_CACHE["years"])
    years_rows = db.session.query(User.study_year).distinct().all()
    years = sorted({str(r[0]).strip() for r in years_rows if r[0] and str(r[0]).strip()}, reverse=True)
    _STUDY_YEARS_CACHE["years"] = years
    _STUDY_YEARS_CACHE["expires_at"] = now + 120.0
    return list(years)


def _get_locked_bot_ids() -> set:
    active = (
        ArenaTournament.query.options(defer(ArenaTournament.summary_json), defer(ArenaTournament.standings_json))
        .filter(ArenaTournament.status.in_(("locked", "running")))
        .all()
    )
    locked = set()
    for t in active:
        try:
            locked.update(json.loads(t.selected_student_bot_ids_json or "[]"))
            locked.update(json.loads(t.selected_ai_bot_ids_json or "[]"))
        except Exception:
            pass
    return locked


def _is_arena_admin() -> bool:
    if current_user.is_authenticated:
        return bool(getattr(current_user, "is_admin", False))
    return bool(session.get("admin_logged_in"))


def _viewer_user_id() -> Optional[int]:
    if current_user.is_authenticated:
        return int(current_user.id)
    if session.get("admin_user_id"):
        return int(session["admin_user_id"])
    return None


def _arena_auth_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated and not session.get("admin_logged_in"):
            if request.path.startswith("/arena/api/") or request.is_json:
                return jsonify({"success": False, "error": "Connexion requise."}), 401
            return redirect(url_for("auth.login"))
        return fn(*args, **kwargs)

    return wrapper


def _arena_admin_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if not _is_arena_admin():
            return jsonify({"success": False, "error": "Accès réservé aux administrateurs."}), 403
        return fn(*args, **kwargs)

    return wrapper


def _check_practice_rate_limit(user_id: Optional[int]) -> Optional[str]:
    if _is_arena_admin() or user_id is None:
        return None
    now = time.monotonic()
    with _RATE_LOCK:
        dq = _PRACTICE_TIMESTAMPS.setdefault(user_id, deque())
        while dq and (now - dq[0]) > PRACTICE_WINDOW_SECONDS:
            dq.popleft()
        if dq and (now - dq[-1]) < PRACTICE_MIN_INTERVAL_SECONDS:
            return "Veuillez patienter 2 secondes entre deux matchs d'entraînement."
        if len(dq) >= PRACTICE_MAX_PER_WINDOW:
            return "Limite de matchs d'entraînement atteinte pour cette fenêtre (10 min)."
        dq.append(now)
    return None


def _is_bot_locked_in_tournament(bot_id: int) -> bool:
    active = ArenaTournament.query.filter(ArenaTournament.status.in_(("locked", "running"))).all()
    for t in active:
        try:
            st_ids = json.loads(t.selected_student_bot_ids_json or "[]")
            ai_ids = json.loads(t.selected_ai_bot_ids_json or "[]")
        except Exception:
            st_ids, ai_ids = [], []
        if bot_id in st_ids or bot_id in ai_ids:
            return True
    return False


def _serialize_bot(
    bot: ArenaBot,
    viewer_id: Optional[int],
    is_admin: bool,
    locked_bot_ids: Optional[set] = None,
) -> Dict[str, Any]:
    """Serialize bot with strict source-code privacy: never expose another student's code."""
    can_view_code = bool(
        is_admin or (bot.user_id is not None and viewer_id is not None and bot.user_id == viewer_id)
    )
    try:
        compile_errors = json.loads(bot.compile_errors_json or "[]")
    except Exception:
        compile_errors = []
    try:
        qual_summary = json.loads(bot.qualification_summary_json) if bot.qualification_summary_json else None
    except Exception:
        qual_summary = None

    owner_name = bot.owner.name if bot.owner else ("IA Système" if bot.is_benchmark else "Inconnu")
    owner_year = bot.owner.study_year if bot.owner else None
    is_locked = (bot.id in locked_bot_ids) if locked_bot_ids is not None else _is_bot_locked_in_tournament(bot.id)

    data: Dict[str, Any] = {
        "id": bot.id,
        "user_id": bot.user_id,
        "owner_name": owner_name,
        "owner_study_year": owner_year,
        "name": bot.name,
        "strategy_note": bot.strategy_note or "",
        "is_official": bool(bot.is_official),
        "is_benchmark": bool(bot.is_benchmark),
        "difficulty_tier": bot.difficulty_tier,
        "engine_kind": bot.engine_kind,
        "builtin_key": bot.builtin_key,
        "compiled_ok": bool(bot.compiled_ok),
        "is_qualified": bot.effectively_qualified,
        "qualification_stale": bool(
            bot.is_qualified and bot.qualified_code_hash and bot.qualified_code_hash != bot.code_hash
        ),
        "qualification_summary": qual_summary,
        "locked_in_tournament": is_locked,
        "updated_at": bot.updated_at.isoformat() if bot.updated_at else None,
    }
    if can_view_code:
        data["source_code"] = bot.source_code or ""
        data["compile_errors"] = compile_errors
    return data


def _serialize_tournament(t: ArenaTournament, include_details: bool = False) -> Dict[str, Any]:
    try:
        standings = json.loads(t.standings_json or "[]")
    except Exception:
        standings = []
    try:
        ai_ids = json.loads(t.selected_ai_bot_ids_json or "[]")
        st_ids = json.loads(t.selected_student_bot_ids_json or "[]")
    except Exception:
        ai_ids, st_ids = [], []

    payload: Dict[str, Any] = {
        "id": t.id,
        "title": t.title,
        "status": t.status,
        "study_year_filter": t.study_year_filter,
        "difficulty_tier": t.difficulty_tier,
        "difficulty_label": DIFFICULTY_LABELS.get(t.difficulty_tier, t.difficulty_tier),
        "selected_ai_bot_ids": ai_ids,
        "selected_student_bot_ids": st_ids,
        "rows": t.rows,
        "cols": t.cols,
        "grid_shape": t.grid_shape,
        "shape_label": SHAPE_LABELS.get(t.grid_shape, t.grid_shape),
        "max_turns": t.max_turns,
        "wall_density": t.wall_density,
        "seed": t.seed,
        "execution_mode": t.execution_mode,
        "standings": standings,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "started_at": t.started_at.isoformat() if t.started_at else None,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
    }
    if include_details:
        try:
            summary = json.loads(t.summary_json or "{}")
        except Exception:
            summary = {}
        payload["stage1_battles"] = summary.get("stage1_battles", [])
        payload["stage2_battles"] = summary.get("stage2_battles", [])
        payload["match_count"] = len(t.matches)
    return payload


# ── Main Page ─────────────────────────────────────────────────────────────────

@arena_bp.route("/", methods=["GET"])
@_arena_auth_required
def arena_page():
    seed_default_ai_roster()
    return render_template(
        "arena.html",
        is_arena_admin=_is_arena_admin(),
        max_bots_per_student=MAX_BOTS_PER_STUDENT,
    )


# ── Bootstrap & Read Endpoints ────────────────────────────────────────────────

@arena_bp.route("/api/bootstrap", methods=["GET"])
@_arena_auth_required
def api_bootstrap():
    seed_default_ai_roster()
    viewer_id = _viewer_user_id()
    is_admin = _is_arena_admin()
    locked_ids = _get_locked_bot_ids()

    my_bots = []
    if viewer_id is not None:
        my_bots = [
            _serialize_bot(b, viewer_id, is_admin, locked_bot_ids=locked_ids)
            for b in ArenaBot.query.options(joinedload(ArenaBot.owner))
            .filter_by(user_id=viewer_id, is_benchmark=False)
            .order_by(ArenaBot.is_official.desc(), ArenaBot.id.asc())
            .all()
        ]

    classmate_query = (
        ArenaBot.query.options(joinedload(ArenaBot.owner))
        .filter_by(is_benchmark=False, is_official=True, compiled_ok=True)
    )
    if viewer_id is not None:
        classmate_query = classmate_query.filter(ArenaBot.user_id != viewer_id)
    classmate_bots = [
        _serialize_bot(b, viewer_id, is_admin, locked_bot_ids=locked_ids)
        for b in classmate_query.order_by(ArenaBot.updated_at.desc()).all()
    ]

    all_official_bots = []
    if is_admin:
        all_official_bots = [
            _serialize_bot(b, viewer_id, True, locked_bot_ids=locked_ids)
            for b in ArenaBot.query.options(joinedload(ArenaBot.owner))
            .filter_by(is_benchmark=False, is_official=True)
            .order_by(ArenaBot.updated_at.desc())
            .all()
        ]

    ai_bots = (
        ArenaBot.query.filter_by(is_benchmark=True)
        .order_by(ArenaBot.difficulty_tier.asc(), ArenaBot.id.asc())
        .all()
    )
    ai_by_tier: Dict[str, List[Dict[str, Any]]] = {t: [] for t in DIFFICULTY_TIERS}
    for b in ai_bots:
        tier = b.difficulty_tier if b.difficulty_tier in ai_by_tier else "basic"
        ai_by_tier[tier].append(_serialize_bot(b, viewer_id, is_admin, locked_bot_ids=locked_ids))

    tournaments = [
        _serialize_tournament(t, include_details=False)
        for t in ArenaTournament.query.options(defer(ArenaTournament.summary_json))
        .order_by(ArenaTournament.id.desc())
        .limit(30)
        .all()
    ]

    study_years = _get_study_years_cached()

    return jsonify({
        "success": True,
        "viewer": {
            "user_id": viewer_id,
            "name": current_user.name if current_user.is_authenticated else session.get("admin_user_name", "Admin"),
            "is_admin": is_admin,
        },
        "limits": {
            "max_bots_per_student": MAX_BOTS_PER_STUDENT,
            "min_grid": MIN_GRID_SIZE,
            "max_grid": ADMIN_MAX_GRID_SIZE if is_admin else STUDENT_MAX_GRID_SIZE,
            "min_turns": MIN_TURNS,
            "max_turns": ADMIN_MAX_TURNS if is_admin else STUDENT_MAX_TURNS,
            "max_wall_density": MAX_WALL_DENSITY,
            "default_rows": DEFAULT_ROWS,
            "default_cols": DEFAULT_COLS,
            "default_turns": DEFAULT_MAX_TURNS,
            "default_walls": DEFAULT_WALL_DENSITY,
        },
        "shapes": [{"id": s, "label": SHAPE_LABELS[s]} for s in VALID_SHAPES],
        "difficulty_tiers": [{"id": t, "label": DIFFICULTY_LABELS[t]} for t in DIFFICULTY_TIERS],
        "starter_template": STARTER_BOT_TEMPLATE,
        "my_bots": my_bots,
        "classmate_bots": classmate_bots,
        "all_official_bots": all_official_bots,
        "ai_roster": ai_by_tier,
        "tournaments": tournaments,
        "study_years": study_years,
    })


# ── Student Bot Studio CRUD ───────────────────────────────────────────────────

@arena_bp.route("/api/bots/compile", methods=["POST"])
@_arena_auth_required
def api_compile_preview():
    payload = request.get_json(silent=True) or {}
    source_code = str(payload.get("source_code") or "")
    name = str(payload.get("name") or "Aperçu")[:100]
    res = compile_bot_safe(source_code, name=name)
    return jsonify({
        "success": True,
        "compiled_ok": res.success,
        "errors": res.errors,
    })


@arena_bp.route("/api/bots", methods=["POST"])
@_arena_auth_required
def api_create_bot():
    viewer_id = _viewer_user_id()
    if viewer_id is None:
        return jsonify({"success": False, "error": "Compte utilisateur requis pour créer un bot personnel."}), 400

    existing_count = ArenaBot.query.filter_by(user_id=viewer_id, is_benchmark=False).count()
    if existing_count >= MAX_BOTS_PER_STUDENT:
        return jsonify({
            "success": False,
            "error": f"Vous ne pouvez pas dépasser {MAX_BOTS_PER_STUDENT} bots personnels.",
        }), 400

    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name") or "").strip()[:100]
    strategy_note = str(payload.get("strategy_note") or "").strip()[:255]
    source_code = str(payload.get("source_code") or STARTER_BOT_TEMPLATE)
    if not name:
        return jsonify({"success": False, "error": "Veuillez indiquer un nom pour votre bot."}), 400

    compiled = compile_bot_safe(source_code, name=name)
    code_hash = compute_code_hash(source_code)

    bot = ArenaBot(
        user_id=viewer_id,
        name=name,
        strategy_note=strategy_note,
        source_code=source_code,
        code_hash=code_hash,
        is_official=(existing_count == 0),
        is_benchmark=False,
        difficulty_tier=None,
        engine_kind="algo",
        compiled_ok=compiled.success,
        compile_errors_json=json.dumps(compiled.errors, ensure_ascii=False),
        is_qualified=False,
        qualified_code_hash=None,
    )
    db.session.add(bot)
    db.session.commit()

    if compiled.success:
        award_arena_badge(viewer_id, "arena_first_bot")

    return jsonify({
        "success": True,
        "bot": _serialize_bot(bot, viewer_id, _is_arena_admin()),
    }), 201


@arena_bp.route("/api/bots/<int:bot_id>", methods=["PUT"])
@_arena_auth_required
def api_update_bot(bot_id: int):
    viewer_id = _viewer_user_id()
    is_admin = _is_arena_admin()
    bot = db.session.get(ArenaBot, bot_id)
    if bot is None or bot.is_benchmark:
        return jsonify({"success": False, "error": "Bot introuvable."}), 404
    if not is_admin and bot.user_id != viewer_id:
        return jsonify({"success": False, "error": "Accès interdit à ce bot."}), 403
    if _is_bot_locked_in_tournament(bot.id):
        return jsonify({
            "success": False,
            "error": "Ce bot est verrouillé dans un tournoi actif et ne peut pas être modifié.",
        }), 409

    payload = request.get_json(silent=True) or {}
    if "name" in payload:
        new_name = str(payload["name"]).strip()[:100]
        if new_name:
            bot.name = new_name
    if "strategy_note" in payload:
        bot.strategy_note = str(payload["strategy_note"]).strip()[:255]
    if "source_code" in payload:
        new_code = str(payload["source_code"] or "")
        new_hash = compute_code_hash(new_code)
        code_changed = new_hash != bot.code_hash
        bot.source_code = new_code
        bot.code_hash = new_hash
        compiled = compile_bot_safe(new_code, name=bot.name)
        bot.compiled_ok = compiled.success
        bot.compile_errors_json = json.dumps(compiled.errors, ensure_ascii=False)
        if code_changed:
            # Editing code automatically invalidates qualification until re-passed
            bot.is_qualified = False
            bot.qualified_code_hash = None
            bot.qualification_summary_json = None
        if compiled.success and bot.user_id:
            award_arena_badge(bot.user_id, "arena_first_bot")

    db.session.commit()
    return jsonify({
        "success": True,
        "bot": _serialize_bot(bot, viewer_id, is_admin),
    })


@arena_bp.route("/api/bots/<int:bot_id>", methods=["DELETE"])
@_arena_auth_required
def api_delete_bot(bot_id: int):
    viewer_id = _viewer_user_id()
    is_admin = _is_arena_admin()
    bot = db.session.get(ArenaBot, bot_id)
    if bot is None or bot.is_benchmark:
        return jsonify({"success": False, "error": "Bot introuvable."}), 404
    if not is_admin and bot.user_id != viewer_id:
        return jsonify({"success": False, "error": "Accès interdit à ce bot."}), 403
    if _is_bot_locked_in_tournament(bot.id):
        return jsonify({
            "success": False,
            "error": "Ce bot est verrouillé dans un tournoi actif et ne peut pas être supprimé.",
        }), 409

    owner_id = bot.user_id
    was_official = bot.is_official
    db.session.delete(bot)
    db.session.commit()

    if was_official and owner_id:
        replacement = (
            ArenaBot.query.filter_by(user_id=owner_id, is_benchmark=False)
            .order_by(ArenaBot.id.asc())
            .first()
        )
        if replacement:
            replacement.is_official = True
            db.session.commit()

    return jsonify({"success": True})


@arena_bp.route("/api/bots/<int:bot_id>/set-official", methods=["POST"])
@_arena_auth_required
def api_set_official_bot(bot_id: int):
    viewer_id = _viewer_user_id()
    is_admin = _is_arena_admin()
    bot = db.session.get(ArenaBot, bot_id)
    if bot is None or bot.is_benchmark:
        return jsonify({"success": False, "error": "Bot introuvable."}), 404
    if not is_admin and bot.user_id != viewer_id:
        return jsonify({"success": False, "error": "Accès interdit à ce bot."}), 403

    siblings = ArenaBot.query.filter_by(user_id=bot.user_id, is_benchmark=False).all()
    for s in siblings:
        if s.is_official and s.id != bot.id and _is_bot_locked_in_tournament(s.id):
            return jsonify({
                "success": False,
                "error": "Votre bot officiel actuel est verrouillé dans un tournoi en cours.",
            }), 409

    for s in siblings:
        s.is_official = (s.id == bot.id)
    db.session.commit()

    return jsonify({
        "success": True,
        "bot": _serialize_bot(bot, viewer_id, is_admin),
    })


# ── Qualification & Practice Matches ──────────────────────────────────────────

@arena_bp.route("/api/bots/<int:bot_id>/qualify", methods=["POST"])
@_arena_auth_required
def api_qualify_bot(bot_id: int):
    viewer_id = _viewer_user_id()
    is_admin = _is_arena_admin()

    rate_err = _check_practice_rate_limit(viewer_id)
    if rate_err:
        return jsonify({"success": False, "error": rate_err}), 429

    bot = db.session.get(ArenaBot, bot_id)
    if bot is None or bot.is_benchmark:
        return jsonify({"success": False, "error": "Bot introuvable."}), 404
    if not is_admin and bot.user_id != viewer_id:
        return jsonify({"success": False, "error": "Accès interdit à ce bot."}), 403
    if not bot.compiled_ok:
        return jsonify({
            "success": False,
            "error": "Corrigez les erreurs de compilation avant de passer la qualification.",
        }), 400

    payload = request.get_json(silent=True) or {}
    seed_base = payload.get("seed")

    try:
        spec = build_participant_spec_from_model(bot)
        result = run_qualification_for_bot(spec, seed_base=seed_base)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    summary_only = {k: v for k, v in result.items() if k != "matches"}
    bot.is_qualified = bool(result["passed"])
    bot.qualified_code_hash = bot.code_hash if result["passed"] else None
    bot.qualification_summary_json = json.dumps(summary_only, ensure_ascii=False)

    # Record all 5 qualification matches in student match history
    if bot.user_id:
        for m_payload in result.get("matches") or []:
            _record_student_match(
                user_id=bot.user_id,
                bot=bot,
                match_type="qualification",
                match_payload=m_payload,
                passed=bool(result["passed"]),
            )
    db.session.commit()

    if result["passed"] and bot.user_id:
        award_arena_badge(bot.user_id, "arena_qualified")

    return jsonify({
        "success": True,
        "qualification": result,
        "bot": _serialize_bot(bot, viewer_id, is_admin),
    })


def _record_student_match(
    user_id: int,
    bot: Optional[ArenaBot],
    match_type: str,
    match_payload: Dict[str, Any],
    passed: Optional[bool] = None,
    bot_id_override: Optional[int] = None,
    bot_name_override: Optional[str] = None,
) -> None:
    """Persist a student's practice or qualification match result + gzip replay (pruned to latest 30)."""
    if not user_id or not match_payload:
        return
    resolved_bot_id = bot_id_override if bot_id_override is not None else (bot.id if bot is not None else None)
    resolved_bot_name = bot_name_override if bot_name_override is not None else (bot.name if bot is not None else None)
    bot_key = f"bot_{resolved_bot_id}" if resolved_bot_id is not None else None
    standings = match_payload.get("standings") or []
    st_row = next((s for s in standings if bot_key and s.get("key") == bot_key), None)
    if st_row is None and standings:
        st_row = standings[0]
    if st_row is None:
        return

    opp_rows = [s for s in standings if s.get("key") != st_row.get("key")]
    opp_names = [s.get("name", "") for s in opp_rows]
    best_opp = max((int(s.get("cells", 0)) for s in opp_rows), default=0)

    compressed = gzip.compress(json.dumps(match_payload, ensure_ascii=False).encode("utf-8"), compresslevel=1)
    row = ArenaStudentMatch(
        user_id=user_id,
        bot_id=resolved_bot_id,
        bot_name=resolved_bot_name or st_row.get("name", ""),
        match_type=match_type,
        match_uid=match_payload["match_id"],
        title=match_payload.get("title") or "Match d'Arène",
        grid_shape=match_payload.get("grid_shape") or "square",
        rows=int(match_payload.get("rows") or 20),
        cols=int(match_payload.get("cols") or 20),
        wall_density=float(match_payload.get("wall_density") or 0.0),
        turns_played=int(match_payload.get("turns_played") or 0),
        opponents_json=json.dumps(opp_names, ensure_ascii=False),
        student_rank=int(st_row.get("rank") or 1),
        student_cells=int(st_row.get("cells") or 0),
        student_pct=float(st_row.get("pct") or 0.0),
        best_opp_cells=best_opp,
        errors=int(st_row.get("errors") or 0),
        timeouts=int(st_row.get("timeouts") or 0),
        passed=passed,
        replay_gzip=compressed,
    )
    db.session.add(row)
    db.session.flush()

    # Keep replay_gzip only on the latest 30 rows per user (ID-only query avoids fetching blobs)
    old_ids = [
        r[0]
        for r in db.session.query(ArenaStudentMatch.id)
        .filter_by(user_id=user_id)
        .filter(ArenaStudentMatch.replay_gzip.isnot(None))
        .order_by(ArenaStudentMatch.id.desc())
        .offset(30)
        .all()
    ]
    if old_ids:
        db.session.query(ArenaStudentMatch).filter(
            ArenaStudentMatch.id.in_(old_ids)
        ).update({ArenaStudentMatch.replay_gzip: None}, synchronize_session=False)


def _record_practice_match_async(
    app_obj: Any,
    user_id: int,
    bot_id: Optional[int],
    bot_name: Optional[str],
    match_payload: Dict[str, Any],
) -> None:
    """Persist a practice match off the request thread so replay playback starts immediately."""
    def _worker() -> None:
        with app_obj.app_context():
            try:
                _record_student_match(
                    user_id=user_id,
                    bot=None,
                    match_type="practice",
                    match_payload=match_payload,
                    passed=None,
                    bot_id_override=bot_id,
                    bot_name_override=bot_name,
                )
                db.session.commit()
            except Exception as exc:
                db.session.rollback()
                current_app.logger.warning("Async practice match save failed: %s", exc)

    t = threading.Thread(target=_worker, daemon=True)
    t.start()


@arena_bp.route("/api/grid-preview", methods=["POST"])
@_arena_auth_required
def api_grid_preview():
    is_admin = _is_arena_admin()
    payload = request.get_json(silent=True) or {}
    shape, rows, cols, _max_turns, wall_density = normalize_grid_config(
        shape=payload.get("grid_shape", "square"),
        rows=payload.get("rows", DEFAULT_ROWS),
        cols=payload.get("cols", DEFAULT_COLS),
        max_turns=payload.get("max_turns", DEFAULT_MAX_TURNS),
        wall_density=payload.get("wall_density", DEFAULT_WALL_DENSITY),
        is_admin=is_admin,
    )
    seed = int(payload.get("seed") or 2026)
    player_count = max(2, min(4, int(payload.get("player_count") or 4)))
    grid, mask, spawns = build_shaped_grid(
        rows=rows,
        cols=cols,
        shape=shape,
        wall_density=wall_density,
        seed=seed,
        player_count=player_count,
    )
    playable_cells = sum(mask[r][c] for r in range(rows) for c in range(cols))
    interior_walls = sum(1 for r in range(rows) for c in range(cols) if mask[r][c] == 1 and grid[r][c] == -1)
    return jsonify({
        "success": True,
        "grid_shape": shape,
        "shape_label": SHAPE_LABELS.get(shape, shape),
        "rows": rows,
        "cols": cols,
        "wall_density": wall_density,
        "grid": grid,
        "shape_mask": mask,
        "spawns": [[sr, sc] for sr, sc in spawns],
        "playable_cells": playable_cells - interior_walls,
        "wall_count": interior_walls,
    })


@arena_bp.route("/api/practice/match", methods=["POST"])
@_arena_auth_required
def api_practice_match():
    viewer_id = _viewer_user_id()
    is_admin = _is_arena_admin()

    rate_err = _check_practice_rate_limit(viewer_id)
    if rate_err:
        return jsonify({"success": False, "error": rate_err}), 429

    payload = request.get_json(silent=True) or {}
    bot_ids = payload.get("bot_ids") or []
    if not isinstance(bot_ids, list) or not (2 <= len(bot_ids) <= 4):
        return jsonify({"success": False, "error": "Sélectionnez entre 2 et 4 participants."}), 400

    int_ids = [int(raw_id) for raw_id in bot_ids]
    bots_by_id = {
        b.id: b
        for b in ArenaBot.query.filter(ArenaBot.id.in_(set(int_ids))).all()
    }

    ordered_bots: List[Dict[str, Any]] = []
    my_bot_id: Optional[int] = None
    my_bot_name: Optional[str] = None
    for bid in int_ids:
        bot = bots_by_id.get(bid)
        if bot is None:
            return jsonify({"success": False, "error": f"Bot introuvable: {bid}"}), 404
        # Students may practice with their own bots, Basic heuristics, or classmates' Official bots
        if not is_admin:
            if bot.is_benchmark:
                if bot.difficulty_tier != "basic":
                    return jsonify({
                        "success": False,
                        "error": "En entraînement, seuls les bots basiques et les bots officiels des camarades sont accessibles.",
                    }), 403
            elif bot.user_id != viewer_id and not bot.is_official:
                return jsonify({"success": False, "error": "Ce bot privé n'est pas disponible."}), 403
        if not bot.compiled_ok:
            return jsonify({"success": False, "error": f"Le bot '{bot.name}' ne compile pas."}), 400
        if viewer_id is not None and bot.user_id == viewer_id and my_bot_id is None:
            my_bot_id = bot.id
            my_bot_name = bot.name
        ordered_bots.append({
            "id": bot.id,
            "user_id": bot.user_id,
            "name": bot.name,
            "is_benchmark": bool(bot.is_benchmark),
            "difficulty_tier": bot.difficulty_tier,
            "engine_kind": bot.engine_kind,
            "builtin_key": bot.builtin_key,
            "source_code": bot.source_code or "",
        })

    def _compile_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
        if entry["engine_kind"] == "python_builtin":
            return {
                "key": f"bot_{entry['id']}",
                "bot_id": entry["id"],
                "user_id": entry["user_id"],
                "name": entry["name"],
                "kind": "benchmark",
                "subtitle": f"IA · {entry['difficulty_tier'] or 'basic'}",
                "engine_kind": "python_builtin",
                "builtin_key": entry["builtin_key"],
            }
        compiled = compile_bot_safe(entry["source_code"], name=entry["name"])
        if not compiled.success:
            raise ValueError(f"Le bot '{entry['name']}' contient des erreurs de compilation.")
        return {
            "key": f"bot_{entry['id']}",
            "bot_id": entry["id"],
            "user_id": entry["user_id"],
            "name": entry["name"],
            "kind": "benchmark" if entry["is_benchmark"] else "student",
            "subtitle": f"IA · {entry['difficulty_tier']}" if entry["is_benchmark"] else "Bot Étudiant (.algo)",
            "engine_kind": "algo",
            "python_code": compiled.python_code,
        }

    algo_count = sum(1 for e in ordered_bots if e["engine_kind"] != "python_builtin")
    try:
        if algo_count > 1:
            with ThreadPoolExecutor(max_workers=algo_count) as pool:
                participants = list(pool.map(_compile_entry, ordered_bots))
        else:
            participants = [_compile_entry(e) for e in ordered_bots]
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    shape, rows, cols, max_turns, wall_density = normalize_grid_config(
        shape=payload.get("grid_shape", "square"),
        rows=payload.get("rows", DEFAULT_ROWS),
        cols=payload.get("cols", DEFAULT_COLS),
        max_turns=payload.get("max_turns", DEFAULT_MAX_TURNS),
        wall_density=payload.get("wall_density", DEFAULT_WALL_DENSITY),
        is_admin=is_admin,
    )
    seed = int(payload.get("seed") or int(time.time() * 1000) % 100000)

    try:
        replay = run_match_sandboxed(
            participants=participants,
            rows=rows,
            cols=cols,
            grid_shape=shape,
            max_turns=max_turns,
            wall_density=wall_density,
            seed=seed,
            stage="practice",
            title=f"Entraînement · {SHAPE_LABELS.get(shape, shape)} {rows}×{cols}",
            is_admin=is_admin,
        )
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    # Persist practice match asynchronously so the browser begins playback immediately
    if viewer_id is not None:
        _record_practice_match_async(
            app_obj=current_app._get_current_object(),
            user_id=viewer_id,
            bot_id=my_bot_id,
            bot_name=my_bot_name,
            match_payload=replay,
        )

    return jsonify({"success": True, "replay": replay})


@arena_bp.route("/api/my-matches", methods=["GET"])
@_arena_auth_required
def api_my_matches():
    viewer_id = _viewer_user_id()
    if viewer_id is None:
        return jsonify({"success": True, "matches": []})

    match_type_filter = (request.args.get("match_type") or "all").strip().lower()
    items: List[Dict[str, Any]] = []

    # 1. Practice & Qualification matches (never download replay_gzip blobs on list view!)
    if match_type_filter in ("all", "practice", "qualification"):
        q = db.session.query(
            ArenaStudentMatch.match_uid,
            ArenaStudentMatch.match_type,
            ArenaStudentMatch.title,
            ArenaStudentMatch.bot_name,
            ArenaStudentMatch.grid_shape,
            ArenaStudentMatch.rows,
            ArenaStudentMatch.cols,
            ArenaStudentMatch.wall_density,
            ArenaStudentMatch.turns_played,
            ArenaStudentMatch.opponents_json,
            ArenaStudentMatch.student_rank,
            ArenaStudentMatch.student_cells,
            ArenaStudentMatch.student_pct,
            ArenaStudentMatch.best_opp_cells,
            ArenaStudentMatch.errors,
            ArenaStudentMatch.timeouts,
            ArenaStudentMatch.passed,
            ArenaStudentMatch.replay_gzip.isnot(None).label("has_replay"),
            ArenaStudentMatch.created_at,
        ).filter(ArenaStudentMatch.user_id == viewer_id)
        if match_type_filter in ("practice", "qualification"):
            q = q.filter(ArenaStudentMatch.match_type == match_type_filter)
        for m in q.order_by(ArenaStudentMatch.created_at.desc(), ArenaStudentMatch.id.desc()).limit(100).all():
            try:
                opps = json.loads(m.opponents_json or "[]")
            except Exception:
                opps = []
            items.append({
                "match_uid": m.match_uid,
                "match_type": m.match_type,
                "title": m.title,
                "bot_name": m.bot_name,
                "grid_shape": m.grid_shape,
                "shape_label": SHAPE_LABELS.get(m.grid_shape, m.grid_shape),
                "rows": m.rows,
                "cols": m.cols,
                "wall_density": m.wall_density,
                "turns_played": m.turns_played,
                "opponents": opps,
                "rank": m.student_rank,
                "cells": m.student_cells,
                "pct": m.student_pct,
                "best_opp_cells": m.best_opp_cells,
                "errors": m.errors,
                "timeouts": m.timeouts,
                "passed": m.passed,
                "has_replay": bool(m.has_replay),
                "created_at": m.created_at.isoformat() if m.created_at else "",
            })

    # 2. Official Tournament matches (defer replay_gzip + eager load tournament metadata)
    if match_type_filter in ("all", "tournament"):
        my_bot_keys = {
            f"bot_{b.id}": b.name
            for b in db.session.query(ArenaBot.id, ArenaBot.name)
            .filter_by(user_id=viewer_id, is_benchmark=False)
            .all()
        }
        if my_bot_keys:
            t_matches = (
                db.session.query(
                    ArenaTournamentMatch.match_uid,
                    ArenaTournamentMatch.title,
                    ArenaTournamentMatch.standings_json,
                    ArenaTournamentMatch.replay_gzip.isnot(None).label("has_replay"),
                    ArenaTournamentMatch.created_at,
                    ArenaTournament.grid_shape,
                    ArenaTournament.rows,
                    ArenaTournament.cols,
                    ArenaTournament.wall_density,
                    ArenaTournament.max_turns,
                )
                .join(ArenaTournament, ArenaTournamentMatch.tournament_id == ArenaTournament.id)
                .order_by(ArenaTournamentMatch.created_at.desc(), ArenaTournamentMatch.id.desc())
                .limit(200)
                .all()
            )
            for tm in t_matches:
                try:
                    standings = json.loads(tm.standings_json or "[]")
                except Exception:
                    continue
                st_row = next((s for s in standings if s.get("key") in my_bot_keys), None)
                if not st_row:
                    continue
                opp_rows = [s for s in standings if s.get("key") != st_row.get("key")]
                items.append({
                    "match_uid": tm.match_uid,
                    "match_type": "tournament",
                    "title": tm.title,
                    "bot_name": st_row.get("name") or my_bot_keys.get(st_row.get("key"), ""),
                    "grid_shape": tm.grid_shape or "square",
                    "shape_label": SHAPE_LABELS.get(tm.grid_shape, tm.grid_shape) if tm.grid_shape else "Carré",
                    "rows": tm.rows or 20,
                    "cols": tm.cols or 20,
                    "wall_density": tm.wall_density if tm.wall_density is not None else 0.06,
                    "turns_played": tm.max_turns or 0,
                    "opponents": [s.get("name", "") for s in opp_rows],
                    "rank": int(st_row.get("rank") or 1),
                    "cells": int(st_row.get("cells") or 0),
                    "pct": float(st_row.get("pct") or 0.0),
                    "best_opp_cells": max((int(s.get("cells", 0)) for s in opp_rows), default=0),
                    "errors": int(st_row.get("errors") or 0),
                    "timeouts": int(st_row.get("timeouts") or 0),
                    "passed": None,
                    "has_replay": bool(tm.has_replay),
                    "created_at": tm.created_at.isoformat() if tm.created_at else "",
                })

    items.sort(key=lambda r: r.get("created_at") or "", reverse=True)
    return jsonify({"success": True, "matches": items[:120]})


# ── Tournaments, Replays & Leaderboard (Read) ─────────────────────────────────

@arena_bp.route("/api/tournaments", methods=["GET"])
@_arena_auth_required
def api_list_tournaments():
    items = [
        _serialize_tournament(t, include_details=False)
        for t in ArenaTournament.query.order_by(ArenaTournament.id.desc()).limit(50).all()
    ]
    return jsonify({"success": True, "tournaments": items})


@arena_bp.route("/api/tournaments/<int:tid>", methods=["GET"])
@_arena_auth_required
def api_get_tournament(tid: int):
    t = db.session.get(ArenaTournament, tid)
    if t is None:
        return jsonify({"success": False, "error": "Tournoi introuvable."}), 404
    data = _serialize_tournament(t, include_details=True)
    active = get_active_session(tid)
    if active is not None and active.status == "running":
        data["live"] = active.snapshot()
    return jsonify({"success": True, "tournament": data})


@arena_bp.route("/api/replays/<match_uid>", methods=["GET"])
@_arena_auth_required
def api_get_replay(match_uid: str):
    row = ArenaTournamentMatch.query.filter_by(match_uid=match_uid).first()
    if row is not None and row.replay_gzip:
        raw = gzip.decompress(row.replay_gzip).decode("utf-8")
        return jsonify({"success": True, "replay": json.loads(raw)})

    st_row = ArenaStudentMatch.query.filter_by(match_uid=match_uid).first()
    if st_row is not None and st_row.replay_gzip:
        if not _is_arena_admin() and st_row.user_id != _viewer_user_id():
            return jsonify({"success": False, "error": "Accès interdit à ce replay privé."}), 403
        raw = gzip.decompress(st_row.replay_gzip).decode("utf-8")
        return jsonify({"success": True, "replay": json.loads(raw)})

    return jsonify({"success": False, "error": "Replay introuvable."}), 404


@arena_bp.route("/api/leaderboard", methods=["GET"])
@_arena_auth_required
def api_arena_leaderboard():
    study_year = (request.args.get("study_year") or "").strip()
    users_query = User.query
    if study_year:
        users_query = users_query.filter_by(study_year=study_year)
    users_by_id = {u.id: u for u in users_query.all()}

    official_bots = ArenaBot.query.filter_by(is_benchmark=False, is_official=True).all()
    stats: Dict[int, Dict[str, Any]] = {}
    for b in official_bots:
        if b.user_id not in users_by_id:
            continue
        u = users_by_id[b.user_id]
        stats[u.id] = {
            "user_id": u.id,
            "name": u.name,
            "study_year": u.study_year,
            "bot_name": b.name,
            "is_qualified": b.effectively_qualified,
            "tournaments_played": 0,
            "championships": 0,
            "podiums": 0,
            "total_points": 0.0,
            "pct_sum": 0.0,
        }

    completed = ArenaTournament.query.filter_by(status="completed").all()
    for t in completed:
        try:
            standings = json.loads(t.standings_json or "[]")
        except Exception:
            standings = []
        for row in standings:
            uid = row.get("user_id")
            if uid not in stats:
                if uid in users_by_id:
                    u = users_by_id[uid]
                    stats[uid] = {
                        "user_id": u.id,
                        "name": u.name,
                        "study_year": u.study_year,
                        "bot_name": row.get("name", ""),
                        "is_qualified": False,
                        "tournaments_played": 0,
                        "championships": 0,
                        "podiums": 0,
                        "total_points": 0.0,
                        "pct_sum": 0.0,
                    }
                else:
                    continue
            acc = stats[uid]
            acc["tournaments_played"] += 1
            rank = int(row.get("final_rank") or 99)
            if rank == 1:
                acc["championships"] += 1
            if rank <= 3:
                acc["podiums"] += 1
            acc["total_points"] += float(row.get("points") or 0.0)
            acc["pct_sum"] += float(row.get("overall_pct") or 0.0)

    leaderboard = []
    for acc in stats.values():
        played = acc["tournaments_played"]
        leaderboard.append({
            "user_id": acc["user_id"],
            "name": acc["name"],
            "study_year": acc["study_year"],
            "bot_name": acc["bot_name"],
            "is_qualified": acc["is_qualified"],
            "tournaments_played": played,
            "championships": acc["championships"],
            "podiums": acc["podiums"],
            "total_points": round(acc["total_points"], 2),
            "avg_pct": round(acc["pct_sum"] / played, 1) if played else 0.0,
        })

    leaderboard.sort(
        key=lambda r: (
            -r["championships"],
            -r["podiums"],
            -r["total_points"],
            -r["avg_pct"],
            0 if r["is_qualified"] else 1,
            r["name"],
        )
    )
    for idx, row in enumerate(leaderboard):
        row["rank"] = idx + 1

    return jsonify({"success": True, "leaderboard": leaderboard})


# ── Admin Tournament Manager ──────────────────────────────────────────────────

@arena_bp.route("/api/admin/tournaments", methods=["POST"])
@_arena_admin_required
def api_admin_create_tournament():
    seed_default_ai_roster()
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title") or "").strip()[:200] or f"Tournoi Arène {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}"
    difficulty_tier = str(payload.get("difficulty_tier") or "medium").strip().lower()
    if difficulty_tier not in DIFFICULTY_TIERS:
        difficulty_tier = "medium"

    study_year_filter = (payload.get("study_year_filter") or "").strip() or None
    shape, rows, cols, max_turns, wall_density = normalize_grid_config(
        shape=payload.get("grid_shape", "square"),
        rows=payload.get("rows", DEFAULT_ROWS),
        cols=payload.get("cols", DEFAULT_COLS),
        max_turns=payload.get("max_turns", DEFAULT_MAX_TURNS),
        wall_density=payload.get("wall_density", DEFAULT_WALL_DENSITY),
        is_admin=True,
    )
    seed = int(payload.get("seed") or 2026)

    # Select AI bots for the chosen difficulty tier
    req_ai_ids = payload.get("selected_ai_bot_ids")
    if isinstance(req_ai_ids, list) and req_ai_ids:
        ai_bots = ArenaBot.query.filter(ArenaBot.id.in_([int(x) for x in req_ai_ids]), ArenaBot.is_benchmark.is_(True), ArenaBot.compiled_ok.is_(True)).all()
    else:
        ai_bots = (
            ArenaBot.query.filter_by(is_benchmark=True, difficulty_tier=difficulty_tier, compiled_ok=True)
            .order_by(ArenaBot.id.asc())
            .limit(3)
            .all()
        )

    # Select qualified Official student bots (or Admin-specified subset)
    req_st_ids = payload.get("selected_student_bot_ids")
    if isinstance(req_st_ids, list) and req_st_ids:
        st_bots = ArenaBot.query.filter(
            ArenaBot.id.in_([int(x) for x in req_st_ids]),
            ArenaBot.is_benchmark.is_(False),
            ArenaBot.compiled_ok.is_(True),
        ).all()
    else:
        q = ArenaBot.query.filter_by(is_benchmark=False, is_official=True, compiled_ok=True)
        if study_year_filter:
            q = q.join(User, ArenaBot.user_id == User.id).filter(User.study_year == study_year_filter)
        st_bots = [b for b in q.all() if b.effectively_qualified]

    t = ArenaTournament(
        title=title,
        created_by_user_id=_viewer_user_id(),
        status="draft",
        study_year_filter=study_year_filter,
        difficulty_tier=difficulty_tier,
        selected_ai_bot_ids_json=json.dumps([b.id for b in ai_bots]),
        selected_student_bot_ids_json=json.dumps([b.id for b in st_bots]),
        rows=rows,
        cols=cols,
        grid_shape=shape,
        max_turns=max_turns,
        wall_density=wall_density,
        seed=seed,
        execution_mode=str(payload.get("execution_mode") or "parallel"),
    )
    db.session.add(t)
    db.session.commit()

    return jsonify({"success": True, "tournament": _serialize_tournament(t, include_details=True)}), 201


@arena_bp.route("/api/admin/tournaments/<int:tid>/lock", methods=["POST"])
@_arena_admin_required
def api_admin_lock_tournament(tid: int):
    t = db.session.get(ArenaTournament, tid)
    if t is None:
        return jsonify({"success": False, "error": "Tournoi introuvable."}), 404
    if t.status not in ("draft", "locked"):
        return jsonify({"success": False, "error": "Ce tournoi ne peut plus être verrouillé."}), 400
    t.status = "locked"
    db.session.commit()
    return jsonify({"success": True, "tournament": _serialize_tournament(t, include_details=True)})


@arena_bp.route("/api/admin/tournaments/<int:tid>/start", methods=["POST"])
@_arena_admin_required
def api_admin_start_tournament(tid: int):
    t = db.session.get(ArenaTournament, tid)
    if t is None:
        return jsonify({"success": False, "error": "Tournoi introuvable."}), 404
    if t.status == "running":
        return jsonify({"success": False, "error": "Ce tournoi est déjà en cours."}), 409

    payload = request.get_json(silent=True) or {}
    mode = str(payload.get("mode") or t.execution_mode or "parallel").lower()
    if mode not in ("parallel", "sequential"):
        mode = "parallel"

    st_ids = json.loads(t.selected_student_bot_ids_json or "[]")
    ai_ids = json.loads(t.selected_ai_bot_ids_json or "[]")

    st_bots = ArenaBot.query.filter(ArenaBot.id.in_(st_ids)).all() if st_ids else []
    ai_bots = ArenaBot.query.filter(ArenaBot.id.in_(ai_ids)).all() if ai_ids else []
    if not st_bots:
        return jsonify({
            "success": False,
            "error": "Aucun bot étudiant qualifié sélectionné pour ce tournoi.",
        }), 400

    try:
        student_specs = [build_participant_spec_from_model(b) for b in st_bots]
        ai_specs = [build_participant_spec_from_model(b) for b in ai_bots]
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    # Clear previous matches if re-running a draft
    ArenaTournamentMatch.query.filter_by(tournament_id=t.id).delete()
    t.status = "running"
    t.execution_mode = mode
    t.started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    t.completed_at = None
    db.session.commit()

    flask_app = current_app._get_current_object()
    sess = TournamentSession(
        app=flask_app,
        tournament_id=t.id,
        student_specs=student_specs,
        ai_specs=ai_specs,
        difficulty_tier=t.difficulty_tier,
        rows=t.rows,
        cols=t.cols,
        grid_shape=t.grid_shape,
        max_turns=t.max_turns,
        wall_density=t.wall_density,
        seed=t.seed,
        mode=mode,
    )
    register_active_session(t.id, sess)
    sess.start()

    return jsonify({"success": True, "live": sess.snapshot()})


@arena_bp.route("/api/admin/tournaments/<int:tid>/status", methods=["GET"])
@_arena_admin_required
def api_admin_tournament_status(tid: int):
    sess = get_active_session(tid)
    if sess is not None:
        return jsonify({"success": True, "live": sess.snapshot()})
    t = db.session.get(ArenaTournament, tid)
    if t is None:
        return jsonify({"success": False, "error": "Tournoi introuvable."}), 404
    return jsonify({"success": True, "tournament": _serialize_tournament(t, include_details=True)})


@arena_bp.route("/api/admin/tournaments/<int:tid>/action", methods=["POST"])
@_arena_admin_required
def api_admin_tournament_action(tid: int):
    sess = get_active_session(tid)
    if sess is None:
        return jsonify({"success": False, "error": "Aucune session active pour ce tournoi."}), 404
    payload = request.get_json(silent=True) or {}
    action = str(payload.get("action") or "")
    if action not in ("next", "skip_battle", "finish_phase_parallel", "cancel"):
        return jsonify({"success": False, "error": f"Action invalide: {action}"}), 400
    sess.send_action(action)
    return jsonify({"success": True, "live": sess.snapshot()})


# ── Admin AI Benchmark Roster CRUD ────────────────────────────────────────────

@arena_bp.route("/api/admin/ai-bots", methods=["GET"])
@_arena_admin_required
def api_admin_list_ai_bots():
    seed_default_ai_roster()
    bots = ArenaBot.query.filter_by(is_benchmark=True).order_by(ArenaBot.difficulty_tier.asc(), ArenaBot.id.asc()).all()
    return jsonify({
        "success": True,
        "ai_bots": [_serialize_bot(b, _viewer_user_id(), True) for b in bots],
    })


@arena_bp.route("/api/admin/ai-bots", methods=["POST"])
@_arena_admin_required
def api_admin_create_ai_bot():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name") or "").strip()[:100]
    tier = str(payload.get("difficulty_tier") or "medium").strip().lower()
    strategy_note = str(payload.get("strategy_note") or "").strip()[:255]
    source_code = str(payload.get("source_code") or "")

    if not name:
        return jsonify({"success": False, "error": "Nom requis."}), 400
    if tier not in DIFFICULTY_TIERS:
        return jsonify({"success": False, "error": f"Niveau invalide: {tier}"}), 400

    compiled = compile_bot_safe(source_code, name=name)
    code_hash = compute_code_hash(source_code)
    bot = ArenaBot(
        user_id=None,
        name=name,
        strategy_note=strategy_note,
        source_code=source_code,
        code_hash=code_hash,
        is_official=False,
        is_benchmark=True,
        difficulty_tier=tier,
        engine_kind="algo",
        compiled_ok=compiled.success,
        compile_errors_json=json.dumps(compiled.errors, ensure_ascii=False),
        is_qualified=compiled.success,
        qualified_code_hash=code_hash if compiled.success else None,
    )
    db.session.add(bot)
    db.session.commit()
    return jsonify({"success": True, "bot": _serialize_bot(bot, _viewer_user_id(), True)}), 201


@arena_bp.route("/api/admin/ai-bots/<int:bot_id>", methods=["PUT"])
@_arena_admin_required
def api_admin_update_ai_bot(bot_id: int):
    bot = db.session.get(ArenaBot, bot_id)
    if bot is None or not bot.is_benchmark:
        return jsonify({"success": False, "error": "Bot IA introuvable."}), 404

    payload = request.get_json(silent=True) or {}
    if "name" in payload and str(payload["name"]).strip():
        bot.name = str(payload["name"]).strip()[:100]
    if "strategy_note" in payload:
        bot.strategy_note = str(payload["strategy_note"]).strip()[:255]
    if "difficulty_tier" in payload:
        tier = str(payload["difficulty_tier"]).strip().lower()
        if tier in DIFFICULTY_TIERS:
            bot.difficulty_tier = tier
    if "source_code" in payload and bot.engine_kind == "algo":
        code = str(payload["source_code"] or "")
        compiled = compile_bot_safe(code, name=bot.name)
        chash = compute_code_hash(code)
        bot.source_code = code
        bot.code_hash = chash
        bot.compiled_ok = compiled.success
        bot.compile_errors_json = json.dumps(compiled.errors, ensure_ascii=False)
        bot.is_qualified = compiled.success
        bot.qualified_code_hash = chash if compiled.success else None

    db.session.commit()
    return jsonify({"success": True, "bot": _serialize_bot(bot, _viewer_user_id(), True)})


@arena_bp.route("/api/admin/ai-bots/<int:bot_id>", methods=["DELETE"])
@_arena_admin_required
def api_admin_delete_ai_bot(bot_id: int):
    bot = db.session.get(ArenaBot, bot_id)
    if bot is None or not bot.is_benchmark:
        return jsonify({"success": False, "error": "Bot IA introuvable."}), 404
    if bot.engine_kind == "python_builtin":
        return jsonify({
            "success": False,
            "error": "Les heuristiques basiques intégrées ne peuvent pas être supprimées.",
        }), 400
    db.session.delete(bot)
    db.session.commit()
    return jsonify({"success": True})
