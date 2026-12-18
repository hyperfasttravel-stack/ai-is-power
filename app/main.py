from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.database import (
    register_or_login_user,
    set_user_plan,
    check_and_increment_usage,
    init_db,
    list_models,
    consume_quota,
    reset_quota,
    save_api_key,
    get_api_key,
    list_saved_providers,
    add_chat_message,
    get_chat_history,
    clear_chat_history,
    list_branches,
    create_branch,
    delete_branch,
)
from app.compressor import optimize_prompt
from app.state_builder import generate_project_state_md
from app.llm_gateway import PROVIDERS, ask_llm

class OptimizeRequest(BaseModel):
    task: str = Field(..., min_length=1)
    code: str = ""
    lang: str = "python"
    mode: str = "minify"
    ui_level: str = "new"
    keep_function: str | None = None

class ProjectStateRequest(BaseModel):
    project_name: str = Field(..., min_length=1)
    stack: str = ""
    done_items: str = ""
    current_step: str = Field(..., min_length=1)
    known_errors: str = ""
    file_tree: str = ""

class SaveKeyRequest(BaseModel):
    provider: str
    api_key: str

class ChatRequest(BaseModel):
    user_email: str | None = None
    project_name: str = "Default"
    branch_id: int = 1
    provider: str = "github"
    model: str | None = None
    message: str = Field(..., min_length=1)
    code: str = ""
    lang: str = "auto"
    compress_mode: str = "minify"
    ui_level: str = "new"
    proxy_url: str | None = None

class AutoStateRequest(BaseModel):
    project_name: str = "Default"
    branch_id: int = 1
    provider: str = "github"
    model: str | None = None
    proxy_url: str | None = None

class AuthRequest(BaseModel):
    email: str = Field(..., min_length=4)
    password: str = Field(..., min_length=3)

class PlanRequest(BaseModel):
    email: str
    plan: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="AIisPower API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "AIisPower"}

@app.get("/api/models")
def api_get_models():
    models = list_models()
    return {
        "rf": [m for m in models if m["access_zone"] == "rf"],
        "vpn": [m for m in models if m["access_zone"] == "vpn"],
        "all": models,
    }

@app.post("/api/models/{slug}/use")
def api_use_model(slug: str):
    updated = consume_quota(slug)
    if not updated:
        raise HTTPException(status_code=404, detail="Модель не найдена")
    return updated

@app.post("/api/models/{slug}/reset")
def api_reset_model(slug: str):
    updated = reset_quota(slug)
    if not updated:
        raise HTTPException(status_code=404, detail="Модель не найдена")
    return updated

@app.post("/api/optimize")
def api_optimize(req: OptimizeRequest):
    return optimize_prompt(
        task=req.task,
        code=req.code,
        lang=req.lang,
        mode=req.mode,
        ui_level=req.ui_level,
        keep_function=req.keep_function,
    )

@app.post("/api/project-state")
def api_project_state(req: ProjectStateRequest):
    md = generate_project_state_md(
        project_name=req.project_name,
        stack=req.stack,
        done_items=req.done_items,
        current_step=req.current_step,
        known_errors=req.known_errors,
        file_tree=req.file_tree,
    )
    return {"markdown": md, "filename": "PROJECT_STATE.md"}

@app.get("/api/chat/config")
def api_chat_config():
    return {"providers": PROVIDERS, "saved": list_saved_providers()}

@app.post("/api/chat/key")
def api_save_key(req: SaveKeyRequest):
    save_api_key(req.provider, req.api_key)
    return {"saved": True, "providers": list_saved_providers()}

@app.get("/api/chat/history")
def api_get_history(project_name: str = "Default", branch_id: int = 1):
    return {"messages": get_chat_history(project_name, branch_id=branch_id)}

@app.delete("/api/chat/history")
def api_del_history(project_name: str = "Default", branch_id: int = 1):
    clear_chat_history(project_name, branch_id=branch_id)
    return {"cleared": True}

