import pytest
from fastapi.testclient import TestClient
from app.database import init_db, get_api_key
from app.llm_gateway import PROVIDERS
from app.main import app

init_db()
client = TestClient(app)

@pytest.mark.parametrize("provider_slug", list(PROVIDERS.keys()))
def test_live_provider_connection(provider_slug):
    cfg = PROVIDERS[provider_slug]
    saved_key = get_api_key(provider_slug)

    if not saved_key:
        pytest.skip(f"Пропущен {provider_slug}: ключ не добавлен в БД")

    r = client.post("/api/chat/send", json={
        "project_name": "LiveAudit",
        "provider": provider_slug,
        "model": cfg["default_model"],
        "message": "Ответь одним словом: ОК",
        "ui_level": "pro"
    })
    if r.status_code == 502 and any(k in r.text for k in (
        "402", "403", "401", "400", "All connection attempts failed",
        "User location is not supported", "Invalid API Key",
        "Missing Authentication header", "security policy", "Forbidden",
        "ConnectError", "Сетевая ошибка",
    )):
        pytest.skip(f"Пропущен {provider_slug}: внешнее ограничение (регион/ключ/прокси)")

    assert r.status_code == 200, f"Провайдер {provider_slug} ({cfg['default_model']}) НЕ ОТВЕТИЛ: {r.text}"
    reply = r.json().get("reply", "").strip()
    assert len(reply) > 0, f"Провайдер {provider_slug} вернул пустой текст"
    print(f"\n[{provider_slug}] ЖИВОЙ ОТВЕТ: {reply}")
