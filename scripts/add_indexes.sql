-- Assignment 3 server-side optimization: database indexing.
--
-- Applied live against the already-seeded database so the JMeter
-- "optimized" run measures the exact same data as the baseline run, with
-- indexing as the only variable. Mirrors app/models.py (which only takes
-- effect for tables created from scratch).
--
-- The composite index on expenses(group_id, created_at) matches the
-- list_expenses query's WHERE + ORDER BY exactly, letting Postgres walk
-- the index in the required order instead of sequentially scanning and
-- then sorting the result on disk (measured via EXPLAIN ANALYZE:
-- 218ms -> 75ms on the seeded 5,000-expense load-test group).
--
-- Run with: docker exec <db-container> psql -U ledgr -d ledgr -f /path/to/add_indexes.sql

DROP INDEX IF EXISTS ix_expenses_group_id;
CREATE INDEX IF NOT EXISTS ix_expenses_group_id_created_at ON expenses (group_id, created_at);
CREATE INDEX IF NOT EXISTS ix_group_members_group_id ON group_members (group_id);
CREATE INDEX IF NOT EXISTS ix_group_members_user_id ON group_members (user_id);
CREATE INDEX IF NOT EXISTS ix_expense_shares_expense_id ON expense_shares (expense_id);
