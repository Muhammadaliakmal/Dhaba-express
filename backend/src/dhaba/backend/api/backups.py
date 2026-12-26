"""Administrator controls for PostgreSQL logical backups."""

import logging
from uuid import UUID

import psycopg
from anyio import to_thread
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from dhaba.backend.api.deps import AdminUser, DbDep
from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.services.backup import BackupError, create_backup, list_backups, restore_backup

router = APIRouter(prefix="/admin/backups", tags=["admin backups"])
logger = logging.getLogger(__name__)


class RestoreRequest(BaseModel):
    destination_database: str = Field(min_length=1, max_length=63)


def _failure(exc: Exception) -> JSONResponse:
    reason = str(exc) if isinstance(exc, BackupError) else "The PostgreSQL backup operation failed."
    logger.warning("Backup administration operation failed: %s", reason)
    return JSONResponse(status_code=503, content={"detail": reason})


@router.get("")
async def get_backups(admin: AdminUser):
    try:
        return await to_thread.run_sync(list_backups)
    except (BackupError, OSError, psycopg.Error) as exc:
        return _failure(exc)


@router.post("", status_code=201)
async def run_backup(db: DbDep, admin: AdminUser):
    try:
        result = await to_thread.run_sync(create_backup)
    except (BackupError, OSError, psycopg.Error) as exc:
        db.add(AuditLog(user_id=admin.id, target_id=admin.id, target_table="backups", action="backup_failed"))
        return _failure(exc)
    db.add(AuditLog(user_id=admin.id, target_id=UUID(result["id"]), target_table="backups", action="backup_created"))
    return {key: result[key] for key in ("id", "created_at", "size_bytes")}


@router.post("/{backup_id}/restore")
async def run_restore(backup_id: UUID, data: RestoreRequest, db: DbDep, admin: AdminUser):
    try:
        result = await to_thread.run_sync(restore_backup, backup_id, data.destination_database)
    except (BackupError, OSError, psycopg.Error) as exc:
        db.add(AuditLog(user_id=admin.id, target_id=backup_id, target_table="backups", action="restore_failed"))
        return _failure(exc)
    db.add(AuditLog(user_id=admin.id, target_id=backup_id, target_table="backups", action="backup_restored"))
    return result
