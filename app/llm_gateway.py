import asyncio
import re
import httpx

PROVIDERS = {
    "yandex": {
        "title": "🟢 Yandex Cloud AI (Без прокси/ВПН, напрямую в РФ)",
        "url": "https://" + "llm.api.cloud.yandex." + "net/v1/chat/completions",
        "no_key": False,
        "how_to_get": "Работает в РФ без прокси! console.yandex.cloud -> Сервисный аккаунт с ролью ai.languageModels.user -> API-ключ. Формат: ID_каталога:API_ключ",
        "default_model": "yandexgpt-lite/latest",
        "models": ["yandexgpt-lite/latest", "yandexgpt/latest", "qwen3-235b-a22b-fp8/latest", "deepseek-v32/latest"],
    },
    "gemini": {
        "title": "🌐 Google AI Studio (Через прокси, бесплатный ключ без карты)",
        "url": "https://" + "generativelanguage.googleapis." + "com/v1beta/openai/chat/completions",
        "no_key": False,
        "how_to_get": "Включите Системный прокси в Nekoray на 1 мин -> https://google.com -> Create API key (карта не нужна).",
        "default_model": "gemini-3.5-flash-lite",
        "models": ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-pro-preview"],
    },
    "groq": {
        "title": "🌐 Groq Cloud (Через прокси, бесплатный ключ, ответ за 0.3 сек)",
        "url": "https://" + "api.groq." + "com/openai/v1/chat/completions",
        "no_key": False,
        "how_to_get": "Включите Системный прокси в Nekoray на 1 мин -> https://groq.com -> Create API Key.",
        "default_model": "llama-3.1-8b-instant",
        "models": ["llama-3.1-8b-instant", "meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3-32b"],
    },
    "openrouter": {
        "title": "🌐 OpenRouter :free (Через прокси, DeepSeek R1 / Qwen Coder)",
        "url": "https://" + "openrouter." + "ai/api/v1/chat/completions",
        "no_key": False,
        "how_to_get": "Включите Системный прокси в Nekoray на 1 мин -> openrouter.ai/keys -> Create Key.",
        "default_model": "qwen/qwen-2.5-coder-32b-instruct:free",
        "models": ["qwen/qwen-2.5-coder-32b-instruct:free", "deepseek/deepseek-r1:free", "meta-llama/llama-3.3-70b-instruct:free"],
    },
}

