"""
创建修晶晶用户脚本
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import init_db, SessionLocal
from app.models.models import User
from app.core.security import get_password_hash

init_db()
db = SessionLocal()

# 检查用户是否已存在
existing = db.query(User).filter(User.username == 'xiujingjing').first()
if existing:
    print(f'用户 xiujingjing 已存在，ID={existing.id}')
else:
    user = User(
        username='xiujingjing',
        password_hash=get_password_hash('xiujingjing123')
    )
    db.add(user)
    db.commit()
    print(f'用户 xiujingjing 创建成功，ID={user.id}')
    print(f'默认密码：xiujingjing123')
db.close()
