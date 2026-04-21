"""
数据库迁移脚本 - 添加管理员权限字段

运行方式：python scripts/migrate_add_admin.py
"""
import sys
import os
import sqlite3
from pathlib import Path

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings

# 解析数据库路径
db_path = settings.DATABASE_URL.replace("sqlite:///", "")
db_path = db_path.lstrip("./")

print(f"数据库路径：{db_path}")

# 连接数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # 检查字段是否已存在
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]

    # 添加 is_admin 字段
    if "is_admin" not in columns:
        print("Adding is_admin column...")
        cursor.execute("ALTER TABLE users ADD COLUMN is_admin BOOLEAN DEFAULT 0")
        print("  [OK] is_admin added")
    else:
        print("  [SKIP] is_admin exists")

    # 添加 allowed_dirs 字段
    if "allowed_dirs" not in columns:
        print("Adding allowed_dirs column...")
        cursor.execute("ALTER TABLE users ADD COLUMN allowed_dirs TEXT")
        print("  [OK] allowed_dirs added")
    else:
        print("  [SKIP] allowed_dirs exists")

    # 将 test 用户设置为管理员
    print("\nSetting test user as admin...")
    cursor.execute("UPDATE users SET is_admin = 1 WHERE username = 'test'")
    print("  [OK] test user is now admin")

    conn.commit()
    print("\nMigration completed!")

except Exception as e:
    print(f"\nMigration failed: {e}")
    conn.rollback()
finally:
    conn.close()
