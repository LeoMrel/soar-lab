"""Respuesta: bloquea en el equipo atacado la IP de un incidente (ADR 0004).

Sin --execute solo simula: registra lo que haría y no toca ningún equipo.
"""

import argparse
import logging
import os
import subprocess  # noqa: S404
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from ipaddress import IPv4Address, ip_address

import psycopg
from psycopg.rows import dict_row

from soar_engine.correlate import is_allowed, load_allowlist
from soar_engine.ingest import init_db

log = logging.getLogger("soar.respond")

MIN_SEVERITY = 3
BLOCK_SECONDS = 600
DEFAULT_HOSTS = "victima=soar@10.10.10.20"


@dataclass(frozen=True)
class Block:
    incident_id: int
    src_ip: str
    host: str
    target: str  # usuario@dirección del equipo donde se bloquea


def parse_hosts(value: str) -> dict[str, str]:
    return dict(item.strip().split("=", 1) for item in value.split(",") if item.strip())


def plan(
    incidents: list[dict],
    blocked: set[tuple[str, str]],
    allowlist: list[str],
    hosts: dict[str, str],
    since: datetime,
) -> list[Block]:
    """Decide qué bloquear. No ejecuta nada."""
    blocks: list[Block] = []
    done = set(blocked)
    for i in incidents:
        pair = (i["src_ip"], i["host"])
        if i["status"] != "nuevo" or i["severity"] < MIN_SEVERITY or i["ended_at"] < since:
            continue
        # La lista se vuelve a comprobar aquí: es la última barrera antes de actuar
        if pair in done or i["host"] not in hosts or is_allowed(i["src_ip"], allowlist):
            continue
        if not isinstance(ip_address(i["src_ip"]), IPv4Address):
            continue
        blocks.append(Block(i["id"], i["src_ip"], i["host"], hosts[i["host"]]))
        done.add(pair)
    return blocks


def run_block(block: Block, seconds: int, key: str) -> tuple[bool, str]:
    command = [
        "ssh", "-i", key, "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", block.target,
        "sudo", "/usr/local/sbin/soar-block", block.src_ip, str(seconds),
    ]  # fmt: skip
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=20)  # noqa: S603
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)
    return result.returncode == 0, result.stderr.strip()


def respond(conn: psycopg.Connection, execute: bool, max_age: timedelta) -> list[Block]:
    now = datetime.now(UTC)
    with conn.cursor(row_factory=dict_row) as cursor:
        incidents = cursor.execute(
            "SELECT id, host(src_ip) AS src_ip, host, severity, status, ended_at "
            "FROM incidents ORDER BY id"
        ).fetchall()
    blocked = set(
        conn.execute(
            "SELECT host(src_ip), host FROM actions "
            "WHERE ok AND dry_run = %s AND expires_at > now()",
            (not execute,),
        ).fetchall()
    )
    blocks = plan(
        incidents,
        blocked,
        load_allowlist(),
        parse_hosts(os.environ.get("SOAR_HOSTS", DEFAULT_HOSTS)),
        now - max_age,
    )
    key = os.path.expanduser(os.environ.get("SOAR_SSH_KEY", "~/.ssh/soar_ed25519"))
    for block in blocks:
        ok, detail = run_block(block, BLOCK_SECONDS, key) if execute else (True, "simulado")
        conn.execute(
            "INSERT INTO actions (incident_id, action, src_ip, host, dry_run, ok, detail, "
            "expires_at) VALUES (%s, 'bloqueo_ip', %s, %s, %s, %s, %s, %s)",
            (
                block.incident_id,
                block.src_ip,
                block.host,
                not execute,
                ok,
                detail,
                now + timedelta(seconds=BLOCK_SECONDS),
            ),
        )
        if execute and ok:
            conn.execute(
                "UPDATE incidents SET status = 'bloqueado' WHERE id = %s", (block.incident_id,)
            )
        conn.commit()
        log.log(
            logging.INFO if ok else logging.ERROR,
            "%s %s en %s durante %d s: %s",
            "Bloqueo de" if execute else "[dry-run] Bloquearía",
            block.src_ip,
            block.host,
            BLOCK_SECONDS,
            detail or "correcto",
        )
    return blocks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="bloquear de verdad")
    parser.add_argument("--max-age", type=int, default=60, help="antigüedad máxima en minutos")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with psycopg.connect(os.environ["SOAR_DB_URL"]) as conn:
        init_db(conn)
        if not respond(conn, args.execute, timedelta(minutes=args.max_age)):
            log.info("Nada que bloquear")


if __name__ == "__main__":
    main()
