# Arquitectura

> Vista general del diseño. Las decisiones concretas se registran en [`adr/`](adr/).

```
        ┌───────────────┐   ataques simulados   ┌──────────────────────────┐
        │  Atacante     │ ────────────────────▶ │  Infraestructura objetivo │
        │ (attack-sim)  │                       │  Linux · Windows · AD     │
        └───────────────┘                       └─────────────┬────────────┘
                                                              │ tráfico / eventos
                                         ┌────────────────────┴───────────────┐
                                         ▼                                    ▼
                                  ┌─────────────┐                      ┌─────────────┐
                                  │  Suricata   │                      │   Wazuh     │
                                  │   (red)     │                      │   (host)    │
                                  └──────┬──────┘                      └──────┬──────┘
                                         │ alertas (EVE JSON)                 │ alertas
                                         └────────────────┬───────────────────┘
                                                          ▼
                                            ┌──────────────────────────┐
                                            │       SOAR (propio)      │
                                            │ ingesta · normalización  │
                                            │ correlación · ATT&CK     │
                                            │ criticidad · respuesta   │
                                            └─────┬──────────────┬─────┘
                                  acciones        │              │ registro
                          (bloqueo IP, aislamiento,│              ▼
                           notificación)          │        ┌───────────┐      ┌───────────┐
                                  ◀───────────────┘        │   BBDD    │ ───▶ │ Dashboard │
                                                           └───────────┘      └───────────┘
```

## Decisiones tomadas

- [ADR 0001](adr/0001-hipervisor.md): VirtualBox.
- [ADR 0002](adr/0002-esquema-de-evento.md): ingesta desde `alerts.json` y esquema común de evento.
- [ADR 0003](adr/0003-correlacion-fuerza-bruta.md): correlación de fuerza bruta SSH.

## Decisiones pendientes

- Mecanismo de respuesta (cómo se bloquea una IP o se aísla un equipo).
- Contrato entre la base de datos y el panel web.
