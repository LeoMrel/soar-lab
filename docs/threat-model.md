# Threat model del laboratorio

## Alcance

El laboratorio simula una red corporativa pequeña para validar la cadena
**ataque → detección → decisión → respuesta**. Quedan fuera cualquier sistema ajeno al laboratorio y
el desarrollo de malware propio.

## Activos

| Activo | Rol | Criticidad | Estado |
|---|---|---|---|
| `soar-wazuh` | Manager Wazuh, motor SOAR y PostgreSQL | Crítica: controla la detección y la respuesta | Desplegado |
| `soar-victima` | Servidor Linux atacado, agente Wazuh y Suricata | Media: se considera comprometible | Desplegado |
| Controlador de dominio (AD) | Identidad | Crítica | Pendiente |
| Estación Windows | Endpoint | Media | Pendiente (febrero) |
| PC anfitrión (192.168.56.1) | Administración del laboratorio | Crítica: nunca debe bloquearse | — |

## Actores de amenaza simulados

| Actor | Ejemplo | Técnicas ATT&CK |
|---|---|---|
| Atacante externo con acceso a la red | Fuerza bruta SSH desde `soar-kali` | T1110, T1078 |
| Atacante tras el compromiso | Movimiento lateral, persistencia, escalada (con Caldera o Atomic Red Team) | Por definir al añadir escenarios |

## Segmentación y reglas de aislamiento

Detalle en [`infra/network-diagram.md`](../infra/network-diagram.md).

1. Los ataques circulan solo por la red interna `10.10.10.0/24`.
2. Antes de atacar se desconecta la salida a Internet de la Kali.
3. La Kali no tiene interfaz host-only: no alcanza el PC anfitrión por esa red.
4. Ninguna VM usa adaptador puente: el laboratorio no es visible desde la red doméstica.
5. El SOAR solo actúa sobre activos del laboratorio y nunca bloquea las IP permitidas
   (`192.168.56.1`, `10.10.10.10`).

**Riesgo aceptado:** no hay un segmento de ataque separado; atacante y objetivo comparten red interna.

## Riesgos del propio laboratorio

| Riesgo | Mitigación | Estado |
|---|---|---|
| Salida de tráfico de ataque del laboratorio | Red interna y Kali sin Internet al atacar | Aplicada (paso manual) |
| La respuesta bloquea al administrador | Lista de IP permitidas y modo *dry-run* | Lista de IP permitidas aplicada; bloqueo en desarrollo |
| Víctima comprometida altera la detección | El SOAR lee solo del manager, no de la víctima | Aplicada |
| Credenciales en el repositorio | `.gitignore`, secret scanning, push protection | Aplicada |
| Pérdida del estado del laboratorio | Snapshots y script de montaje | Aplicada |

## Criterios de éxito (por escenario)

| Criterio | Objetivo |
|---|---|
| Detección: el ataque genera al menos una alerta y un incidente | 100 % de los escenarios |
| Tiempo desde la primera alerta hasta el incidente | Menos de 60 s |
| Tiempo desde el incidente hasta la respuesta | Menos de 30 s |
| Bloqueos sobre IP permitidas | 0 |
| Falsos positivos durante la administración normal | 0 incidentes |
