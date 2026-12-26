from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from soar_engine.correlate import Signal, correlate_signals
from soar_engine.ingest import parse_line

LINES = (Path(__file__).parent / "fixtures" / "wazuh_alerts.jsonl").read_bytes().splitlines()


def signals() -> list[Signal]:
    fields = Signal.__dataclass_fields__
    events = [parse_line(line) for line in LINES]
    return [Signal(**{name: getattr(e, name) for name in fields}) for e in events]


def test_hydra_attack_is_one_critical_incident() -> None:
    [incident] = correlate_signals(signals())
    assert (incident.src_ip, incident.host) == ("10.10.10.30", "victima")
    assert (incident.severity, incident.compromised) == (4, True)
    assert incident.mitre == ["T1110", "T1078"]
    assert incident.network_alerts == 2
    assert incident.usernames == ["prueba"]


def test_few_failures_are_not_an_incident() -> None:
    failures = [s for s in signals() if s.rule_id == "5760"]
    assert correlate_signals(failures) == []


def test_long_silence_splits_incidents() -> None:
    first = signals()
    later = [replace(s, event_id=f"b{s.event_id}", ts=s.ts + timedelta(hours=1)) for s in first]
    assert len(correlate_signals(first + later)) == 2


def test_allowlisted_ip_is_recorded_but_marked() -> None:
    [incident] = correlate_signals(signals(), ["10.10.10.0/24"])
    assert incident.status == "permitido"
    [incident] = correlate_signals(signals(), ["192.168.56.1"])
    assert incident.status == "nuevo"
