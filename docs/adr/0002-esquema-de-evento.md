# ADR 0002 — Fuente de ingesta y esquema común de evento

- **Estado:** aceptada
- **Fecha:** 2026-12-26
- **Issue relacionado:** #12

## Contexto

Suricata escribe `eve.json` en la víctima y Wazuh genera `alerts.json` en el servidor. El agente de
la víctima ya envía `eve.json` a Wazuh, que incluye cada alerta de red en `alerts.json`.

## Decisión

1. El SOAR lee **solo `alerts.json`** del servidor Wazuh. Recibe así las dos fuentes por una vía.
2. El SOAR y PostgreSQL se ejecutan en la VM `wazuh`, junto al fichero.
3. Cada alerta se convierte en un `Event` (`soar_engine/events.py`), con el original en `raw`.
4. Severidad común de 1 a 4:

| Severidad | Nivel Wazuh | Severidad Suricata |
|---|---|---|
| 4 crítica | 15 o más | — |
| 3 alta | 12-14 | 1 |
| 2 media | 7-11 | 2 |
| 1 baja | 0-6 | 3 |

## Alternativas descartadas

- Leer `eve.json` directamente en la víctima: obliga a otro recolector y a acceder a una máquina
  que se considera comprometible.
- Wazuh 5.0: elimina `alerts.json`; se fija la rama 4.14.

## Consecuencias

- Si el agente o el manager caen, el SOAR tampoco ve las alertas de red.
- Actualizar a Wazuh 5.x exigiría reescribir la ingesta.
- Las líneas escritas justo antes de la rotación diaria se pierden si la ingesta está parada.
