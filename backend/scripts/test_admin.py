"""
管理员功能测试脚本
"""
import requests
import json

API_URL = "http://localhost:8001"

def login(username, password):
    res = requests.post(f"{API_URL}/api/auth/login", json={
        "username": username,
        "password": password
    })
    if res.ok:
        return res.json()["access_token"]
    return None

def get_my_info(token):
    res = requests.get(f"{API_URL}/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    return res.json()

def list_users(token):
    res = requests.get(f"{API_URL}/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    return res.json()

def create_user(token, username, password, is_admin=False, allowed_dirs=None):
    res = requests.post(f"{API_URL}/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "username": username,
            "password": password,
            "is_admin": is_admin,
            "allowed_dirs": allowed_dirs
        })
    return res.json()

def update_user_permissions(token, user_id, is_admin=None, allowed_dirs=None):
    data = {}
    if is_admin is not None:
        data["is_admin"] = is_admin
    if allowed_dirs is not None:
        data["allowed_dirs"] = allowed_dirs
    res = requests.put(f"{API_URL}/api/admin/users/{user_id}",
        headers={"Authorization": f"Bearer {token}"},
        json=data)
    return res.json()

def change_password(token, old_password, new_password):
    res = requests.put(f"{API_URL}/api/auth/password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": old_password, "new_password": new_password})
    return res.json()

# ==================== 测试流程 ====================

print("=" * 60)
print("管理员功能测试")
print("=" * 60)

# 1. 登录 test 用户（应该是管理员）
print("\n[1] 登录 test 用户...")
token = login("test", "123")
if not token:
    print("    FAIL: 登录失败")
    exit(1)
print("    OK: 登录成功")

# 2. 获取当前用户信息
print("\n[2] 获取当前用户信息...")
info = get_my_info(token)
print(f"    用户名：{info.get('username')}")
print(f"    是否管理员：{info.get('is_admin')}")
print(f"    权限目录：{info.get('allowed_dirs')}")

if not info.get('is_admin'):
    print("    WARN: test 用户不是管理员，需要手动设置")
    exit(1)

# 3. 查看所有用户
print("\n[3] 查看所有用户...")
users = list_users(token)
if isinstance(users, list):
    print(f"    OK: 共 {len(users)} 个用户")
    for u in users:
        print(f"       - {u['id']}: {u['username']} (admin={u['is_admin']}, active={u['is_active']})")
else:
    print(f"    FAIL: {users}")

# 4. 创建新用户
print("\n[4] 创建新用户 'user1'...")
result = create_user(token, "user1", "password123", is_admin=False, allowed_dirs=["v2/data/quick"])
if "id" in result:
    print(f"    OK: 用户创建成功，ID={result['id']}")
    user1_id = result['id']
else:
    print(f"    FAIL: {result}")
    user1_id = None

# 5. 修改用户权限
if user1_id:
    print(f"\n[5] 修改用户 'user1' 权限为管理员...")
    result = update_user_permissions(token, user1_id, is_admin=True)
    if "id" in result:
        print(f"    OK: 权限已更新")
        print(f"       is_admin={result['is_admin']}")
        print(f"       allowed_dirs={result['allowed_dirs']}")
    else:
        print(f"    FAIL: {result}")

# 6. 用户修改密码测试
print("\n[6] 用户自己修改密码测试...")
user1_token = login("user1", "password123")
if user1_token:
    result = change_password(user1_token, "password123", "newpass123")
    if "message" in result:
        print(f"    OK: 密码修改成功")
        # 验证新密码
        new_token = login("user1", "newpass123")
        if new_token:
            print(f"    OK: 新密码登录成功")
        else:
            print(f"    FAIL: 新密码登录失败")
    else:
        print(f"    FAIL: {result}")
else:
    print(f"    SKIP: 无法登录 user1")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
