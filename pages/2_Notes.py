"""Страница 2: Заметки с хранением в SQLite (и опциональной внешней PostgreSQL)."""

from contextlib import closing
from pathlib import Path
import sqlite3

import streamlit as st

from auth import require_auth

# Защита страницы от прямого доступа в обход Home.py
require_auth(show_logout=not hasattr(st, "navigation"))

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "notes.db"
CATEGORIES = ["Учёба", "Проект", "Личное", "Идеи"]


# ---------- Проверка подключения к внешней PostgreSQL через st.secrets ----------
def has_postgres_secret() -> bool:
    """Проверяет, настроено ли подключение [connections.postgresql] в st.secrets."""
    try:
        conns = st.secrets.get("connections", {})
        return isinstance(conns, dict) and "postgresql" in conns
    except Exception:
        return False


def _get_pg_conn():
    return st.connection("postgresql", type="sql")


def _get_sqlite_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


# ---------- CRUD-операции (все запросы строго параметризованы) ----------
def init_db(db_path: Path = DB_PATH) -> str:
    """Инициализирует таблицу заметок в PostgreSQL (если настроена) или в SQLite."""
    if has_postgres_secret():
        try:
            from sqlalchemy import text

            conn = _get_pg_conn()
            with conn.session as session:
                session.execute(
                    text(
                        """
                        CREATE TABLE IF NOT EXISTS notes (
                            id SERIAL PRIMARY KEY,
                            title TEXT NOT NULL,
                            category TEXT NOT NULL DEFAULT 'Учёба',
                            body TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                        """
                    )
                )
                session.commit()
            return "postgresql"
        except Exception as exc:
            st.warning(f"PostgreSQL недоступна ({exc}), переключение на локальную SQLite.")

    with closing(_get_sqlite_conn(db_path)) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Учёба',
                body TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    return "sqlite"


def add_note(title: str, category: str, body: str, backend: str = "sqlite", db_path: Path = DB_PATH) -> None:
    """Добавляет заметку параметризованным SQL-запросом (защита от SQL-инъекций)."""
    if backend == "postgresql":
        from sqlalchemy import text

        conn = _get_pg_conn()
        with conn.session as session:
            session.execute(
                text("INSERT INTO notes (title, category, body) VALUES (:title, :category, :body)"),
                {"title": title, "category": category, "body": body},
            )
            session.commit()
        return

    with closing(_get_sqlite_conn(db_path)) as conn, conn:
        conn.execute(
            "INSERT INTO notes (title, category, body) VALUES (?, ?, ?)",
            (title, category, body),
        )


def load_notes(
    search: str = "",
    category: str = "Все",
    backend: str = "sqlite",
    db_path: Path = DB_PATH,
) -> list[tuple[int, str, str, str, str]]:
    """Загружает заметки с параметризованной фильтрацией по категории и поиску."""
    query_like = f"%{search.strip()}%"

    if backend == "postgresql":
        from sqlalchemy import text

        conn = _get_pg_conn()
        with conn.session as session:
            if category == "Все":
                rows = session.execute(
                    text(
                        "SELECT id, title, category, body, CAST(created_at AS TEXT) "
                        "FROM notes WHERE title ILIKE :q OR body ILIKE :q ORDER BY id DESC"
                    ),
                    {"q": query_like},
                ).fetchall()
            else:
                rows = session.execute(
                    text(
                        "SELECT id, title, category, body, CAST(created_at AS TEXT) "
                        "FROM notes WHERE category = :cat AND (title ILIKE :q OR body ILIKE :q) "
                        "ORDER BY id DESC"
                    ),
                    {"cat": category, "q": query_like},
                ).fetchall()
        return [(int(r[0]), str(r[1]), str(r[2]), str(r[3] or ""), str(r[4])) for r in rows]

    with closing(_get_sqlite_conn(db_path)) as conn:
        if category == "Все":
            rows = conn.execute(
                "SELECT id, title, category, body, created_at FROM notes "
                "WHERE title LIKE ? OR body LIKE ? ORDER BY id DESC",
                (query_like, query_like),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, title, category, body, created_at FROM notes "
                "WHERE category = ? AND (title LIKE ? OR body LIKE ?) ORDER BY id DESC",
                (category, query_like, query_like),
            ).fetchall()
    return [(int(r[0]), str(r[1]), str(r[2]), str(r[3] or ""), str(r[4])) for r in rows]


def delete_note(note_id: int, backend: str = "sqlite", db_path: Path = DB_PATH) -> None:
    """Удаляет заметку по идентификатору параметризованным запросом."""
    if backend == "postgresql":
        from sqlalchemy import text

        conn = _get_pg_conn()
        with conn.session as session:
            session.execute(text("DELETE FROM notes WHERE id = :id"), {"id": note_id})
            session.commit()
        return

    with closing(_get_sqlite_conn(db_path)) as conn, conn:
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))


def main() -> None:
    backend = init_db()

    st.title("📝 Заметки")
    if backend == "postgresql":
        st.caption("Движок БД: **PostgreSQL** (подключена через `st.connection` и `st.secrets`).")
    else:
        st.caption(
            "Движок БД: **SQLite** (`data/notes.db`). "
            "На Streamlit Community Cloud локальные файлы могут сбрасываться при перезапуске — "
            "для долговременного хранения добавьте `[connections.postgresql]` в секреты."
        )

    with st.form("note_form", clear_on_submit=True):
        c_title, c_cat = st.columns([3, 1])
        title = c_title.text_input("Заголовок", placeholder="Например: Идеи по диплому")
        category = c_cat.selectbox("Категория", options=CATEGORIES)
        body = st.text_area("Текст заметки", height=110)
        submitted = st.form_submit_button("Сохранить заметку", type="primary")

    if submitted:
        if title.strip():
            add_note(title.strip(), category, body.strip(), backend=backend)
            st.success("Заметка сохранена.")
        else:
            st.error("Заголовок не может быть пустым.")

    st.divider()
    f1, f2 = st.columns([3, 1])
    search_text = f1.text_input("Поиск по заголовку или тексту", placeholder="Введите слово...")
    filter_cat = f2.selectbox("Фильтр по категории", options=["Все"] + CATEGORIES)

    notes = load_notes(search=search_text, category=filter_cat, backend=backend)
    st.subheader(f"Сохранённые заметки ({len(notes)})")

    if not notes:
        st.info("Заметок пока нет или ни одна не подходит под фильтр.")
        return

    for note_id, note_title, note_cat, note_body, created in notes:
        with st.expander(f"[{note_cat}] {note_title} — {created}"):
            st.write(note_body if note_body else "_Текст отсутствует._")
            st.button(
                "🗑️ Удалить",
                key=f"del_note_{note_id}",
                on_click=delete_note,
                args=(note_id, backend),
            )


main()
