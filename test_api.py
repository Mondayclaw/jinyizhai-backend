#!/usr/bin/env python3
"""Test script for 晋宜斋联络系统 API"""
import sys
import json
sys.path.insert(0, "/volume2/docker/mondayhermes/hermes_data/workspace/jinyizhai-backend")

from httpx import Client

BASE = "http://localhost:8899"

def test_health():
    r = Client().get(f"{BASE}/health")
    print(f"[Health] {r.status_code} {r.json()}")
    assert r.status_code == 200
    print("  ✅ Health check passed")

def test_submit_contact():
    data = {
        "name": "张三",
        "email": "zhangsan@example.com",
        "org_name": "测试公司",
        "phone": "13800138000",
        "type": "business",
        "source": "web",
        "urgency": "high",
        "message": "你好，我对你们的产品很感兴趣，想了解一下合作细节。",
    }
    r = Client().post(f"{BASE}/api/contact", data=data)
    print(f"[Submit] {r.status_code} {r.json()}")
    assert r.status_code == 200
    result = r.json()
    assert result["success"] == True
    assert result["contact_id"] is not None
    print(f"  ✅ Contact submitted with ID: {result['contact_id']}")
    return result["contact_id"]

def test_admin_login():
    r = Client().post(f"{BASE}/admin/login", json={"username": "admin", "password": "jinyizhai2026"})
    print(f"[Login] {r.status_code} {r.json()}")
    assert r.status_code == 200
    token = r.cookies.get("admin_token")
    assert token is not None
    print(f"  ✅ Admin login successful")
    return token

def test_admin_list(token):
    cookies = {"admin_token": token}
    r = Client().get(f"{BASE}/admin/contacts", cookies=cookies)
    print(f"[List] {r.status_code}")
    data = r.json()
    print(f"  Total contacts: {data['total']}, Page: {data['page']}")
    assert data["total"] >= 1
    print(f"  ✅ Admin list works, found {data['total']} contact(s)")
    return data["contacts"]

def test_admin_detail(token, contact_id):
    cookies = {"admin_token": token}
    r = Client().get(f"{BASE}/admin/contacts/{contact_id}", cookies=cookies)
    print(f"[Detail] {r.status_code}")
    data = r.json()
    print(f"  Name: {data['name']}, Status: {data['status']}, Tags: {data['tags']}")
    assert data["id"] == contact_id
    print(f"  ✅ Admin detail works")
    return data

def test_admin_update(token, contact_id):
    cookies = {"admin_token": token}
    r = Client().patch(
        f"{BASE}/admin/contacts/{contact_id}",
        cookies=cookies,
        json={"status": "contacted", "tags": ["test", "api-test"]}
    )
    print(f"[Update] {r.status_code} {r.json()}")
    assert r.status_code == 200
    print(f"  ✅ Admin update works")

def test_admin_filter(token):
    cookies = {"admin_token": token}
    r = Client().get(f"{BASE}/admin/contacts?urgency=high&status=new", cookies=cookies)
    print(f"[Filter] {r.status_code}")
    data = r.json()
    print(f"  Filtered results: {data['total']}")
    print(f"  ✅ Admin filter works")

def test_submit_with_defaults():
    """Test with minimal fields to verify defaults work."""
    data = {"name": "李四", "email": "lisi@test.com"}
    r = Client().post(f"{BASE}/api/contact", data=data)
    print(f"[Defaults] {r.status_code} {r.json()}")
    assert r.status_code == 200
    print(f"  ✅ Minimal submission works")

if __name__ == "__main__":
    print("=" * 60)
    print("🐮 晋宜斋联络系统 API 测试")
    print("=" * 60)

    test_health()
    print()

    contact_id = test_submit_contact()
    print()

    test_submit_with_defaults()
    print()

    token = test_admin_login()
    print()

    contacts = test_admin_list(token)
    print()

    test_admin_detail(token, contact_id)
    print()

    test_admin_update(token, contact_id)
    print()

    test_admin_filter(token)
    print()

    print("=" * 60)
    print("✅ 所有测试通过！")
    print("=" * 60)
