import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "ai_power.db"

def main():
    if not DB_PATH.exists():
        print("База не найдена:", DB_PATH)
        return
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.execute(
            "DELETE FROM chat_history WHERE project_name LIKE 'LoadTest_%'"
        )
        deleted = cur.rowcount
        conn.commit()
    print(f"Удалено записей: {deleted}")
    print("Тестовые проекты LoadTest_* удалены из chat_history.")

if __name__ == "__main__":
    main()