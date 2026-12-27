"""Scheduled backup and isolated restore entrypoint for recovery operators."""

import argparse
import logging
import sys
from uuid import UUID

import psycopg

from dhaba.backend.services.backup import BackupError, create_backup, prune_expired_backups, restore_backup


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="operation")
    subcommands.add_parser("create", help="Create a PostgreSQL backup (default)")
    restore = subcommands.add_parser("restore", help="Restore to the configured empty *_restore_test database")
    restore.add_argument("backup_id", type=UUID)
    restore.add_argument("--confirm-database", required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    operation = "restore" if args.operation == "restore" else "backup"
    try:
        result = restore_backup(args.backup_id, args.confirm_database) if operation == "restore" else create_backup()
    except BackupError as exc:
        logging.error("PostgreSQL %s failed. %s", operation, exc)
        return 1
    except (OSError, psycopg.Error) as exc:
        logging.error("PostgreSQL %s failed with %s", operation, type(exc).__name__)
        return 1
    if operation == "restore":
        logging.info("PostgreSQL restore verified record counts. Backup ID %s, database %s", result["id"], result["database"])
    else:
        logging.info("PostgreSQL backup completed. Backup ID %s, bytes %s", result["id"], result["size_bytes"])
        try:
            removed = prune_expired_backups(UUID(result["id"]))
        except (BackupError, OSError):
            logging.error("PostgreSQL backup retention failed. Backup ID %s", result["id"])
            return 1
        if removed:
            logging.info("PostgreSQL backup retention removed %s expired archives.", removed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
