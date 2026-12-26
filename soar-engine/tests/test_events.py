import json
from pathlib import Path

from soar_engine.events import normalize
from soar_engine.ingest import parse_line

LINES = (Path(__file__).parent / "fixtures" / "wazuh_alerts.jsonl").read_bytes().splitlines()
ALERTS = [json.loads(line) for line in LINES]


def by_rule(rule_id: str) -> dict:
    return next(a for a in ALERTS if a["rule"]["id"] == rule_id)


def test_all_samples_are_normalized() -> None:
    assert all(parse_line(line) for line in LINES)


def test_suricata_keeps_its_signature_and_severity() -> None:
    event = normalize(by_rule("86601"))
    assert (event.source, event.rule_id, event.severity) == ("suricata", "1000001", 3)
    assert (event.src_ip, event.dst_ip, event.dst_port) == ("10.10.10.30", "10.10.10.20", 22)


def test_wazuh_success_after_failures() -> None:
    event = normalize(by_rule("40112"))
    assert (event.source, event.severity, event.username) == ("wazuh", 3, "prueba")
    assert event.dst_ip == "10.10.10.20"
    assert "T1078" in event.mitre
    assert event.ts.utcoffset().total_seconds() == 3600


def test_invalid_and_ignored_lines_are_skipped() -> None:
    assert parse_line(b"esto no es json\n") is None
    assert parse_line(b"[]\n") is None
    sca = by_rule("5760") | {"rule": {**by_rule("5760")["rule"], "groups": ["sca"]}}
    assert parse_line(json.dumps(sca).encode()) is None
