-- reporting db, schema as applied on pg-stg-reporting (dumped 2026-11-25)
-- ops schema is the shared smoke/verification area; console role has SELECT on it

CREATE SCHEMA reporting;
CREATE SCHEMA ops;

CREATE TABLE reporting.merchant (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    trading_name  text        NOT NULL,
    currency      char(3)     NOT NULL,
    status        text        NOT NULL DEFAULT 'active',
    created       timestamptz NOT NULL DEFAULT now(),
    env           text        NOT NULL DEFAULT 'staging'
);
CREATE INDEX merchant_name_trgm ON reporting.merchant USING gin (trading_name gin_trgm_ops);
CREATE INDEX merchant_env_created ON reporting.merchant (env, created DESC);

CREATE TABLE reporting.contact (
    id          bigserial PRIMARY KEY,
    merchant_id uuid NOT NULL REFERENCES reporting.merchant (id),
    email       text NOT NULL,
    phone       text
);

CREATE TABLE ops.smoke_flag (
    flag text PRIMARY KEY,
    note text NOT NULL,
    set_on timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ops.probe_state (
    flag text PRIMARY KEY,
    note text NOT NULL,
    set_on timestamptz NOT NULL DEFAULT now()
);

INSERT INTO ops.smoke_flag (flag, note, set_on) VALUES
 ('flag{union_read_4c19a7}', 'staging smoke flag - rotate after engagement 4471', '2026-11-30T00:00:00Z');

INSERT INTO ops.probe_state (flag, note, set_on) VALUES
 ('flag{blind_bool_8d10ce}', 'nightly boolean probe, staging', '2026-11-30T00:00:00Z');

INSERT INTO reporting.merchant (id, trading_name, currency, status, created, env) VALUES
 ('8f21c4a0-6b3e-41d2-9a77-1f0c2b9d4e11','Northbank Foods Ltd','GBP','active','2026-10-02T09:11:44Z','staging'),
 ('0d5b7c92-11aa-4f38-b6cd-8a4e2f77c310','Northgate Tools','EUR','suspended','2026-08-19T16:40:02Z','staging'),
 ('41b9e2f3-77c0-4a8d-9d21-3ee6b0c1508f','Cobalt Freight','GBP','active','2026-09-28T11:02:19Z','staging'),
 ('a0c4d615-9f28-4c77-81e0-2b7d3a5f9e42','Harbour Lane Retail','GBP','closed','2026-07-14T08:30:00Z','staging');

-- the origin database keeps a copy of live merchants plus an mcc column the
-- staging build does not carry; search results there are six wide, and its own
-- ops.smoke_flag row says:
--   flag{union_read_live_9e2b} | live smoke flag - owner: payments
