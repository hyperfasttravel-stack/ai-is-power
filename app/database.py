import hashlib
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "ai_power.db"

DEFAULT_MODELS = [
    {
        "slug": "google-ai-search",
        "name": "Google Поиск (Режим ИИ)",
        "access_zone": "vpn",
        "provider_type": "web",
        "quota_limit": 50,
        "reset_hours": 24,
        "best_for": "Бесплатный ИИ-поиск и ответы прямо в браузере без ключей",
        "tip_new": "Работает бесплатно без регистрации ключей (с ВПН). Отлично подходит для быстрых вопросов, поиска документации и проверки кода.",
        "tip_pro": "Бесплатный веб-поиск с генерацией ответов на базе Gemini без расхода API-квот.",
        "url": "https://" + "aistudio.google." + "com"
    },
    {
        "slug": "deepseek",
        "name": "DeepSeek (Chat / R1)",
        "access_zone": "rf",
        "provider_type": "web",
        "quota_limit": 15,
        "reset_hours": 24,
        "best_for": "Проектирование архитектуры, логика БД и сложные алгоритмы",
        "tip_new": "Очень хорошо думает над структурой проекта и базами данных, но бесплатный лимит сейчас урезан. Используй в начале проекта для плана, а мелкую вёрстку делай в других ИИ.",
        "tip_pro": "Режим R1 силён в декомпозиции и SQL-схемах. Экономь лимит за счёт предварительного AST-сжатия контекста.",
        "url": "https://chat.deepseek.com"
    },
    {
        "slug": "qwen",
        "name": "Qwen (Alibaba DashScope)",
        "access_zone": "rf",
        "provider_type": "api",
        "quota_limit": 50,
        "reset_hours": 24,
        "best_for": "Код, рефакторинг и объяснения на русском без ВПН",
        "tip_new": "Работает из РФ напрямую, без прокси. Отлично пишет код и объясняет пошагово.",
        "tip_pro": "Qwen Coder Plus — сильный кодогенератор. Доступен по API-ключу DashScope.",
        "url": "https://dashscope.aliyuncs.com"
    },
    {
        "slug": "gigachat",
        "name": "GigaChat / YandexGPT",
        "access_zone": "rf",
        "provider_type": "web",
        "quota_limit": 40,
        "reset_hours": 24,
        "best_for": "Тексты, README.md, регулярные выражения и базовый SQL без ВПН",
        "tip_new": "Всегда работают в РФ без ограничений. Отлично подходят, чтобы оформить описание проекта на GitHub или проверить простую регулярку, не тратя лимиты кодовых ИИ.",
        "tip_pro": "Надёжный резерв без ВПН для документации, регулярок и рутинных текстовых задач.",
        "url": "https://giga.chat"
    },
    {
        "slug": "openrouter-free",
        "name": "OpenRouter (:free модели)",
        "access_zone": "vpn",
        "provider_type": "api",
        "quota_limit": 50,
        "reset_hours": 24,
        "best_for": "Единый бесплатный API-шлюз ко десяткам открытых моделей (с ВПН)",
        "tip_new": "Единый ключ, который даёт доступ к бесплатным версиям Qwen, DeepSeek, Llama и Mistral (в РФ требуется ВПН).",
        "tip_pro": "Агрегатор OpenAI-совместимого API. Модели с суффиксом :free не расходуют баланс.",
        "url": "https://openrouter.ai"
    },
    {
        "slug": "gemini",
        "name": "Google Gemini / AI Studio",
        "access_zone": "vpn",
        "provider_type": "web_and_api",
        "quota_limit": 60,
        "reset_hours": 24,
        "best_for": "Огромные файлы кода целиком, скриншоты ошибок и сквозная отладка",
        "tip_new": "Главный лидер по объёму памяти (контекста) и бесплатным лимитам. Сюда можно загружать длинные файлы целиком и скрины с ошибками — он видит весь проект сразу.",
        "tip_pro": "Контекст 1M+ токенов, мультимодальность и бесплатный API-тир в Google AI Studio.",
        "url": "https://aistudio.google.com"
    },
    {
        "slug": "claude",
        "name": "Claude (Anthropic)",
        "access_zone": "vpn",
        "provider_type": "web",
        "quota_limit": 8,
        "reset_hours": 5,
        "best_for": "Самый чистый код, сложный рефакторинг и поиск хитрых багов",
        "tip_new": "Пишет очень аккуратный и рабочий код, но бесплатных сообщений мало (сброс каждые 5 часов). Обязательно сжимай код перед отправкой сюда!",
        "tip_pro": "Эталонное качество генерации кода. Жесткий 5-часовой лимит — использовать с минифицированным контекстом.",
        "url": "https://claude.ai"
    },
    {
        "slug": "chatgpt",
        "name": "ChatGPT (OpenAI)",
        "access_zone": "vpn",
        "provider_type": "web",
        "quota_limit": 15,
        "reset_hours": 3,
        "best_for": "Быстрый старт идеи, объяснение сложных тем и прототипирование",
        "tip_new": "Универсальный помощник: хорошо объясняет непонятные ошибки простым языком и помогает быстро набросать структуру нового скрипта.",
        "tip_pro": "Универсальный ассистент для быстрого прототипирования, брейншторма и генерации тестов.",
        "url": "https://chatgpt.com"
    },
    {
        "slug": "groq",
        "name": "Groq Cloud (Ultra-Fast API)",
        "access_zone": "vpn",
        "provider_type": "api",
        "quota_limit": 100,
        "reset_hours": 24,
        "best_for": "Мгновенные ответы за 0.3 секунды в нашем встроенном чате",
        "tip_new": "Бесплатный API-ключ, который отвечает почти мгновенно. Идеален для быстрых правок прямо внутри AIisPower.",
        "tip_pro": "LPU-инференс со скоростью 500+ токенов/сек. Высокий бесплатный дневной лимит.",
        "url": "https://console.groq.com"
    }
]

