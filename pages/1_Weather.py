"""Страница 1: Прогноз погоды из открытого HTTP API Open-Meteo."""

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from auth import require_auth

# Защита страницы от прямого доступа в обход Home.py
require_auth(show_logout=not hasattr(st, "navigation"))

API_URL = "https://api.open-meteo.com/v1/forecast"
CITIES: dict[str, tuple[float, float]] = {
    "Бишкек": (42.8746, 74.5698),
    "Ош": (40.5283, 72.7985),
    "Каракол": (42.4907, 78.3936),
    "Нарын": (41.4287, 75.9911),
    "Алматы": (43.2389, 76.8897),
}


@st.cache_data(ttl=1800, show_spinner="Запрашиваю прогноз погоды...")
def get_forecast(lat: float, lon: float, days: int) -> pd.DataFrame:
    """Запрашивает почасовой прогноз у Open-Meteo с таймаутом и проверкой HTTP-статуса."""
    response = requests.get(
        API_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,precipitation,wind_speed_10m",
            "forecast_days": days,
            "timezone": "auto",
        },
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()
    if "hourly" not in payload:
        raise ValueError("Ответ API не содержит блока 'hourly'.")

    df = pd.DataFrame(payload["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    return df


def main() -> None:
    st.title("🌤️ Прогноз погоды (Open-Meteo API)")
    st.caption("Данные кешируются на 30 минут (`ttl=1800`). Таймаут запроса: 10 секунд.")

    c_city, c_days, c_refresh = st.columns([2, 2, 1])
    city = c_city.selectbox("Город", options=list(CITIES.keys()))
    days = c_days.slider("Дней прогноза", min_value=1, max_value=7, value=3)
    if c_refresh.button("Обновить", use_container_width=True):
        get_forecast.clear()

    lat, lon = CITIES[city]
    try:
        df = get_forecast(lat, lon, days)
    except requests.RequestException as exc:
        st.error(
            f"Не удалось получить данные от сервиса Open-Meteo: {exc}. "
            "Проверьте подключение к интернету и попробуйте позже."
        )
        st.stop()
    except Exception as exc:
        st.error(f"Ошибка обработки ответа API: {exc}")
        st.stop()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Максимум, °C", f"{df['temperature_2m'].max():.1f}")
    m2.metric("Минимум, °C", f"{df['temperature_2m'].min():.1f}")
    m3.metric("Сумма осадков, мм", f"{df['precipitation'].sum():.1f}")
    m4.metric("Макс. ветер, км/ч", f"{df['wind_speed_10m'].max():.1f}")

    fig_temp = px.line(
        df,
        x="time",
        y="temperature_2m",
        markers=True,
        template="plotly_white",
        labels={"time": "Время", "temperature_2m": "Температура, °C"},
        title=f"Почасовая температура: {city} ({days} дн.)",
    )
    st.plotly_chart(fig_temp, use_container_width=True)

    col_prec, col_wind = st.columns(2)
    with col_prec:
        fig_prec = px.bar(
            df,
            x="time",
            y="precipitation",
            template="plotly_white",
            labels={"time": "Время", "precipitation": "Осадки, мм"},
            title="Почасовые осадки",
        )
        st.plotly_chart(fig_prec, use_container_width=True)

    with col_wind:
        fig_wind = px.line(
            df,
            x="time",
            y="wind_speed_10m",
            template="plotly_white",
            labels={"time": "Время", "wind_speed_10m": "Ветер, км/ч"},
            title="Скорость ветра на высоте 10 м",
        )
        st.plotly_chart(fig_wind, use_container_width=True)

    with st.expander("Почасовая таблица прогноза"):
        st.dataframe(df, hide_index=True, use_container_width=True)
        st.download_button(
            "⬇️ Скачать прогноз (CSV)",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=f"weather_{city}_{days}d.csv",
            mime="text/csv",
        )


main()
