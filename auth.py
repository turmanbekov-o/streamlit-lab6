"""Модуль авторизации по паролю из st.secrets с защитой от timing-атак."""

import hmac
import streamlit as st

# Запасной пароль только для локального запуска, если .streamlit/secrets.toml ещё не создан
LOCAL_FALLBACK_PASSWORD = "streamlit2026"


def _get_configured_password() -> tuple[str, bool]:
    """Возвращает (пароль, взят_ли_из_secrets)."""
    try:
        secret_pwd = st.secrets.get("APP_PASSWORD")
        if secret_pwd is not None and str(secret_pwd):
            return str(secret_pwd), True
    except Exception:
        pass
    return LOCAL_FALLBACK_PASSWORD, False


def verify_password(entered: str, expected: str) -> bool:
    """Сравнивает пароли за постоянное время (защита от атак по времени)."""
    return hmac.compare_digest(entered.encode("utf-8"), expected.encode("utf-8"))


def logout() -> None:
    """Сбрасывает статус авторизации в текущей сессии."""
    st.session_state["authenticated"] = False


def require_auth(show_logout: bool = False) -> bool:
    """
    Проверяет авторизацию пользователя.
    Вызывается в Home.py и в начале каждой страницы из pages/, чтобы исключить
    доступ к страницам по прямому URL в обход главной страницы.
    """
    if st.session_state.get("authenticated", False):
        if show_logout:
            with st.sidebar:
                st.divider()
                st.caption("🔐 Вход выполнен676767")
                st.button("Выйти", on_click=logout, use_container_width=True, key="auth_logout_btn")
        return True

    expected_password, from_secrets = _get_configured_password()

    st.title("🔐 Вход в персональный дашборд676767")
    if not from_secrets:
        st.info(
            "Файл `.streamlit/secrets.toml` с ключом `APP_PASSWORD` не найден — "
            f"для локальной проверки используется временный пароль: `{LOCAL_FALLBACK_PASSWORD}`."
        )

    with st.form("login_form", clear_on_submit=True):
        entered = st.text_input("Пароль", type="password", placeholder="Введите пароль")
        submitted = st.form_submit_button("Войти", type="primary")

    if submitted:
        if verify_password(entered, expected_password):
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Неверный пароль. Попробуйте ещё раз.")

    st.stop()
    return False
