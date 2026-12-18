from fastapi.testclient import TestClient
from app.database import init_db
from app.main import app

init_db()
client = TestClient(app)

def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["app"] == "AIisPower"

def test_models_split_rf_and_vpn():
    r = client.get("/api/models")
    assert r.status_code == 200
    data = r.json()
    assert len(data["rf"]) >= 4
    assert len(data["vpn"]) >= 3
    assert all(m["tip_new"] and m["tip_pro"] for m in data["all"])

def test_quota_consume_and_reset():
    client.post("/api/models/claude/reset")
    r1 = client.post("/api/models/claude/use")
    assert r1.status_code == 200
    body = r1.json()
    assert body["quota_left"] == body["quota_limit"] - 1
    assert body["reset_at"] is not None

    r2 = client.post("/api/models/claude/reset")
    assert r2.json()["quota_left"] == body["quota_limit"]

SAMPLE_PY = """
# Комментарий 1
def heavy_func(a, b):
    x = a + b
    y = x * 2
    z = y - 1
    return z

def target_func(name):
    # Нужная функция
    return f"Hello, {name}"
"""


def test_minify_reduces_size():
    r = client.post("/api/optimize", json={
        "task": "Поправь target_func",
        "code": SAMPLE_PY,
        "lang": "python",
        "mode": "minify",
        "ui_level": "new"
    })
    assert r.status_code == 200
    data = r.json()
    assert data["saved_chars"] > 0
    assert "РЕЖИМ ДЛЯ НОВИЧКА" in data["final_prompt"]


def test_ast_skeleton_keeps_target_function():
    r = client.post("/api/optimize", json={
        "task": "Оптимизируй target_func",
        "code": SAMPLE_PY,
        "lang": "python",
        "mode": "skeleton",
        "ui_level": "pro",
        "keep_function": "target_func"
    })
    assert r.status_code == 200
    data = r.json()
    assert "скрыто" in data["processed_code"]
    assert 'return f"Hello, {name}"' in data["processed_code"]
    assert "РЕЖИМ PRO" in data["final_prompt"]


def test_project_state_generator():
    r = client.post("/api/project-state", json={
        "project_name": "AIisPower",
        "stack": "FastAPI + SQLite + AST",
        "done_items": "Создана БД\nДобавлен парсер AST",
        "current_step": "Делаем фронтенд NEW / PRO",
        "known_errors": "Нет"
    })
    assert r.status_code == 200
    md = r.json()["markdown"]
    assert "# PROJECT_STATE — AIisPower" in md
    assert "- [x] Создана БД" in md

def test_chat_config_and_key_storage():
    r_cfg = client.get("/api/chat/config")
    assert r_cfg.status_code == 200
    providers = r_cfg.json()["providers"]
    assert "yandex" in providers
    assert "openrouter" in providers

    r_key = client.post("/api/chat/key", json={"provider": "openrouter", "api_key": "test_dummy_token"})
    assert r_key.status_code == 200
    assert "openrouter" in r_key.json()["providers"]

    r_hist = client.get("/api/chat/history?project_name=TestProj")
    assert r_hist.status_code == 200

from app.database import register_or_login_user, set_user_plan, save_api_key

def test_proxy_requires_pro_plan():
    register_or_login_user("proxy_tester@test.ru", "12345")
    user = set_user_plan("proxy_tester@test.ru", "free")
    assert user["plan"] == "free"
    save_api_key("github", "dummy_token")

    r_free = client.post("/api/chat/send", json={
        "project_name": "ProxyTest",
        "provider": "github",
        "message": "Hi",
        "proxy_url": "socks5://127.0.0.1:1080",
        "user_email": "proxy_tester@test.ru"
    })
    assert r_free.status_code == 402
    assert "PRO" in r_free.json()["detail"]

    updated = set_user_plan("proxy_tester@test.ru", "pro")
    assert updated["plan"] == "pro"
def test_branches_crud_api():
    client.post("/api/chat/branches", json={"project_name": "ApiBranchTest", "name": "main"})
    r = client.get("/api/chat/branches?project_name=ApiBranchTest")
    assert r.status_code == 200
    branches = r.json()["branches"]
    assert any(b["name"] == "main" for b in branches)

    created = client.post("/api/chat/branches", json={"project_name": "ApiBranchTest", "name": "feature"}).json()
    assert created["id"]

    r2 = client.get("/api/chat/branches?project_name=ApiBranchTest")
    assert any(b["name"] == "feature" for b in r2.json()["branches"])

    client.delete(f"/api/chat/branches/{created['id']}?project_name=ApiBranchTest")
    r3 = client.get("/api/chat/branches?project_name=ApiBranchTest")
    assert not any(b["name"] == "feature" for b in r3.json()["branches"])
