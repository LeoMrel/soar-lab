"""Correlación: agrupa eventos de un mismo atacante en incidentes (ADR 0003)."""

import logging
import os
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta

import psycopg
from psycopg.rows import dict_row

log = logging.getLogger("soar.correlate")

MAX_GAP = timedelta(minutes=10)  # silencio que separa dos incidentes
MIN_FAILURES = 5
FAILURE_GROUPS = {"authentication_failed", "authentication_failures"}
SUCCESS_GROUP = "authentication_success"
SUCCESS_AFTER_FAILURES_RULE = "40112"
NETWORK_BRUTEFORCE_SIDS = {"1000001"}  # reglas propias de Suricata


@dataclass(frozen=True)
class Signal:
    """Lo que el correlador necesita de un evento."""

    event_id: str
    ts: datetime
    source: str
    rule_id: str
    host: str
    src_ip: str
    username: str | None
    groups: list[str]


@dataclass(frozen=True)
class Incident:
    kind: str
    src_ip: str
    host: str
    severity: int
    mitre: list[str]
    started_at: datetime
    ended_at: datetime
    failures: int
    network_alerts: int
    compromised: bool
    usernames: list[str]
    event_ids: list[str]


def _sessions(signals: list[Signal]) -> list[list[Signal]]:
    by_pair: dict[tuple[str, str], list[Signal]] = defaultdict(list)
    for signal in sorted(signals, key=lambda s: (s.ts, s.event_id)):
        by_pair[(signal.src_ip, signal.host)].append(signal)

    sessions: list[list[Signal]] = []
    for items in by_pair.values():
        current = [items[0]]
        for signal in items[1:]:
            if signal.ts - current[-1].ts > MAX_GAP:
                sessions.append(current)
                current = []
            current.append(signal)
        sessions.append(current)
    return sessions


def _evaluate(session: list[Signal]) -> Incident | None:
    evidence: list[Signal] = []
    failures = network_alerts = 0
    compromised = False
    for signal in session:
        if FAILURE_GROUPS & set(signal.groups):
            failures += 1
        elif signal.source == "suricata" and signal.rule_id in NETWORK_BRUTEFORCE_SIDS:
            network_alerts += 1
        elif signal.rule_id == SUCCESS_AFTER_FAILURES_RULE or (
            SUCCESS_GROUP in signal.groups and failures >= MIN_FAILURES
        ):
            compromised = True
        else:
            continue
        evidence.append(signal)

    if not (compromised or failures >= MIN_FAILURES or network_alerts):
        return None

    if compromised:
        severity = 4
    elif failures >= MIN_FAILURES and network_alerts:
        severity = 3  # dos fuentes independientes lo confirman
    else:
        severity = 2

    return Incident(
        kind="fuerza_bruta_ssh",
        src_ip=session[0].src_ip,
        host=session[0].host,
        severity=severity,
        mitre=["T1110", "T1078"] if compromised else ["T1110"],
        started_at=evidence[0].ts,
        ended_at=evidence[-1].ts,
        failures=failures,
        network_alerts=network_alerts,
        compromised=compromised,
        usernames=sorted({s.username for s in evidence if s.username}),
        event_ids=[s.event_id for s in evidence],
    )


def correlate_signals(signals: list[Signal]) -> list[Incident]:
    return [incident for s in _sessions(signals) if (incident := _evaluate(s))]


_SELECT = """
SELECT event_id, ts, source, rule_id, host, host(src_ip) AS src_ip, username, groups
FROM events WHERE src_ip IS NOT NULL
"""

_UPSERT = """
INSERT INTO incidents (kind, src_ip, host, severity, mitre, started_at, ended_at,
                       failures, network_alerts, compromised, usernames, event_ids)
VALUES (%(kind)s, %(src_ip)s, %(host)s, %(severity)s, %(mitre)s, %(started_at)s,
        %(ended_at)s, %(failures)s, %(network_alerts)s, %(compromised)s,
        %(usernames)s, %(event_ids)s)
ON CONFLICT (kind, src_ip, host, started_at) DO UPDATE SET
    severity = excluded.severity, mitre = excluded.mitre, ended_at = excluded.ended_at,
    failures = excluded.failures, network_alerts = excluded.network_alerts,
    compromised = excluded.compromised, usernames = excluded.usernames,
    event_ids = excluded.event_ids
"""


def correlate(conn: psycopg.Connection) -> list[Incident]:
    """Recalcula los incidentes a partir de los eventos guardados."""
    with conn.cursor(row_factory=dict_row) as cursor:
        signals = [Signal(**row) for row in cursor.execute(_SELECT)]
    incidents = correlate_signals(signals)
    for incident in incidents:
        conn.execute(_UPSERT, asdict(incident))
    conn.commit()
    return incidents


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with psycopg.connect(os.environ["SOAR_DB_URL"]) as conn:
        for i in correlate(conn):
            log.info(
                "%s desde %s contra %s: severidad %d, %d fallos, %d alertas de red%s",
                i.kind,
                i.src_ip,
                i.host,
                i.severity,
                i.failures,
                i.network_alerts,
                ", ACCESO CONSEGUIDO" if i.compromised else "",
            )


if __name__ == "__main__":
    main()
