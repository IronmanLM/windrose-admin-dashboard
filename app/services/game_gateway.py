from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from app.models import AdminCommandResult, Coordinates


class GameAdminGateway(Protocol):
    def teleport_to_coordinates(self, player_id: str, coordinates: Coordinates) -> AdminCommandResult:
        ...

    def teleport_to_player(self, player_id: str, target_player_id: str) -> AdminCommandResult:
        ...


class MockGameAdminGateway:
    def teleport_to_coordinates(self, player_id: str, coordinates: Coordinates) -> AdminCommandResult:
        return AdminCommandResult(
            status="queued",
            commandId=str(uuid4()),
            detail=(
                f"Teleport mock en file d'attente pour {player_id} "
                f"vers ({coordinates.x}, {coordinates.y}, {coordinates.z})."
            ),
        )

    def teleport_to_player(self, player_id: str, target_player_id: str) -> AdminCommandResult:
        return AdminCommandResult(
            status="queued",
            commandId=str(uuid4()),
            detail=f"Teleport mock en file d'attente pour {player_id} vers {target_player_id}.",
        )


class QueueFileGameAdminGateway:
    def __init__(self, queue_path: Path) -> None:
        self.queue_path = queue_path
        self.queue_path.parent.mkdir(parents=True, exist_ok=True)

    def teleport_to_coordinates(self, player_id: str, coordinates: Coordinates) -> AdminCommandResult:
        command_id = str(uuid4())
        self._append_command(
            {
                "commandId": command_id,
                "type": "teleport.to_coordinates",
                "playerId": player_id,
                "coordinates": coordinates.model_dump(),
                "createdAt": datetime.now(UTC).isoformat(),
            }
        )
        return AdminCommandResult(
            status="queued",
            commandId=command_id,
            detail="Commande ecrite dans la file d'attente pour le mod serveur.",
        )

    def teleport_to_player(self, player_id: str, target_player_id: str) -> AdminCommandResult:
        command_id = str(uuid4())
        self._append_command(
            {
                "commandId": command_id,
                "type": "teleport.to_player",
                "playerId": player_id,
                "targetPlayerId": target_player_id,
                "createdAt": datetime.now(UTC).isoformat(),
            }
        )
        return AdminCommandResult(
            status="queued",
            commandId=command_id,
            detail="Commande ecrite dans la file d'attente pour le mod serveur.",
        )

    def _append_command(self, payload: dict) -> None:
        with self.queue_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload) + "\n")


class WindrosePlusRconGateway:
    def __init__(self, spool_dir: Path, password: str, timeout_sec: float = 6.0) -> None:
        self.spool_dir = spool_dir
        self.password = password
        self.timeout_sec = timeout_sec
        self.spool_dir.mkdir(parents=True, exist_ok=True)

    def teleport_to_coordinates(self, player_id: str, coordinates: Coordinates) -> AdminCommandResult:
        z = int(round(coordinates.z))
        x = int(round(coordinates.x))
        y = int(round(coordinates.y))
        return self._execute("wp.tp", [player_id, str(x), str(y), str(z)])

    def teleport_to_player(self, player_id: str, target_player_id: str) -> AdminCommandResult:
        return AdminCommandResult(
            status="unsupported",
            commandId=str(uuid4()),
            detail=f"Resolution des coordonnees requise pour tp vers {target_player_id}.",
        )

    def _execute(self, command: str, args: list[str]) -> AdminCommandResult:
        command_id = f"api_{int(time.time())}_{uuid4().hex[:8]}"
        cmd_name = f"cmd_{command_id}.json"
        res_name = f"res_{command_id}.json"
        cmd_path = self.spool_dir / cmd_name
        res_path = self.spool_dir / res_name
        tmp_path = self.spool_dir / f"{cmd_name}.tmp"
        index_path = self.spool_dir / "pending_commands.txt"

        payload = {
            "id": command_id,
            "command": command,
            "args": args,
            "password": self.password,
            "timestamp": int(time.time()),
            "admin_user": "dashboard",
        }

        tmp_path.write_text(json.dumps(payload), encoding="utf-8")
        tmp_path.rename(cmd_path)
        with index_path.open("a", encoding="utf-8") as handle:
            handle.write(f"{cmd_name}\n")

        deadline = time.time() + self.timeout_sec
        while time.time() < deadline:
            if res_path.exists():
                response = json.loads(res_path.read_text(encoding="utf-8"))
                try:
                    cmd_path.unlink(missing_ok=True)
                    res_path.unlink(missing_ok=True)
                finally:
                    pass
                status = response.get("status", "error")
                return AdminCommandResult(
                    status="executed" if status == "ok" else "unsupported",
                    commandId=command_id,
                    detail=str(response.get("message", status)),
                )
            time.sleep(0.25)

        return AdminCommandResult(
            status="queued",
            commandId=command_id,
            detail="Commande envoyee a WindrosePlus, reponse en attente.",
        )
