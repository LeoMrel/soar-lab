"""Ingesta: lee alerts.json de Wazuh y guarda los eventos en PostgreSQL."""

import argparse
import json
import logging
import os
import time
from dataclasses import asdict
from importlib import resources
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from soar_engine.correlate import correlate
from soar_engine.events import Event, normalize

log = logging.getLogger("soar.ingest")

DEFAULT_FILE = "/var/ossec/logs/alerts/alerts.json"
IGNORED_GROUPS = {"sca"}  # auditorías de configuración: ruido para la correlación
BATCH_LINES = 500

_INSERT = """
INSERT INTO events (event_id, ts, source, rule_id, description, severity, host,
                    src_ip, dst_ip, dst_port, username, groups, mitre, raw)
VALUES (%(event_id)s, %(ts)s, %(source)s, %(rule_id)s, %(description)s, %(severity)s,
        %(host)s, %(src_ip)s, %(dst_ip)s, %(dst_port)s, %(username)s, %(groups)s,
        %(mitre)s, %(raw)s)
ON CONFLICT (event_id) DO NOTHING
"""


def parse_line(line: bytes) -> Event | None:
    """Devuelve el evento, o None si la línea se descarta."""
    try:
        event = normalize(json.loads(line))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        log.warning("Línea descartada: %r", error)
        return None
    return None if IGNORED_GROUPS & set(event.groups) else event


def init_db(conn: psycopg.Connection) -> None:
    schema = resources.files("soar_engine").joinpath("schema.sql").read_text(encoding="utf-8")
    conn.execute(schema)
    conn.commit()


def ingest_once(conn: psycopg.Connection, path: Path) -> int:
    """Procesa un bloque de líneas nuevas. Devuelve cuántas líneas ha leído."""
    stat = path.stat()
    row = conn.execute(
        "SELECT inode, position FROM ingest_state WHERE path = %s", (str(path),)
    ).fetchone()
    position = 0
    # Mismo fichero y no truncado: seguimos donde lo dejamos. Si no, hubo rotación.
    if row and row[0] == stat.st_ino and row[1] <= stat.st_size:
        position = row[1]

    read = 0
    with path.open("rb") as file:
        file.seek(position)
        while read < BATCH_LINES:
            line = file.readline()
            if not line.endswith(b"\n"):  # fin de fichero o línea a medio escribir
                break
            position = file.tell()
            read += 1
            event = parse_line(line)
            if event:
                params = asdict(event) | {"raw": Jsonb(event.raw)}
                conn.execute(_INSERT, params)

    conn.execute(
        "INSERT INTO ingest_state (path, inode, position) VALUES (%s, %s, %s) "
        "ON CONFLICT (path) DO UPDATE SET inode = excluded.inode, position = excluded.position",
        (str(path), stat.st_ino, position),
    )
    conn.commit()  # eventos y posición se guardan juntos
    return read


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=Path(DEFAULT_FILE))
    parser.add_argument("--follow", action="store_true", help="seguir leyendo indefinidamente")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    with psycopg.connect(os.environ["SOAR_DB_URL"]) as conn:
        init_db(conn)
        while True:
            read = ingest_once(conn, args.file)
            if read:
                log.info("%d líneas procesadas", read)
                for i in correlate(conn):
                    log.debug("incidente %s desde %s", i.kind, i.src_ip)
            elif not args.follow:
                break
            else:
                time.sleep(1)


if __name__ == "__main__":
    main()
