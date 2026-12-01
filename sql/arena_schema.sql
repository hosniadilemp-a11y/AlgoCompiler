-- ============================================================================
-- Territory Arena Schema for AlgoCompiler (PostgreSQL / Supabase idempotent)
-- ============================================================================

CREATE TABLE IF NOT EXISTS arena_bots (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    strategy_note VARCHAR(255) NULL DEFAULT '',
    source_code TEXT NULL,
    code_hash VARCHAR(64) NOT NULL DEFAULT '',
    is_official BOOLEAN NOT NULL DEFAULT FALSE,
    is_benchmark BOOLEAN NOT NULL DEFAULT FALSE,
    difficulty_tier VARCHAR(20) NULL,
    engine_kind VARCHAR(20) NOT NULL DEFAULT 'algo',
    builtin_key VARCHAR(50) NULL,
    compiled_ok BOOLEAN NOT NULL DEFAULT FALSE,
    compile_errors_json TEXT NULL,
    is_qualified BOOLEAN NOT NULL DEFAULT FALSE,
    qualified_code_hash VARCHAR(64) NULL,
    qualification_summary_json TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_arena_bots_user_id ON arena_bots(user_id);
CREATE INDEX IF NOT EXISTS ix_arena_bots_is_official ON arena_bots(is_official);
CREATE INDEX IF NOT EXISTS ix_arena_bots_is_benchmark ON arena_bots(is_benchmark);
CREATE INDEX IF NOT EXISTS ix_arena_bots_difficulty_tier ON arena_bots(difficulty_tier);

CREATE TABLE IF NOT EXISTS arena_tournaments (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    created_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    study_year_filter VARCHAR(50) NULL,
    difficulty_tier VARCHAR(20) NOT NULL DEFAULT 'medium',
    selected_ai_bot_ids_json TEXT NULL,
    selected_student_bot_ids_json TEXT NULL,
    rows INTEGER NOT NULL DEFAULT 20,
    cols INTEGER NOT NULL DEFAULT 20,
    grid_shape VARCHAR(20) NOT NULL DEFAULT 'square',
    max_turns INTEGER NOT NULL DEFAULT 120,
    wall_density DOUBLE PRECISION NOT NULL DEFAULT 0.06,
    seed INTEGER NOT NULL DEFAULT 2026,
    execution_mode VARCHAR(20) NOT NULL DEFAULT 'parallel',
    standings_json TEXT NULL,
    summary_json TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL
);

CREATE INDEX IF NOT EXISTS ix_arena_tournaments_status ON arena_tournaments(status);

CREATE TABLE IF NOT EXISTS arena_tournament_matches (
    id SERIAL PRIMARY KEY,
    tournament_id INTEGER NOT NULL REFERENCES arena_tournaments(id) ON DELETE CASCADE,
    match_uid VARCHAR(64) NOT NULL UNIQUE,
    stage VARCHAR(20) NOT NULL,
    battle_index INTEGER NOT NULL DEFAULT 0,
    iter_num INTEGER NOT NULL DEFAULT 1,
    title VARCHAR(200) NOT NULL,
    players_json TEXT NULL,
    standings_json TEXT NULL,
    replay_gzip BYTEA NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_arena_tournament_matches_tournament_id ON arena_tournament_matches(tournament_id);
CREATE INDEX IF NOT EXISTS ix_arena_tournament_matches_match_uid ON arena_tournament_matches(match_uid);

CREATE TABLE IF NOT EXISTS arena_student_matches (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bot_id INTEGER NULL REFERENCES arena_bots(id) ON DELETE SET NULL,
    bot_name VARCHAR(100) NOT NULL DEFAULT '',
    match_type VARCHAR(20) NOT NULL DEFAULT 'practice',
    match_uid VARCHAR(64) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    grid_shape VARCHAR(20) NOT NULL DEFAULT 'square',
    rows INTEGER NOT NULL DEFAULT 20,
    cols INTEGER NOT NULL DEFAULT 20,
    wall_density DOUBLE PRECISION NOT NULL DEFAULT 0.06,
    turns_played INTEGER NOT NULL DEFAULT 0,
    opponents_json TEXT NULL,
    student_rank INTEGER NOT NULL DEFAULT 1,
    student_cells INTEGER NOT NULL DEFAULT 0,
    student_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    best_opp_cells INTEGER NOT NULL DEFAULT 0,
    errors INTEGER NOT NULL DEFAULT 0,
    timeouts INTEGER NOT NULL DEFAULT 0,
    passed BOOLEAN NULL,
    replay_gzip BYTEA NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_arena_student_matches_user_id ON arena_student_matches(user_id);
CREATE INDEX IF NOT EXISTS ix_arena_student_matches_match_type ON arena_student_matches(match_type);
CREATE INDEX IF NOT EXISTS ix_arena_student_matches_created_at ON arena_student_matches(created_at);
