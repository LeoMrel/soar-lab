# Diagrama de red y plan de segmentación

```mermaid
flowchart LR
    host["PC anfitrión Windows 11<br>192.168.56.1"]
    internet(("Internet<br>(NAT)"))
    subgraph lab["Red interna 10.10.10.0/24"]
        wazuh["soar-wazuh .10<br>Wazuh 4.14 · SOAR · PostgreSQL"]
        victima["soar-victima .20<br>Agente Wazuh · Suricata"]
        kali["soar-kali .30<br>Hydra"]
    end
    kali -- "ataque SSH" --> victima
    victima -- "eventos del agente" --> wazuh
    host -- "host-only 192.168.56.0/24" --> wazuh
    host -- "host-only" --> victima
    internet -. "actualizaciones" .-> wazuh
    internet -. "actualizaciones" .-> victima
    internet -. "se corta al atacar" .-> kali
```

## Direccionamiento

| VM | Red interna | Host-only | Recursos |
|---|---|---|---|
| `soar-wazuh` | 10.10.10.10 | 192.168.56.10 | 4 CPU, 8 GB |
| `soar-victima` | 10.10.10.20 | 192.168.56.20 | 2 CPU, 2 GB |
| `soar-kali` | 10.10.10.30 | — | 2 CPU, 4 GB |

## Tráfico previsto

| Origen → destino | Uso |
|---|---|
| Kali → víctima | Ataques simulados |
| Víctima → Wazuh | Agente (1514/tcp; alta en 1515/tcp) |
| Anfitrión → Wazuh y víctima | Administración por SSH y panel web |
| SOAR → víctima | Respuesta (pendiente) |

La separación depende de la topología: todavía no hay reglas de cortafuegos entre las VMs.

## Cortar Internet a la Kali antes de atacar

```powershell
VBoxManage controlvm soar-kali setlinkstate1 off
```
