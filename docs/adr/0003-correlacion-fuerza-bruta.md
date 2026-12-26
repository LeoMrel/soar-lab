# ADR 0003 — Correlación de fuerza bruta SSH

- **Estado:** aceptada
- **Fecha:** 2026-12-26

## Decisión

Los eventos con la misma IP de origen y el mismo equipo se agrupan en una sesión mientras no pasen
más de 10 minutos sin actividad. Una sesión es un incidente si hay 5 fallos de autenticación o más,
una alerta de red propia o un acceso correcto tras los fallos.

| Situación | Severidad |
|---|---|
| Acceso conseguido tras los fallos | 4 crítica (T1110, T1078) |
| Fallos confirmados por Wazuh y Suricata | 3 alta (T1110) |
| Solo una de las dos fuentes | 2 media (T1110) |

Se cuentan alertas, no intentos: un intento puede generar varias.

## IP permitidas

Los incidentes cuyo origen está en `SOAR_ALLOWLIST` (por defecto, el PC anfitrión y el servidor
Wazuh) se guardan con estado `permitido`. Siguen visibles, pero la respuesta automática no actuará
sobre ellos.

## Limitaciones

- Se recalcula con todos los eventos guardados; con más volumen habrá que acotar la ventana.
- Un ataque repartido entre muchas IP de origen no se detecta.
