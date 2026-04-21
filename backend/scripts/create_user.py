"""
创建初始用户脚本

用法：python scripts/create_user.py
"""
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import init_db, SessionLocal
from app.models.models import User
from app.core.security import get_password_hash


def create_user(username: str, password: str):
    """创建用户"""
    init_db()
    db = SessionLocal()

    # 检查用户是否已存在
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        print(f"用户 {username} 已存在")
        db.close()
        return False

    # 创建新用户
    user = User(
        username=username,
        password_hash=get_password_hash(password)
    )
    db.add(user)
    db.commit()
    print(f"用户 {username} 创建成功!")
    db.close()
    return True


if __name__ == "__main__":
    # 默认创建测试用户
    username = input("请输入用户名 (默认 test): ").strip() or "test"
    password = input("请输入密码 (默认 test123): ").strip() or "test123"
    create_user(username, password)
