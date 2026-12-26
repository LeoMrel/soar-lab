# Spike — Formato de alertas de Suricata y Wazuh (#12)

Muestras reales del laboratorio tras un ataque de fuerza bruta SSH con Hydra:
`soar-engine/tests/fixtures/wazuh_alerts.jsonl` (15 alertas).

## Campos relevantes

| Campo del evento | Alerta de Wazuh | Alerta de Suricata (dentro de Wazuh) |
|---|---|---|
| hora | `timestamp` | `data.timestamp` |
| regla | `rule.id` | `data.alert.signature_id` |
| descripción | `rule.description` | `data.alert.signature` |
| severidad | `rule.level` | `data.alert.severity` |
| IP origen | `data.srcip` | `data.src_ip` |
| IP destino | `agent.ip` | `data.dest_ip` |
| usuario | `data.dstuser` | — |
| ATT&CK | `rule.mitre.id` | — |

## Reglas observadas

| ID | Nivel | Significado |
|---|---|---|
| 86601 | 3 | Alerta de Suricata |
| 5760 | 5 | Fallo de autenticación SSH |
| 5758 | 8 | Máximo de intentos superado |
| 2502, 5551, 5763, 40111 | 10 | Varios fallos o fuerza bruta |
| 40112 | 12 | Fallos repetidos seguidos de un acceso correcto |

## Conclusiones

- Los números de Suricata llegan como texto y hay que convertirlos.
- La hora dentro de `full_log` está en UTC; `timestamp` lleva zona (+0100). Se usa `timestamp`.
- Wazuh da nivel 3 a una alerta que Suricata marca con severidad 1 (la máxima).
- Las alertas de Suricata no traen técnica ATT&CK: la asignará el motor de correlación.
- Un solo ataque genera varias reglas distintas: correlacionar por IP origen y ventana de tiempo.
