# AS-01 — Fuerza bruta SSH

- **Técnica ATT&CK:** T1110.001 (adivinación de contraseñas) y T1078 (cuentas válidas)
- **Herramienta:** Hydra
- **Origen / objetivo:** `soar-kali` (10.10.10.30) → `soar-victima` (10.10.10.20), usuario señuelo `prueba`

## Pasos

1. En el anfitrión, cortar Internet a la Kali: `VBoxManage controlvm soar-kali setlinkstate1 off`
2. En la Kali, crear `claves.txt` con contraseñas falsas y, entre ellas, la del usuario señuelo (no se versiona).
3. `hydra -I -V -f -l prueba -P claves.txt -t 4 ssh://10.10.10.20`
4. En `soar-wazuh`: ejecutar `soar_engine.ingest` y `soar_engine.correlate`.

## Detección esperada

- Suricata: sid 1000001 (regla propia).
- Wazuh: 5760 (fallos), reglas de fuerza bruta y 40112 (acceso tras los fallos).
- SOAR: incidente `fuerza_bruta_ssh`, severidad 4, acceso conseguido.

**Resultado (2026-12-26):** correcto; 171 fallos y 2 alertas de red.

## Respuesta SOAR esperada

Bloqueo temporal de 10.10.10.30 en la víctima (pendiente de implementar).

## Limpieza

Restaurar el snapshot `deteccion-ok` de la víctima.
