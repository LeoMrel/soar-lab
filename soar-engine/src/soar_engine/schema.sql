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

CREATE TABLE IF NOT EXISTS incidents (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind           text NOT NULL,
    src_ip         inet NOT NULL,
    host           text NOT NULL,
    severity       smallint NOT NULL CHECK (severity BETWEEN 1 AND 4),
    mitre          text[] NOT NULL,
    started_at     timestamptz NOT NULL,
    ended_at       timestamptz NOT NULL,
    failures       integer NOT NULL,
    network_alerts integer NOT NULL,
    compromised    boolean NOT NULL,
    usernames      text[] NOT NULL,
    event_ids      text[] NOT NULL,
    status         text NOT NULL DEFAULT 'nuevo',
    UNIQUE (kind, src_ip, host, started_at)
);

CREATE TABLE IF NOT EXISTS actions (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    incident_id bigint NOT NULL REFERENCES incidents (id),
    action      text NOT NULL,
    src_ip      inet NOT NULL,
    host        text NOT NULL,
    dry_run     boolean NOT NULL,
    ok          boolean NOT NULL,
    detail      text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    expires_at  timestamptz NOT NULL
);
