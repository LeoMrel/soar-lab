# infra

Laboratorio en VirtualBox ([ADR 0001](../docs/adr/0001-hipervisor.md)). Topología en
[`network-diagram.md`](network-diagram.md).

## Reconstrucción desde cero

### 1. VMs y redes

```powershell
.\infra\montar-laboratorio.ps1
```

Antes de ejecutarlo, dejar en Descargas la ISO de Ubuntu Server 24.04 y el `.7z` de Kali para
VirtualBox. El script comprueba que no existan ya las VMs, pide la contraseña de `leo`, crea la red
host-only, instala las dos Ubuntu de forma desatendida (escribir `yes` en *Continue with
autoinstall?*) e importa la Kali. También quita de la lista de VirtualBox otras VMs Kali (sin borrar
sus ficheros).

Las Ubuntu quedan con sus IP configuradas. En la Kali hay que asignar a mano `10.10.10.30/24` a la
interfaz de la red interna.

### 2. Wazuh (en `soar-wazuh`)

```bash
curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
sudo bash ./wazuh-install.sh -a
```

La contraseña que muestra el instalador se guarda fuera del repositorio. No actualizar a 5.x
([ADR 0002](../docs/adr/0002-esquema-de-evento.md)).

### 3. Agente y Suricata (en `soar-victima`)

1. Instalar el agente 4.14 desde el panel (*Deploy new agent*), con manager `10.10.10.10` y nombre `victima`.
2. `sudo apt install suricata`, con la interfaz de la red interna (`enp0s8`) en `suricata.yaml`.
3. Copiar [`local.rules`](../detection/suricata/local.rules) a `/etc/suricata/rules/` y añadirlo en `rule-files`.
4. Añadir a `/var/ossec/etc/ossec.conf` el [fragmento de `eve.json`](../detection/wazuh/ossec-agente-eve.xml).
5. `sudo systemctl restart suricata wazuh-agent`

### 4. SOAR (en `soar-wazuh`)

```bash
sudo apt install -y git python3-venv postgresql
sudo -u postgres createuser leo
sudo -u postgres createdb -O leo soar
sudo usermod -aG wazuh leo   # lectura de alerts.json; cerrar sesión y volver a entrar
git clone https://github.com/LeoMrel/soar-lab
cd soar-lab/soar-engine
python3 -m venv .venv && .venv/bin/pip install -e .
export SOAR_DB_URL=postgresql:///soar
.venv/bin/python -m soar_engine.ingest
.venv/bin/python -m soar_engine.correlate
```

## Snapshots

| Nombre | Contenido |
|---|---|
| `limpio` | Sistemas recién instalados |
| `deteccion-ok` | Wazuh, agente y Suricata funcionando |

```powershell
VBoxManage snapshot soar-victima restore deteccion-ok   # con la VM apagada
```

## Reglas

- Ningún secreto en el repositorio: usar `.env` (ignorado) y `.env.example`.
- Todo cambio de red o de recursos se refleja en el diagrama.
