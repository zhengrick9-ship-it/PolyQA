"""
测试兜底回复机制
"""
import requests

API_URL = "http://localhost:8001"

def login(username: str, password: str):
    res = requests.post(f"{API_URL}/api/auth/login", json={
        "username": username,
        "password": password
    })
    if res.ok:
        return res.json()["access_token"]
    return None

def create_session(token: str):
    res = requests.post(f"{API_URL}/api/chat/sessions", json={
        "title": "测试会话"
    }, headers={"Authorization": f"Bearer {token}"})
    if res.ok:
        return res.json()["id"]
    return None

def send_message(token: str, session_id: int, message: str):
    res = requests.post(f"{API_URL}/api/chat/send", json={
        "session_id": session_id,
        "message": message
    }, headers={"Authorization": f"Bearer {token}"})
    if res.ok:
        data = res.json()
        return data["message"]["content"]
    return None

def test_fallback():
    token = login("test", "123")
    if not token:
        print("登录失败")
        return

    session_id = create_session(token)
    if not session_id:
        print("创建会话失败")
        return

    print("=" * 60)
    print("测试兜底回复机制")
    print("=" * 60)

    # 测试 1：文档中没有的问题
    print("\n[测试 1] 文档中没有的问题")
    answer = send_message(token, session_id, "周俊松负责哪些项目")
    print(f"问题：周俊松负责哪些项目")
    print(f"回答：{answer[:300]}")
    print(f"完整回答：{answer}")
    has_fallback = "建议咨询财务部林小川" in answer
    print(f"兜底提示：{'PASS 已触发' if has_fallback else 'FAIL 未触发'}")

    # 测试 2：另一个文档中没有的问题
    print("\n[测试 2] 另一个文档中没有的问题")
    answer = send_message(token, session_id, "今年发不发奖金")
    print(f"问题：今年发不发奖金")
    print(f"回答：{answer[:300]}")
    has_fallback = "建议咨询财务部林小川" in answer
    print(f"兜底提示：{'PASS 已触发' if has_fallback else 'FAIL 未触发'}")

    # 测试 3：文档中有的问题（应该正常回答）
    print("\n[测试 3] 文档中有的问题（应该正常回答）")
    answer = send_message(token, session_id, "林小川还有哪些工作未完成")
    print(f"问题：林小川还有哪些工作未完成")
    print(f"回答：{answer[:300]}")
    has_table = "|" in answer  # 检查是否有表格格式
    has_fallback = "建议咨询财务部林小川" in answer
    print(f"表格格式：{'PASS 使用表格' if has_table else 'FAIL 未使用表格'}")
    print(f"兜底提示：{'FAIL 不应触发但触发了' if has_fallback else 'PASS 不应触发未触发'}")

    print("\n" + "=" * 60)

if __name__ == "__main__":
    test_fallback()
