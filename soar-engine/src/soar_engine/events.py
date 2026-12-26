"""Esquema común de evento y normalización de alertas (ADR 0002)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

# Severidad común: 1 baja, 2 media, 3 alta, 4 crítica
_SURICATA_SEVERITY = {1: 3, 2: 2, 3: 1}


@dataclass(frozen=True)
class Event:
    event_id: str
    ts: datetime
    source: str  # "wazuh" | "suricata"
    rule_id: str
    description: str
    severity: int
    host: str
    src_ip: str | None
    dst_ip: str | None
    dst_port: int | None
    username: str | None
    groups: list[str]
    mitre: list[str]
    raw: dict[str, Any]


def _wazuh_severity(level: int) -> int:
    if level >= 15:
        return 4
    if level >= 12:
        return 3
    if level >= 7:
        return 2
    return 1


def normalize(alert: dict[str, Any]) -> Event:
    """Convierte una línea de alerts.json de Wazuh en un Event.

    Las alertas de Suricata llegan dentro de alerts.json: se reconocen por el grupo
    "suricata" y conservan su firma, severidad y hora originales.
    Lanza KeyError o ValueError si faltan campos obligatorios.
    """
    rule = alert["rule"]
    data = alert.get("data", {})
    agent = alert.get("agent", {})
    groups = rule.get("groups", [])
    port = data.get("dest_port")

    if "suricata" in groups and "alert" in data:
        source = "suricata"
        rule_id = data["alert"]["signature_id"]
        description = data["alert"]["signature"]
        severity = _SURICATA_SEVERITY.get(int(data["alert"]["severity"]), 1)
        timestamp = data["timestamp"]
    else:
        source = "wazuh"
        rule_id = rule["id"]
        description = rule["description"]
        severity = _wazuh_severity(int(rule["level"]))
        timestamp = alert["timestamp"]

    return Event(
        event_id=alert["id"],
        ts=datetime.fromisoformat(timestamp),
        source=source,
        rule_id=str(rule_id),
        description=description,
        severity=severity,
        host=agent.get("name", "desconocido"),
        src_ip=data.get("src_ip") or data.get("srcip"),
        dst_ip=data.get("dest_ip") or agent.get("ip"),
        dst_port=int(port) if port else None,
        username=data.get("dstuser"),
        groups=groups,
        mitre=rule.get("mitre", {}).get("id", []),
        raw=alert,
    )
