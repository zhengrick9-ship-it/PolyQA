"""
数据库迁移脚本 - 添加审计日志表

运行方式：python scripts/migrate_add_audit_log.py
"""
import sys
import os
import sqlite3
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings

db_path = settings.DATABASE_URL.replace("sqlite:///", "")
db_path = db_path.lstrip("./")

print(f"Database path: {db_path}")

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # 检查表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='audit_logs'")
    if cursor.fetchone():
        print("[SKIP] audit_logs table already exists")
    else:
        print("Creating audit_logs table...")
        cursor.execute("""
            CREATE TABLE audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operator_id INTEGER NOT NULL,
                action VARCHAR(50) NOT NULL,
                target_user_id INTEGER,
                target_username VARCHAR(50),
                details TEXT,
                ip_address VARCHAR(50),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (operator_id) REFERENCES users(id),
                FOREIGN KEY (target_user_id) REFERENCES users(id)
            )
        """)
        print("  [OK] audit_logs table created")

    # 创建索引
    print("Creating indexes...")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_operator ON audit_logs(operator_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs(action)")
    print("  [OK] indexes created")

    conn.commit()
    print("\nMigration completed!")

except Exception as e:
    print(f"\nMigration failed: {e}")
    conn.rollback()
finally:
    conn.close()
