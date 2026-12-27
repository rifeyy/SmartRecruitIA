-- Fail if the namespace already exists. Never change an existing schema.
BEGIN;
CREATE SCHEMA smartrecruit;
REVOKE ALL ON SCHEMA smartrecruit FROM PUBLIC, anon, authenticated;
COMMIT;