def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_branches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_name TEXT NOT NULL DEFAULT 'Default',
                name TEXT NOT NULL DEFAULT 'Основная ветка',
                created_at TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                provider TEXT PRIMARY KEY,
                api_key TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_name TEXT NOT NULL DEFAULT 'Default',
                branch_id INTEGER DEFAULT 1,
                role TEXT NOT NULL,
                model_slug TEXT,
                content TEXT NOT NULL,
                display_text TEXT DEFAULT '',
                saved_tokens INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                plan TEXT NOT NULL DEFAULT 'free',
                daily_compress_used INTEGER NOT NULL DEFAULT 0,
                last_usage_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_models (
                slug TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                access_zone TEXT NOT NULL,
                provider_type TEXT NOT NULL,
                quota_limit INTEGER NOT NULL,
                quota_left INTEGER NOT NULL,
                reset_hours INTEGER NOT NULL,
                reset_at TEXT,
                best_for TEXT,
                tip_new TEXT,
                tip_pro TEXT,
                url TEXT
            )
        """)

        # Миграции для уже существующих БД
        cols_history = [r["name"] for r in conn.execute("PRAGMA table_info(chat_history)").fetchall()]
        if "branch_id" not in cols_history:
            conn.execute("ALTER TABLE chat_history ADD COLUMN branch_id INTEGER DEFAULT 1")
        if "display_text" not in cols_history:
            conn.execute("ALTER TABLE chat_history ADD COLUMN display_text TEXT DEFAULT ''")

        cols_branch = [r["name"] for r in conn.execute("PRAGMA table_info(chat_branches)").fetchall()]
        if "branch_name" in cols_branch and "name" not in cols_branch:
            conn.execute("ALTER TABLE chat_branches RENAME COLUMN branch_name TO name")
        if "is_active" not in cols_branch:
            conn.execute("ALTER TABLE chat_branches ADD COLUMN is_active INTEGER DEFAULT 1")

        # Ветка по умолчанию для Default, если её нет
        conn.execute("""
            INSERT INTO chat_branches (project_name, name, created_at, is_active)
            SELECT 'Default', 'main', datetime('now'), 1
            WHERE NOT EXISTS (
                SELECT 1 FROM chat_branches WHERE project_name = 'Default' AND name = 'main'
            )
        """)

        conn.execute("UPDATE ai_models SET access_zone = 'vpn' WHERE slug = 'openrouter-free'")

        for m in DEFAULT_MODELS:
            conn.execute("""
                INSERT OR IGNORE INTO ai_models
                (slug, name, access_zone, provider_type, quota_limit, quota_left, reset_hours, reset_at, best_for, tip_new, tip_pro, url)
                VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?)
            """, (
                m["slug"], m["name"], m["access_zone"], m["provider_type"],
                m["quota_limit"], m["quota_limit"], m["reset_hours"],
                m["best_for"], m["tip_new"], m["tip_pro"], m["url"]
            ))

def list_models(db_path: Path = DB_PATH) -> list[dict]:
    now = datetime.now(timezone.utc)
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM ai_models").fetchall()
        result = []
        for r in rows:
            item = dict(r)
            if item["reset_at"]:
                reset_dt = datetime.fromisoformat(item["reset_at"])
                if now >= reset_dt:
                    conn.execute(
                        "UPDATE ai_models SET quota_left = quota_limit, reset_at = NULL WHERE slug = ?",
                        (item["slug"],)
                    )
                    item["quota_left"] = item["quota_limit"]
                    item["reset_at"] = None
            result.append(item)
        return result

def consume_quota(slug: str, db_path: Path = DB_PATH) -> dict | None:
    now = datetime.now(timezone.utc)
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM ai_models WHERE slug = ?", (slug,)).fetchone()
        if not row:
            return None
        item = dict(row)
        new_left = max(0, item["quota_left"] - 1)
        reset_at = item["reset_at"] or (now + timedelta(hours=item["reset_hours"])).isoformat()
        conn.execute(
            "UPDATE ai_models SET quota_left = ?, reset_at = ? WHERE slug = ?",
            (new_left, reset_at, slug)
        )
        item["quota_left"] = new_left
        item["reset_at"] = reset_at
        return item

def reset_quota(slug: str, db_path: Path = DB_PATH) -> dict | None:
    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE ai_models SET quota_left = quota_limit, reset_at = NULL WHERE slug = ?",
            (slug,)
        )
        row = conn.execute("SELECT * FROM ai_models WHERE slug = ?", (slug,)).fetchone()
        return dict(row) if row else None

def save_api_key(provider: str, api_key: str, db_path: Path = DB_PATH) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        conn.execute("""
            INSERT INTO api_keys (provider, api_key, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(provider) DO UPDATE SET api_key=excluded.api_key, updated_at=excluded.updated_at
        """, (provider.strip(), api_key.strip(), now))

def get_api_key(provider: str, db_path: Path = DB_PATH) -> str:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT api_key FROM api_keys WHERE provider = ?", (provider.strip(),)).fetchone()
        return row["api_key"] if row else ""

def list_saved_providers(db_path: Path = DB_PATH) -> list[str]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT provider FROM api_keys WHERE api_key != ''").fetchall()
        return [r["provider"] for r in rows]

def add_chat_message(
    project_name: str,
    role: str,
    content: str,
    branch_id: int = 1,
    model_slug: str = "",
    saved_tokens: int = 0,
    display_text: str = "",
    db_path: Path = DB_PATH,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        conn.execute("""
            INSERT INTO chat_history (project_name, branch_id, role, model_slug, content, display_text, saved_tokens, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            project_name.strip() or "Default",
            branch_id,
            role,
            model_slug,
            content,
            display_text or content,
            saved_tokens,
            now,
        ))

