# ADR 0001 — Hipervisor / entorno de despliegue del laboratorio

- **Estado:** aceptada
- **Fecha:** 2026-12-26
- **Issue relacionado:** #10

## Contexto

El laboratorio necesita varias VMs a la vez (manager Wazuh con el SOAR y PostgreSQL, víctima,
atacante y, más adelante, controlador de dominio y estación Windows). El equipo disponible es un PC
con Windows 11, Intel i5-12400F y 32 GB de RAM, de uso diario.

## Criterios de decisión

Recursos disponibles, reproducibilidad, aislamiento de red, snapshots y coste.

## Opciones consideradas

| Criterio | VirtualBox | Proxmox VE | Cloud (AWS/Azure/GCP) |
|---|---|---|---|
| Uso del PC | Convive con Windows | Exige dedicar el equipo o particionarlo | No consume recursos locales |
| Recursos | Menor rendimiento (hipervisor tipo 2) | Mejor rendimiento (tipo 1) | Ampliables pagando |
| Reproducibilidad | `VBoxManage` con scripts | API y Terraform | Terraform, la mejor de las tres |
| Aislamiento | Redes internas y host-only | Bridges y VLAN | Requiere controlar las normas de pruebas del proveedor |
| Snapshots | Sí | Sí | Sí, con coste de almacenamiento |
| Coste | Gratuito | Gratuito | Recurrente durante 5-8 meses |

## Decisión

**VirtualBox** sobre Windows 11. El PC es de uso diario, así que Proxmox queda descartado por exigir
dedicarlo, y el cloud por el coste recurrente. El anteproyecto contemplaba Proxmox o alternativas;
esta es la alternativa elegida.

## Consecuencias

- El laboratorio se define con un script de `VBoxManage` (`infra/montar-laboratorio.ps1`).
- La RAM limita cuántas VMs pueden estar encendidas a la vez, sobre todo al añadir Windows.
- No hay VLAN: la segmentación se hace con redes internas de VirtualBox.
