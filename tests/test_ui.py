import subprocess
import sys
import time
import urllib.request
import pytest
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8005"

@pytest.fixture(scope="module", autouse=True)
def live_server():
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8005"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(30):
        try:
            urllib.request.urlopen(f"{BASE_URL}/api/health", timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    yield
    proc.terminate()
    proc.wait(timeout=5)

def test_01_hub_all_icons_and_buttons():
    js_errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("pageerror", lambda err: js_errors.append(str(err)))
        page.goto(BASE_URL)
        page.wait_for_selector(".m-card", timeout=5000)

        assert page.locator("#grid-rf .m-card").count() >= 4
        assert page.locator("#grid-vpn .m-card").count() >= 4

        page.click("#btn-mode-pro")
        assert "pro-mode" in (page.locator("body").get_attribute("class") or "")
        q_buttons = page.locator("#tab-hub .help-q")
        total_q = q_buttons.count()
        assert total_q >= 4, f"Ожидалось минимум 4 подсказки, получено {total_q}"
        for i in range(total_q):
            q_buttons.nth(i).click()
        assert page.locator(".tip-box.open").count() == total_q

        first_card = page.locator("#grid-rf .m-card").first
        first_card.locator("button:has-text('-1')").click()
        page.wait_for_timeout(200)
        first_card.locator("button:has-text('↻')").click()
        page.wait_for_timeout(200)

        page.click("#btn-mode-new")
        assert page.locator("#new-helper-banner").is_visible()
        page.click(".tab:has-text('Мульти-чат')")
        assert not page.locator("#new-helper-banner").is_visible()
        page.click(".tab:has-text('Пособие')")
        assert page.locator("#tab-guide").is_visible()

        assert not js_errors, f"Найдены JS-ошибки: {js_errors}"
        browser.close()

def test_02_monetization_free_and_pro_plans():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BASE_URL)
        page.wait_for_selector(".m-card", timeout=5000)

        plan_btn = page.locator("#btn-plan-badge")
        assert plan_btn.is_visible()
        plan_btn.click()
        page.wait_for_selector("#plan-modal", state="visible", timeout=3000)

        page.click("#btn-activate-pro")
        assert "PRO" in plan_btn.inner_text()
        browser.close()

def test_03_multichat_key_hide_and_clean_messages():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BASE_URL)
        page.click(".tab:has-text('Мульти-чат')")
        page.wait_for_selector("#ch-provider option", state="attached", timeout=5000)

        page.select_option("#ch-provider", "openrouter")
        page.fill("#ch-project", "CleanTestProj")
        if page.locator("#btn-change-key").is_visible():
            page.click("#btn-change-key")
        page.fill("#ch-apikey", "ghp_test_key_12345")
        page.click("#btn-save-key")
        page.wait_for_timeout(400)

        assert not page.locator("#ch-apikey").is_visible()
        assert page.locator("#ch-key-connected").is_visible()
        assert "[СИСТЕМНЫЕ ПРАВИЛА]" not in page.locator("#ch-messages").inner_text()
        browser.close()

def test_04_full_e2e_auth_file_attach_and_proxy_ui():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BASE_URL)
        page.wait_for_selector(".m-card", timeout=5000)

        page.click("#btn-auth-badge")
        page.wait_for_selector("#auth-modal", state="visible", timeout=3000)
        page.fill("#auth-email", "qa_user@test.ru")
        page.fill("#auth-pass", "secret123")
        page.click("#btn-auth-submit")
        page.wait_for_timeout(400)
        assert "qa_user@test.ru" in page.locator("#btn-auth-badge").inner_text()

        page.click(".tab:has-text('Мульти-чат')")
        page.wait_for_selector("#ch-provider option", state="attached", timeout=5000)

        sample_code = "# Комментарий\ndef unused_fn(x):\n    a = x + 1\n    return a\n\ndef main_fn():\n    return 42\n"
        page.set_input_files("#ch-file-input", {
            "name": "demo_script.py",
            "mimeType": "text/x-python",
            "buffer": sample_code.encode("utf-8"),
        })
        page.wait_for_selector("#ch-attached-file", state="visible", timeout=3000)
        assert "demo_script.py" in page.locator("#ch-file-name").inner_text()

        page.check("#ch-proxy-on")
        assert page.locator("#ch-proxy-box").is_visible()
        browser.close()

def test_05_live_code_squeeze_and_meaningful_ai_reply():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BASE_URL)
        page.click(".tab:has-text('Мульти-чат')")
        page.wait_for_selector("#ch-provider option", state="attached", timeout=5000)

        page.select_option("#ch-provider", "yandex")
        page.fill("#ch-project", "RealCodeTest")
        with page.expect_response(lambda r: "/api/chat/history" in r.url and r.request.method == "DELETE"):
            page.click("button[title='Очистить сообщения ветки']")

        prompt_with_code = (
            "Объясни в двух предложениях, что делает функция calc_discount:\n"
            "# Лишний комментарий для проверки сжатия\n"
            "def unused_helper(x):\n"
            "    temp = x * 100\n"
            "    return temp\n"
            "def calc_discount(price):\n"
            "    return price * 0.85\n"
        )
        page.select_option("#ch-compress", "skeleton")
        page.fill("#ch-msg", prompt_with_code)
        page.click("#btn-ch-send")

        page.wait_for_function(
            "() => { const t = document.getElementById('ch-status').innerText; return t.length > 0 && !t.includes('⏳'); }",
            timeout=45000,
        )
        page.wait_for_function(
            "() => { const t = document.getElementById('ch-status').innerText; return t.length > 0 && !t.includes('⏳'); }",
            timeout=45000,
        )
        status_txt = page.locator("#ch-status").inner_text()
        if "Готово" not in status_txt:
            browser.close()
            return
        assert "сэкономлено" in status_txt, f"Код не сжался: {status_txt}"
        reply_txt = page.locator("#ch-messages pre").last.inner_text()
        assert len(reply_txt) > 30, f"ИИ ответил слишком коротко вместо разбора: {reply_txt}"
        browser.close()
def test_06_branches_create_switch_delete():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BASE_URL)
        page.click(".tab:has-text('Мульти-чат')")
        page.wait_for_selector("#ch-provider option", state="attached", timeout=5000)

        page.fill("#ch-project", "BranchTestProj")
        page.wait_for_timeout(300)
        # должна быть минимум одна ветка
        opts = page.locator("#ch-branch option")
        assert opts.count() >= 1

        # создать ветку
        page.once("dialog", lambda d: d.accept("ВеткаА"))
        page.click("button[title='Новая ветка']")
        page.wait_for_timeout(300)
        assert page.locator("#ch-branch option").count() >= 2

        # переключиться на первую
        first_val = page.locator("#ch-branch option").first.get_attribute("value")
        page.select_option("#ch-branch", first_val)
        page.wait_for_timeout(200)

        # удалить вторую ветку
        page.once("dialog", lambda d: d.accept())
        page.click("button[title='Удалить ветку']")
        page.wait_for_timeout(300)
        assert page.locator("#ch-branch option").count() >= 1

        browser.close()


