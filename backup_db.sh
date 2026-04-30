#!/bin/bash
# 晋宜斋数据库自动备份脚本
# 用法: 加入 crontab 每天执行
# crontab -e
# 0 2 * * * /volume2/docker/mondayhermes/hermes_data/workspace/jinyizhai-backend/backup_db.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DB_PATH="$SCRIPT_DIR/data/jinyizhai.db"
BACKUP_DIR="$SCRIPT_DIR/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/jinyizhai_db_${DATE}.db"

# Ensure backup dir exists
mkdir -p "$BACKUP_DIR"

if [ ! -f "$DB_PATH" ]; then
    echo "[$(date)] Database not found at $DB_PATH"
    exit 1
fi

# Copy database file
cp "$DB_PATH" "$BACKUP_FILE"

# Also backup WAL and SHM if they exist
[ -f "${DB_PATH}-wal" ] && cp "${DB_PATH}-wal" "${BACKUP_FILE}-wal"
[ -f "${DB_PATH}-shm" ] && cp "${DB_PATH}-shm" "${BACKUP_FILE}-shm"

# Compress
gzip "$BACKUP_FILE" 2>/dev/null || true

# Clean up backups older than 30 days
find "$BACKUP_DIR" -name "jinyizhai_db_*.db*" -mtime +30 -delete 2>/dev/null || true

echo "[$(date)] Backup completed: $BACKUP_FILE.gz"
