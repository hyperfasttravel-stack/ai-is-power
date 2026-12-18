from datetime import datetime


def generate_project_state_md(
    project_name: str,
    stack: str,
    done_items: str,
    current_step: str,
    known_errors: str = "",
    file_tree: str = "",
) -> str:
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
    done_lines = [
        f"- [x] {line.strip().lstrip('-*• ')}"
        for line in done_items.splitlines()
        if line.strip()
    ]
    done_block = "\n".join(done_lines) if done_lines else "- [x] Базовый каркас инициализирован"

    errors_block = known_errors.strip() if known_errors.strip() else "Критических ошибок на текущем шаге нет."
    tree_block = f"\n## 3. Структура файлов\n```text\n{file_tree.strip()}\n```\n" if file_tree.strip() else ""

    return (
        f"# PROJECT_STATE — {project_name.strip() or 'Без названия'}\n"
        f"*Обновлено через AIisPower: {now_str}*\n\n"
        f"## 1. Стек и архитектура\n"
        f"{stack.strip() or 'Python / FastAPI / HTML / JS'}\n\n"
        f"## 2. Что уже реализовано\n"
        f"{done_block}\n"
        f"{tree_block}\n"
        f"## 4. Где остановились и следующий шаг\n"
        f"{current_step.strip()}\n\n"
        f"## 5. Текущие ошибки / ограничения\n"
        f"{errors_block}\n\n"
        f"---\n"
        f"*Инструкция для следующей ИИ: изучи этот паспорт проекта и продолжай строго с пункта 4, не переписывая рабочие модули из пункта 2.*\n"
    )
