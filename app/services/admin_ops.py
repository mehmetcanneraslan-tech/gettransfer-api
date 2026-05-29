from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.schemas.admin import AdminOpsStatusResponse

MAX_STATUS_FILE_BYTES = 128 * 1024


def _default_status(message: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "generated_at": None,
        "host": None,
        "status": "unknown",
        "checks": [
            {
                "key": "ops_status",
                "label": "Ops status",
                "status": "unknown",
                "message": message,
            }
        ],
        "services": [],
        "disk": {
            "mount": "/",
            "used_pct": None,
            "total_bytes": None,
            "used_bytes": None,
            "available_bytes": None,
            "status": "unknown",
        },
        "backup": {
            "latest_at": None,
            "latest_name": None,
            "age_hours": None,
            "restore_smoke_passed": False,
            "status": "unknown",
        },
        "ssl": {
            "domain": "gettransferistanbul.com",
            "issuer": None,
            "subject": None,
            "not_after": None,
            "days_remaining": None,
            "status": "unknown",
        },
        "database": {
            "name": "importdb",
            "cluster": None,
            "port": None,
            "cluster_status": None,
            "size": None,
            "connections": None,
            "alembic_revision": None,
            "status": "unknown",
        },
        "fail2ban": {
            "jail": "sshd",
            "currently_failed": 0,
            "total_failed": 0,
            "currently_banned": 0,
            "total_banned": 0,
            "banned_ips": [],
            "status": "unknown",
        },
        "nginx": {
            "config_ok": False,
            "docs_status": None,
            "openapi_status": None,
            "api_health_status": None,
            "status": "unknown",
        },
        "log_paths": [],
    }


def read_admin_ops_status(status_path: str) -> AdminOpsStatusResponse:
    path = Path(status_path)
    if not path.exists():
        return AdminOpsStatusResponse.model_validate(_default_status("Ops status file does not exist yet."))

    if not path.is_file():
        return AdminOpsStatusResponse.model_validate(_default_status("Ops status path is not a file."))

    if path.stat().st_size > MAX_STATUS_FILE_BYTES:
        return AdminOpsStatusResponse.model_validate(_default_status("Ops status file is too large."))

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AdminOpsStatusResponse.model_validate(_default_status("Ops status file could not be read."))

    if not isinstance(payload, dict):
        return AdminOpsStatusResponse.model_validate(_default_status("Ops status payload is invalid."))

    return AdminOpsStatusResponse.model_validate(payload)
