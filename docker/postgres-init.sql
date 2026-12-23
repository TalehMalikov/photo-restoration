-- Schema for the accounts database, owned by the Identity service.
-- Runs automatically on the local Postgres container's first start; on
-- RDS, run it once after `terraform apply` (see infra/README.md).
CREATE TABLE IF NOT EXISTS profiles (
    identity_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    institution TEXT NOT NULL,
    role TEXT NOT NULL
);
