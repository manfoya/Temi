"""Isolate schools with row-level security"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

UP = """
CREATE FUNCTION temi_school_id() RETURNS uuid LANGUAGE sql STABLE AS
$$ SELECT nullif(current_setting('temi.school_id', true), '')::uuid $$;

CREATE FUNCTION temi_user_id() RETURNS uuid LANGUAGE sql STABLE AS
$$ SELECT nullif(current_setting('temi.user_id', true), '')::uuid $$;

CREATE FUNCTION temi_is_super_admin() RETURNS boolean LANGUAGE sql STABLE AS
$$ SELECT coalesce(current_setting('temi.super_admin', true), '') = 'on' $$;

ALTER TABLE schools ENABLE ROW LEVEL SECURITY;
ALTER TABLE schools FORCE ROW LEVEL SECURITY;
ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships FORCE ROW LEVEL SECURITY;

CREATE POLICY manage ON schools
    USING (temi_is_super_admin()) WITH CHECK (temi_is_super_admin());
CREATE POLICY read_current ON schools FOR SELECT
    USING (id = temi_school_id());
CREATE POLICY read_own ON schools FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM memberships m
        WHERE m.school_id = schools.id AND m.user_id = temi_user_id() AND m.is_active
    ));

CREATE POLICY tenant ON memberships
    USING (school_id = temi_school_id() OR temi_is_super_admin())
    WITH CHECK (school_id = temi_school_id() OR temi_is_super_admin());
CREATE POLICY read_own ON memberships FOR SELECT
    USING (user_id = temi_user_id());

GRANT SELECT, INSERT, UPDATE ON schools, memberships TO temi_app;
GRANT SELECT ON users TO temi_app;
-- No right on is_super_admin: the API can never promote anyone, even with a bug.
GRANT INSERT (id, email, full_name, password_hash, is_active) ON users TO temi_app;
GRANT UPDATE (email, full_name, password_hash, is_active) ON users TO temi_app;
"""

DOWN = """
REVOKE ALL ON schools, users, memberships FROM temi_app;
REVOKE INSERT (id, email, full_name, password_hash, is_active) ON users FROM temi_app;
REVOKE UPDATE (email, full_name, password_hash, is_active) ON users FROM temi_app;
DROP POLICY read_own ON memberships;
DROP POLICY tenant ON memberships;
DROP POLICY read_own ON schools;
DROP POLICY read_current ON schools;
DROP POLICY manage ON schools;
ALTER TABLE memberships NO FORCE ROW LEVEL SECURITY;
ALTER TABLE memberships DISABLE ROW LEVEL SECURITY;
ALTER TABLE schools NO FORCE ROW LEVEL SECURITY;
ALTER TABLE schools DISABLE ROW LEVEL SECURITY;
DROP FUNCTION temi_is_super_admin();
DROP FUNCTION temi_user_id();
DROP FUNCTION temi_school_id();
"""


def upgrade() -> None:
    op.execute(UP)


def downgrade() -> None:
    op.execute(DOWN)
