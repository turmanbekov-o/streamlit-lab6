"""Практическая работа № 6 — Главная страница и навигация мини-проекта."""

from pathlib import Path
import streamlit as st

from auth import require_auth

st.set_page_config(
    page_title="Персональный дашборд",
    page_icon="🧭",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent


def render_home() -> None:
    """Отображает содержимое главной страницы мини-проекта."""
    st.title("🧭 Персональный дашборд на Streamlit")
    st.write(
        "Многостраничное веб-приложение, объединяющее работу с внешним HTTP API, "
        "базой данных (SQLite / PostgreSQL), машинным обучением и защитой доступа через `st.secrets`."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("🌤️ Погода (Open-Meteo API)")
        st.write(
            "Почасовой прогноз температуры, осадков и ветра по городам Кыргызстана и региона "
            "с таймаутом, обработкой ошибок сети и кешированием на 30 минут."
        )
    with c2:
        st.subheader("📝 Заметки (SQLite / PostgreSQL)")
        st.write(
            "Хранение личных заметок с категориями и поиском. Все SQL-запросы параметризованы; "
            "поддерживается автоматическое подключение внешней PostgreSQL через `st.secrets`."
        )
    with c3:
        st.subheader("🤖 Классификация (ML)")
        st.write(
            "Модуль из Практической работы № 5: обучение и оценка моделей scikit-learn в `Pipeline`, "
            "матрица ошибок и интерактивное предсказание с вероятностями."
        )

    st.divider()
    st.markdown(
        """
        ### Архитектура проекта
        - **Навигация:** `st.navigation` и `st.Page` с группировкой разделов (при старой версии Streamlit — автоматическое меню `pages/`).
        - **Безопасность:** вход по паролю из `.streamlit/secrets.toml` с проверкой `hmac.compare_digest` на каждой странице.
        - **Хранение данных в облаке:** на Streamlit Community Cloud локальная файловая система эфемерна —
          файл `data/notes.db` может сбрасываться при перезапуске контейнера, поэтому для постоянного
          хранения предусмотрено подключение внешней БД PostgreSQL через `st.connection`.
        """
    )


def main() -> None:
    # Проверка пароля до отрисовки навигации и контента
    require_auth(show_logout=True)

    if hasattr(st, "navigation") and hasattr(st, "Page"):
        pages = {
            "Основное": [
                st.Page(render_home, title="Главная", icon="🏠", default=True),
            ],
            "Сервисы и данные": [
                st.Page(str(BASE_DIR / "pages" / "1_Weather.py"), title="Прогноз погоды (API)", icon="🌤️"),
                st.Page(str(BASE_DIR / "pages" / "2_Notes.py"), title="Заметки (БД)", icon="📝"),
            ],
            "Аналитика и ML": [
                st.Page(str(BASE_DIR / "pages" / "3_Model.py"), title="Классификация (ML)", icon="🤖"),
            ],
        }
        pg = st.navigation(pages)
        pg.run()
    else:
        render_home()


if __name__ == "__main__":
    main()
