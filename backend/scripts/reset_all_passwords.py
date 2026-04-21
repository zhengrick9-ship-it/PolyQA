"""
批量重置所有用户密码为 123
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import init_db, SessionLocal
from app.models.models import User
from app.core.security import get_password_hash

init_db()
db = SessionLocal()

# 获取所有用户
users = db.query(User).all()

# 批量更新密码
password_hash = get_password_hash('123')
for user in users:
    user.password_hash = password_hash
    print(f"已重置用户 [{user.username}] 的密码")

db.commit()
print(f"\n共重置 {len(users)} 个用户的密码为：123")
db.close()
