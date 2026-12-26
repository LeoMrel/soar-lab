# ADR 0004 — Respuesta automática: bloqueo de IP

- **Estado:** aceptada
- **Fecha:** 2026-12-26

## Decisión

- El SOAR bloquea la IP atacante en el equipo atacado, entrando por SSH con una clave dedicada y un
  usuario `soar` que solo puede ejecutar con `sudo` el script `soar-block`.
- El bloqueo es un elemento con caducidad (10 minutos) de un conjunto de `nftables`, así que expira
  aunque el SOAR esté parado.
- Solo se actúa sobre incidentes nuevos, recientes y de severidad 3 o más.
- Por defecto se simula (*dry-run*); para bloquear hace falta `--execute`.
- Las IP permitidas se comprueban en el motor y también en el script de la víctima.
- Cada acción, simulada o real, queda en la tabla `actions`.

## Alternativas descartadas

- *Active response* de Wazuh: la respuesta dejaría de ser del SOAR propio.
- Acceso SSH como `root`: privilegios excesivos.

## Limitaciones

- Solo IPv4. El bloqueo no sobrevive a un reinicio de la víctima.
