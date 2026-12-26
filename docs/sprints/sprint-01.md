# Sprint 1 — Laboratorio base y detección

- **Fechas:** 2026-10-29 → 2026-12-30 _(Orientativo)_
- **Fase / milestone:** Fase 1 — Infraestructura y detección
- **Objetivo del sprint:** laboratorio mínimo funcional (AD, endpoints, sensor y manager) generando alertas de Suricata y Wazuh accesibles para el SOAR.

> Plan provisional: se reajusta en el planning real según el resultado del Sprint 0 (en particular, el ADR de hipervisor).

## Compromiso (planning)

| Issue | Descripción | SP |
|---|---|---|
| [#14](https://github.com/LeoMrel/soar-lab/issues/14) | Instalar hipervisor y crear redes aisladas (objetivo / ataque) | 3 |
| [#15](https://github.com/LeoMrel/soar-lab/issues/15) | Desplegar controlador de dominio Windows con Active Directory | 5 |
| [#16](https://github.com/LeoMrel/soar-lab/issues/16) | Desplegar estación Windows y servidor Linux unidos al entorno | 3 |
| [#17](https://github.com/LeoMrel/soar-lab/issues/17) | Desplegar Wazuh manager y agentes en los endpoints | 5 |
| [#18](https://github.com/LeoMrel/soar-lab/issues/18) | Desplegar Suricata en el sensor con salida EVE JSON | 3 |
| [#19](https://github.com/LeoMrel/soar-lab/issues/19) | Desplegar VM atacante en el segmento aislado | 2 |
| [#20](https://github.com/LeoMrel/soar-lab/issues/20) | Snapshot baseline y documentación de reconstrucción del laboratorio | 2 |

**Comprometidos:** 23 SP.

## Objetivo del sprint

Conseguir un laboratorio mínimo en el que un ataque real genere alertas de red y de equipo
utilizables por el SOAR.

## Registro durante el sprint

- #15 (controlador de dominio) y #16 (estación Windows) se posponen. La evaluación de Windows 11 dura
  90 días y conviene instalarla en febrero.

## Qué se hizo

- Tres VMs en VirtualBox con red interna y snapshots `limpio` y `deteccion-ok`.
- Wazuh 4.14 con agente en la víctima; Suricata con regla propia (sid 1000001) integrada en Wazuh.
- Ataque de fuerza bruta con Hydra detectado hasta la regla 40112.
- Adelanto de la fase 2: ingesta en PostgreSQL y correlación, con tests (ADR 0002 y 0003).

## Problemas encontrados

- Los nombres de las VMs no coincidían con los del primer script de configuración.
- Wazuh da nivel 3 a una alerta que Suricata marca como la más grave: se definió una severidad común.
- Falso positivo: el acceso SSH del propio administrador se clasificó como crítico. Se corrigió con
  una lista de IP permitidas antes de automatizar la respuesta.

## Retrospectiva

Funcionó probar cada pieza con un ataque real: así aparecieron la diferencia de severidades y el falso
positivo. Se simplificó el diseño (Suricata en la víctima y sin segmento de ataque separado) para tener
antes el flujo completo. A mejorar: versionar la configuración en el momento de crearla, no al cierre.

## Métricas

- Velocidad (SP completados): 15 de 23
- Aplazados: #15 y #16 (8 SP)
