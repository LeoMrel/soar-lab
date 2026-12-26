from datetime import UTC, datetime, timedelta

from soar_engine.respond import plan

NOW = datetime(2026, 12, 26, 21, 0, tzinfo=UTC)
HOSTS = {"victima": "soar@10.10.10.20"}


def incident(**changes) -> dict:
    base = {"id": 1, "src_ip": "10.10.10.30", "host": "victima", "severity": 4}
    return base | {"status": "nuevo", "ended_at": NOW} | changes


def planned(*incidents, blocked=frozenset()):
    since = NOW - timedelta(hours=1)
    return plan(list(incidents), set(blocked), ["192.168.56.1"], HOSTS, since)


def test_recent_critical_incident_is_blocked_once() -> None:
    assert [b.src_ip for b in planned(incident(), incident(id=2))] == ["10.10.10.30"]


def test_cases_that_must_not_be_blocked() -> None:
    assert planned(incident(src_ip="192.168.56.1")) == []
    assert planned(incident(status="permitido")) == []
    assert planned(incident(severity=2)) == []
    assert planned(incident(ended_at=NOW - timedelta(hours=2))) == []
    assert planned(incident(host="desconocido")) == []
    assert planned(incident(), blocked={("10.10.10.30", "victima")}) == []
