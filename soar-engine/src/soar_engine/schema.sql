CREATE TABLE IF NOT EXISTS events (
    event_id    text PRIMARY KEY,
    ts          timestamptz NOT NULL,
    source      text NOT NULL,
    rule_id     text NOT NULL,
    description text NOT NULL,
    severity    smallint NOT NULL CHECK (severity BETWEEN 1 AND 4),
    host        text NOT NULL,
    src_ip      inet,
    dst_ip      inet,
    dst_port    integer,
    username    text,
    groups      text[] NOT NULL,
    mitre       text[] NOT NULL,
    raw         jsonb NOT NULL
);

CREATE INDEX IF NOT EXISTS events_src_ip_ts ON events (src_ip, ts);

CREATE TABLE IF NOT EXISTS ingest_state (
    path     text PRIMARY KEY,
    inode    bigint NOT NULL,
    position bigint NOT NULL
);
