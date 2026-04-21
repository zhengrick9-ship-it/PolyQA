"""
更新用户权限脚本

用法：python scripts/update_user.py <username> --active
"""
import sys
import os
import argparse

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import init_db, SessionLocal
from app.models.models import User


def list_users():
    """列出所有用户"""
    db = SessionLocal()
    users = db.query(User).all()
    print("\n=== 当前用户列表 ===")
    for u in users:
        status = "激活" if u.is_active else "禁用"
        print(f"  ID: {u.id}, 用户名：{u.username}, 状态：{status}")
    print()
    db.close()


def update_user(username: str, is_active: bool):
    """更新用户状态"""
    init_db()
    db = SessionLocal()

    user = db.query(User).filter(User.username == username).first()
    if not user:
        print(f"用户 {username} 不存在")
        db.close()
        return False

    user.is_active = is_active
    db.commit()
    status = "激活" if is_active else "禁用"
    print(f"用户 {username} 状态已更新为：{status}")
    db.close()
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="用户管理工具")
    parser.add_argument("--list", action="store_true", help="列出所有用户")
    parser.add_argument("username", nargs="?", help="用户名")
    parser.add_argument("--active", action="store_true", help="激活用户")
    parser.add_argument("--inactive", action="store_true", help="禁用用户")

    args = parser.parse_args()

    if args.list:
        list_users()
    elif args.username:
        if args.active:
            update_user(args.username, is_active=True)
        elif args.inactive:
            update_user(args.username, is_active=False)
        else:
            print("请指定 --active 或 --inactive")
    else:
        parser.print_help()