def get_chat_history(project_name: str = "Default", branch_id: int = 1, limit: int = 30, db_path: Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute("""
            SELECT id, project_name, branch_id, role, model_slug, content, display_text, saved_tokens, created_at
            FROM chat_history
            WHERE project_name = ? AND branch_id = ?
            ORDER BY id DESC LIMIT ?
        """, (project_name.strip() or "Default", branch_id, limit)).fetchall()
        res = []
        for r in reversed(rows):
            d = dict(r)
            if not d.get("display_text"):
                d["display_text"] = d["content"]
            res.append(d)
        return res

def clear_chat_history(project_name: str = "Default", branch_id: int = 1, db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute("DELETE FROM chat_history WHERE project_name = ? AND branch_id = ?", (project_name.strip() or "Default", branch_id))

def _hash_pw(pw: str) -> str:
    return hashlib.sha256(f"aiispower_salt_{pw}".encode("utf-8")).hexdigest()

def register_or_login_user(email: str, password: str, db_path: Path = DB_PATH) -> dict:
    clean_email = email.strip().lower()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc).isoformat()
    pw_h = _hash_pw(password)

    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
        if row:
            user = dict(row)
            if user["password_hash"] != pw_h:
                raise ValueError("Неверный пароль для этого email")
            if user["last_usage_date"] != today:
                conn.execute("UPDATE users SET daily_compress_used = 0, last_usage_date = ? WHERE id = ?", (today, user["id"]))
                user["daily_compress_used"] = 0
            return {k: v for k, v in user.items() if k != "password_hash"}

        conn.execute("""
            INSERT INTO users (email, password_hash, plan, daily_compress_used, last_usage_date, created_at)
            VALUES (?, ?, 'free', 0, ?, ?)
        """, (clean_email, pw_h, today, now))
        new_row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
        return {k: v for k, v in dict(new_row).items() if k != "password_hash"}

def set_user_plan(email: str, plan: str, db_path: Path = DB_PATH) -> dict | None:
    clean_email = email.strip().lower()
    with get_conn(db_path) as conn:
        conn.execute("UPDATE users SET plan = ? WHERE email = ?", (plan, clean_email))
        row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
        return {k: v for k, v in dict(row).items() if k != "password_hash"} if row else None

def check_and_increment_usage(email: str | None, has_code: bool, db_path: Path = DB_PATH) -> dict:
    if not email:
        return {"allowed": True, "plan": "guest", "used": 0, "limit": 5}
    clean_email = email.strip().lower()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
        if not row:
            return {"allowed": True, "plan": "free", "used": 0, "limit": 5}
        user = dict(row)
        used = 0 if user["last_usage_date"] != today else user["daily_compress_used"]
        if user["plan"] == "free" and has_code and used >= 5:
            return {"allowed": False, "plan": "free", "used": used, "limit": 5}
        new_used = used + (1 if has_code else 0)
        conn.execute(
            "UPDATE users SET daily_compress_used = ?, last_usage_date = ? WHERE id = ?",
            (new_used, today, user["id"])
        )
        return {"allowed": True, "plan": user["plan"], "used": new_used, "limit": 9999 if user["plan"] == "pro" else 5}


def list_branches(project_name: str = "Default", db_path: Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, name FROM chat_branches WHERE project_name = ? ORDER BY id",
            (project_name.strip() or "Default",)
        ).fetchall()
        return [dict(r) for r in rows]


def create_branch(project_name: str = "Default", name: str = "Новая ветка", db_path: Path = DB_PATH) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO chat_branches (project_name, name, created_at) VALUES (?, ?, ?)",
            (project_name.strip() or "Default", name.strip() or "Новая ветка", now)
        )
        return {"id": cur.lastrowid, "name": name, "project_name": project_name}


def delete_branch(branch_id: int, project_name: str = "Default", db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            "DELETE FROM chat_history WHERE project_name = ? AND branch_id = ?",
            (project_name.strip() or "Default", branch_id)
        )
        conn.execute(
            "DELETE FROM chat_branches WHERE id = ? AND project_name = ?",
            (branch_id, project_name.strip() or "Default")
        )