@app.post("/api/chat/send")
async def api_chat_send(req: ChatRequest):
    usage = check_and_increment_usage(req.user_email, bool(req.code.strip()))
    if not usage["allowed"]:
        raise HTTPException(
            status_code=402,
            detail=f"Достигнут дневной лимит тарифа FREE ({usage['used']}/{usage['limit']} сжатий кода). Активируйте PRO для безлимита!"
        )
    if req.proxy_url and req.proxy_url.strip() and usage["plan"] == "free":
        raise HTTPException(
            status_code=402,
            detail="Локальный прокси-маршрутизатор доступен на тарифе PRO. Активируйте PRO (Демо) в шапке сайта!"
        )

    cfg = PROVIDERS.get(req.provider, {})
    key = get_api_key(req.provider)
    if not cfg.get("no_key") and not key:
        raise HTTPException(status_code=400, detail=f"Сначала сохраните бесплатный API-ключ для {req.provider}")
    raw_task = req.message
    raw_code = req.code
    if not raw_code.strip() and any(k in raw_task for k in ("def ", "import ", "class ", "<html", "function ", "const ")):
        lines = raw_task.splitlines()
        code_lines = [l for l in lines if l.lstrip().startswith(("def ", "import ", "from ", "class ", "    ", "\t", "<", "function ", "const ", "return ", "#"))]
        task_lines = [l for l in lines if l not in code_lines]
        if len(code_lines) >= 2:
            raw_task = "\n".join(task_lines).strip() or "Разбери и улучши этот код"
            raw_code = "\n".join(code_lines)

    opt = optimize_prompt(
        task=raw_task,
        code=raw_code,
        lang=req.lang,
        mode=req.compress_mode,
        ui_level=req.ui_level,
    )
    history = get_chat_history(req.project_name, branch_id=req.branch_id, limit=20)
    llm_messages = [
        {
            "role": "system",
            "content": (
                "Ты — AI-ассистент разработчика. Отвечай кратко и по делу на русском. "
                "Если код — только необходимые изменения и короткое пояснение. "
                "Запрещено отвечать одним словом 'ОК'."
            ),
        }
    ]
    if len(history) > 3:
        older = history[:-3]
        summary = "; ".join(
            f"{m['role']}: {(m.get('display_text') or m['content'])[:100]}" for m in older
        )
        llm_messages.append({
            "role": "system",
            "content": f"Контекст проекта «{req.project_name}»: {summary}"
        })
        recent = history[-3:]
    else:
        recent = history

    clean_recent = []
    for i, m in enumerate(recent):
        if m["role"] == "assistant" and m["content"].strip() == "OK":
            if clean_recent and clean_recent[-1]["role"] == "user":
                clean_recent.pop()
            continue
        clean_recent.append({"role": m["role"], "content": m["content"]})

    llm_messages.extend(clean_recent)
    llm_messages.append({"role": "user", "content": opt["final_prompt"]})

    try:
        answer = await ask_llm(req.provider, key, req.model, llm_messages, proxy_url=req.proxy_url)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))

    saved_tokens_est = max(0, opt["saved_chars"] // 3)
    add_chat_message(
        req.project_name,
        "user",
        opt["final_prompt"],
        branch_id=req.branch_id,
        model_slug=req.provider,
        saved_tokens=saved_tokens_est,
        display_text=req.message,
    )
    add_chat_message(req.project_name, "assistant", answer, branch_id=req.branch_id, model_slug=req.model or req.provider, saved_tokens=0, display_text=answer)
    return {
        "reply": answer,
        "saved_chars": opt["saved_chars"],
        "saved_percent": opt["saved_percent"],
        "saved_tokens_est": saved_tokens_est,
        "usage": usage,
    }

@app.post("/api/chat/auto-state")
async def api_chat_auto_state(req: AutoStateRequest):
    history = get_chat_history(req.project_name, branch_id=req.branch_id, limit=30)
    if not history:
        raise HTTPException(status_code=400, detail="История этой ветки пока пуста — сначала пообщайтесь с ИИ")

    cfg = PROVIDERS.get(req.provider, {})
    key = get_api_key(req.provider)
    if not cfg.get("no_key") and not key:
        raise HTTPException(status_code=400, detail=f"Нет ключа для {req.provider}")

    dialog_text = "\n\n".join(f"[{m['role'].upper()}]: {m['content'][:1500]}" for m in history)
    prompt = (
        f"Проанализируй историю нашей работы над проектом «{req.project_name}» и составь готовый Markdown-файл PROJECT_STATE.md.\n"
        "Обязательные разделы:\n"
        "# PROJECT_STATE — [Название]\n"
        "## 1. Суть и стек проекта\n"
        "## 2. Что уже сделано (списком [x])\n"
        "## 3. Где остановились и следующий шаг\n"
        "## 4. Обнаруженные ошибки и нюансы\n"
        "Отвечай ТОЛЬКО содержимым файла Markdown без лишних предисловий.\n\n"
        f"ИСТОРИЯ ДИАЛОГА:\n{dialog_text}"
    )
    try:
        md = await ask_llm(req.provider, key, req.model, [{"role": "user", "content": prompt}], proxy_url=req.proxy_url)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {"markdown": md, "filename": "PROJECT_STATE.md"}

@app.post("/api/auth/login")
def api_auth_login(req: AuthRequest):
    try:
        return register_or_login_user(req.email, req.password)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/api/billing/set-plan")
def api_billing_set_plan(req: PlanRequest):
    user = set_user_plan(req.email, req.plan)
    if not user:
        raise HTTPException(status_code=404, detail="Сначала войдите в аккаунт")
    return user

@app.post("/api/billing/create-payment-preview")
def api_billing_preview():
    return {
        "status": "architecture_ready",
        "provider": "YooKassa + Telegram Bot",
        "message": "Модуль приёма платежей ЮKassa и уведомлений Telegram-бота спроектирован и готов к подключению боевого shopId."
    }
class ProxyTestRequest(BaseModel):
    proxy_url: str

@app.post("/api/proxy/test")
async def api_test_proxy(req: ProxyTestRequest):
    import httpx
    p = req.proxy_url.strip()
    if not p:
        raise HTTPException(status_code=400, detail="Введите адрес прокси (например socks5://127.0.0.1:10808)")
    try:
        async with httpx.AsyncClient(proxy=p, timeout=10) as client:
            r = await client.get("https://ifconfig.me/ip", headers={"User-Agent": "curl/8.0"})
            ip_txt = r.text.strip()
            if r.status_code >= 400 or not ip_txt:
                raise RuntimeError(f"HTTP {r.status_code}")
            return {"ok": True, "ip": ip_txt}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Прокси не отвечает: {str(e)[:120]}")

class BranchCreateRequest(BaseModel):
    project_name: str = "Default"
    name: str = "Новая ветка"

@app.get("/api/chat/branches")
def api_get_branches(project_name: str = "Default"):
    return {"branches": list_branches(project_name)}

@app.post("/api/chat/branches")
def api_create_branch(req: BranchCreateRequest):
    return create_branch(req.project_name, req.name)

@app.delete("/api/chat/branches/{branch_id}")
def api_delete_branch(branch_id: int, project_name: str = "Default"):
    delete_branch(branch_id, project_name)
    return {"deleted": True}

app.mount("/", StaticFiles(directory="web", html=True), name="web")
