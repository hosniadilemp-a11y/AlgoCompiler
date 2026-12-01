"""Arena badge definitions and idempotent awarding via AlgoCompiler's UserBadge model."""

from typing import Dict, List

from web.models import UserBadge, db

ARENA_BADGE_DEFINITIONS: Dict[str, Dict] = {
    "arena_first_bot": {
        "name": "Constructeur de Bot",
        "desc": "A compilé avec succès son premier bot Territory Arena",
        "icon": "fas fa-robot",
        "category": "arena",
        "title": "🤖 Constructeur de Bot",
        "xp": 15,
        "difficulty": "Easy",
    },
    "arena_qualified": {
        "name": "Gladiateur Qualifié",
        "desc": "A remporté la qualification en 5 matchs contre les bots basiques aléatoires",
        "icon": "fas fa-shield-alt",
        "category": "arena",
        "title": "⚔️ Gladiateur Qualifié",
        "xp": 30,
        "difficulty": "Medium",
    },
    "arena_podium": {
        "name": "Podium d'Arène",
        "desc": "A terminé dans le Top 3 d'un tournoi officiel Territory Arena",
        "icon": "fas fa-medal",
        "category": "arena",
        "title": "🥉 Podium d'Arène",
        "xp": 40,
        "difficulty": "Medium",
    },
    "arena_champion": {
        "name": "Champion d'Arène",
        "desc": "A remporté la 1ère place d'un tournoi officiel Territory Arena",
        "icon": "fas fa-crown",
        "category": "arena",
        "title": "👑 Champion d'Arène",
        "xp": 60,
        "difficulty": "Hard",
    },
    "arena_slayer_super_hard": {
        "name": "Briseur d'IA",
        "desc": "A remporté un tournoi officiel en difficulté Super Difficile (Claude)",
        "icon": "fas fa-dragon",
        "category": "arena",
        "title": "🐉 Briseur d'IA",
        "xp": 80,
        "difficulty": "Hard",
    },
}


def award_arena_badge(user_id: int, badge_id: str) -> bool:
    """Idempotently award an Arena badge to a user without touching academic grades."""
    if not user_id or badge_id not in ARENA_BADGE_DEFINITIONS:
        return False
    existing = UserBadge.query.filter_by(user_id=user_id, badge_id=badge_id).first()
    if existing:
        return False
    db.session.add(UserBadge(user_id=user_id, badge_id=badge_id, seen=False))
    db.session.commit()
    return True


def award_tournament_badges(standings: List[Dict], difficulty_tier: str) -> None:
    """Award podium, champion, and super-hard slayer badges to top student finishers."""
    student_rows = [r for r in standings if r.get("user_id")]
    for idx, row in enumerate(student_rows[:3]):
        uid = row["user_id"]
        rank = row.get("final_rank", idx + 1)
        if rank <= 3:
            award_arena_badge(uid, "arena_podium")
        if rank == 1:
            award_arena_badge(uid, "arena_champion")
            if difficulty_tier == "super_hard":
                award_arena_badge(uid, "arena_slayer_super_hard")
