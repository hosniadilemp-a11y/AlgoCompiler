-- Idempotent academic year (study_year) backfill for AlgoCompiler
-- Rule:
--   - New subscriptions on or after September 1, 2026 -> '2027'
--   - All earlier subscriptions (or NULL created_at)  -> '2026'
-- Safe to run multiple times on PostgreSQL / Supabase.

UPDATE users
SET study_year = CASE
    WHEN created_at IS NOT NULL AND created_at >= TIMESTAMP '2026-09-01 00:00:00'
        THEN '2027'
    ELSE '2026'
END
WHERE study_year IS DISTINCT FROM (
    CASE
        WHEN created_at IS NOT NULL AND created_at >= TIMESTAMP '2026-09-01 00:00:00'
            THEN '2027'
        ELSE '2026'
    END
);