async def ask_llm(
    provider: str,
    api_key: str,
    model: str | None,
    messages: list[dict],
    proxy_url: str | None = None,
) -> str:
    cfg = PROVIDERS.get(provider)
    if not cfg:
        raise ValueError("Неизвестный провайдер API")
    if not cfg.get("no_key") and not api_key.strip():
        raise ValueError("Сначала вставьте и сохраните бесплатный API-ключ для этого провайдера")

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    if not cfg.get("no_key") and api_key.strip():
        headers["Authorization"] = f"Bearer {api_key.strip()}"
    if provider == "openrouter":
        headers["HTTP-Referer"] = "https://" + "github." + "com"
        headers["X-Title"] = "AIisPower"

    chosen_model = (model or cfg["default_model"]).strip()
    allowed_models = cfg.get("models") or []
    if allowed_models and chosen_model not in allowed_models:
        chosen_model = cfg["default_model"]

    if provider == "yandex":
        if ":" not in api_key:
            raise ValueError("Для Yandex Cloud укажите ключ в формате: ID_каталога:API_ключ")
        folder_id, raw_secret = api_key.strip().split(":", 1)
        folder_id = folder_id.strip()
        raw_secret = raw_secret.strip()
        headers["Authorization"] = f"Api-Key {raw_secret}"
        headers["x-folder-id"] = folder_id
        if not chosen_model.startswith("gpt://"):
            chosen_model = f"gpt://{folder_id}/{chosen_model}"

    payload = {
        "model": chosen_model,
        "messages": messages,
        "temperature": 0.5,
        "max_tokens": 800,
    }

    clean_proxy = None if provider == "yandex" else (proxy_url.strip() if proxy_url and proxy_url.strip() else None)
    print(f"[PROXY DEBUG] provider={provider} proxy={clean_proxy} url={cfg['url']}", flush=True)
    client_kwargs = {"timeout": 65, "follow_redirects": True}
    if clean_proxy:
        client_kwargs["proxy"] = clean_proxy
    if provider == "yandex":
        client_kwargs["trust_env"] = False

    async with httpx.AsyncClient(**client_kwargs) as client:
        for attempt in range(2):
            try:
                resp = await client.post(cfg["url"], json=payload, headers=headers)
            except Exception as e:
                print(f"[PROXY ERROR] attempt={attempt} type={type(e).__name__} msg={str(e)[:300]}", flush=True)
                if attempt < 1:
                    await asyncio.sleep(2)
                    continue
                raise RuntimeError(f"Сетевая ошибка ({type(e).__name__}): {str(e)[:300]}")

            if resp.status_code in (402, 429, 502, 503, 504) and attempt < 1:
                m = re.search(r"Retry after (\d+)s", resp.text)
                wait_sec = min(int(m.group(1)) + 1, 50) if m else (3 * (attempt + 1))
                await asyncio.sleep(wait_sec)
                continue
            if resp.status_code == 404 and provider in ("groq", "gemini") and attempt == 0:
                models_url = cfg["url"].replace("/chat/completions", "/models")
                m_resp = await client.get(models_url, headers=headers)
                if m_resp.status_code == 200:
                    m_list = [
                        item["id"].replace("models/", "")
                        for item in m_resp.json().get("data", [])
                        if "id" in item and not any(x in item["id"] for x in ("whisper", "tts", "embedding", "imagen"))
                    ]
                    if m_list:
                        payload["model"] = m_list[0]
                        continue
                m = re.search(r"Retry after (\d+)s", resp.text)
                wait_sec = min(int(m.group(1)) + 1, 50) if m else (3 * (attempt + 1))
                await asyncio.sleep(wait_sec)
                continue
            if resp.status_code >= 400:
                raise RuntimeError(f"Ошибка API ({resp.status_code}): {resp.text[:250]}")
            if not resp.text.strip():
                raise RuntimeError(f"Сервер вернул пустой ответ (HTTP {resp.status_code}).")
            try:
                data = resp.json()
                reply_text = data["choices"][0]["message"]["content"]
            except Exception:
                return resp.text.strip()
            cleaned = (reply_text or "").strip().strip(".!").upper()
            if cleaned in ("OK", "ОК", "OKAY", "OK."):
                raise RuntimeError(
                    "Шлюз вернул заглушку 'OK'. Попробуйте другую модель или проверьте права ключа."
                )
            return reply_text
        for attempt in range(2):
            try:
                resp = await client.post(cfg["url"], json=payload, headers=headers)
            except Exception as e:
                print(f"[PROXY ERROR] attempt={attempt} type={type(e).__name__} msg={str(e)[:300]}", flush=True)
                if attempt < 1:
                    await asyncio.sleep(2)
                    continue
                raise RuntimeError(f"Сетевая ошибка ({type(e).__name__}): {str(e)[:300]}")
            except Exception as e:
                print(f"[PROXY ERROR] attempt={attempt} type={type(e).__name__} msg={str(e)[:300]}", flush=True)
                if attempt < 1:
                    await asyncio.sleep(2)
                    continue
                raise RuntimeError(f"Сетевая ошибка ({type(e).__name__}): {str(e)[:300]}")
            try:
                resp = await client.post(cfg["url"], json=payload, headers=headers)
            except Exception as e:
                if attempt < 1:
                    await asyncio.sleep(2)
                    continue
                raise RuntimeError(f"Сетевая ошибка: {str(e)[:200]}")
            if resp.status_code in (402, 429, 502, 503, 504) and attempt < 1:
                m = re.search(r"Retry after (\d+)s", resp.text)
                wait_sec = min(int(m.group(1)) + 1, 50) if m else (3 * (attempt + 1))
                await asyncio.sleep(wait_sec)
                continue
            if resp.status_code == 404 and provider in ("groq", "gemini") and attempt == 0:
                models_url = cfg["url"].replace("/chat/completions", "/models")
                m_resp = await client.get(models_url, headers=headers)
                if m_resp.status_code == 200:
                    m_list = [
                        item["id"].replace("models/", "")
                        for item in m_resp.json().get("data", [])
                        if "id" in item and not any(x in item["id"] for x in ("whisper", "tts", "embedding", "imagen"))
                    ]
                    if m_list:
                        payload["model"] = m_list[0]
                        continue
                m = re.search(r"Retry after (\d+)s", resp.text)
                wait_sec = min(int(m.group(1)) + 1, 50) if m else (3 * (attempt + 1))
                await asyncio.sleep(wait_sec)
                continue
            if resp.status_code >= 400:
                raise RuntimeError(f"Ошибка API ({resp.status_code}): {resp.text[:250]}")
            if not resp.text.strip():
                raise RuntimeError(f"Сервер вернул пустой ответ (HTTP {resp.status_code}).")
            try:
                data = resp.json()
                reply_text = data["choices"][0]["message"]["content"]
            except Exception:
                return resp.text.strip()
            cleaned = (reply_text or "").strip().strip(".!").upper()
            if cleaned in ("OK", "ОК", "OKAY", "OK."):
                raise RuntimeError(
                    "Шлюз вернул заглушку 'OK'. Попробуйте другую модель или проверьте права ключа."
                )
            return reply_text
