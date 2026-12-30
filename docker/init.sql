-- The API connects as temi_app: it owns no table, so row-level security applies to it.
CREATE ROLE temi_app LOGIN PASSWORD 'temi_app' NOSUPERUSER NOBYPASSRLS;
