"""Страница 3: Интерактивный модуль машинного обучения (из Лабораторной № 5)."""

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.datasets import load_breast_cancer, load_iris, load_wine
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from auth import require_auth

# Защита страницы от прямого доступа в обход Home.py
require_auth(show_logout=not hasattr(st, "navigation"))

DATASETS = {
    "Ирисы": load_iris,
    "Вино": load_wine,
    "Рак молочной железы": load_breast_cancer,
}
MODELS = ["Случайный лес", "Логистическая регрессия", "k ближайших соседей"]


@st.cache_data
def load_ml_data(name: str) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    ds = DATASETS[name]()
    X = pd.DataFrame(ds.data, columns=[str(c) for c in ds.feature_names])
    y = pd.Series(ds.target, name="target")
    return X, y, [str(c) for c in ds.target_names]


@st.cache_resource
def train_ml_model(
    dataset_name: str,
    model_name: str,
    param_val: float,
    test_size: float,
    random_state: int,
) -> tuple[Pipeline, pd.DataFrame, pd.Series]:
    X, y, _ = load_ml_data(dataset_name)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    if model_name == "Логистическая регрессия":
        clf = LogisticRegression(C=float(param_val), max_iter=1000, random_state=random_state)
    elif model_name == "k ближайших соседей":
        clf = KNeighborsClassifier(n_neighbors=int(param_val))
    else:
        clf = RandomForestClassifier(n_estimators=int(param_val), max_depth=6, random_state=random_state)

    pipe = Pipeline([("scaler", StandardScaler()), ("clf", clf)])
    pipe.fit(X_train, y_train)
    return pipe, X_test, y_test


def main() -> None:
    st.title("🤖 Классификация и оценка модели")

    c1, c2, c3, c4 = st.columns(4)
    dataset_name = c1.selectbox("Набор данных", list(DATASETS.keys()))
    model_name = c2.selectbox("Модель", MODELS)
    test_size = c3.slider("Доля теста", 0.15, 0.45, 0.25, 0.05)
    random_state = int(c4.number_input("random_state", 0, 9999, 42, 1))

    if model_name == "Логистическая регрессия":
        param_val = st.slider("Параметр регуляризации C", 0.05, 10.0, 1.0, 0.05)
    elif model_name == "k ближайших соседей":
        param_val = float(st.slider("Число соседей k", 1, 21, 5, 1))
    else:
        param_val = float(st.slider("Число деревьев", 20, 300, 100, 20))

    X, y, class_names = load_ml_data(dataset_name)
    model, X_test, y_test = train_ml_model(dataset_name, model_name, param_val, test_size, random_state)
    y_pred = model.predict(X_test)

    m1, m2, m3 = st.columns(3)
    m1.metric("Accuracy", f"{accuracy_score(y_test, y_pred):.3f}")
    m2.metric("F1 (macro)", f"{f1_score(y_test, y_pred, average='macro'):.3f}")
    m3.metric("Объектов в тесте", len(X_test))

    tab_eval, tab_pred = st.tabs(["📊 Матрица ошибок и отчёт", "🔮 Предсказание"])

    with tab_eval:
        cm = confusion_matrix(y_test, y_pred)
        fig = px.imshow(
            cm,
            text_auto=True,
            x=class_names,
            y=class_names,
            color_continuous_scale="Blues",
            labels={"x": "Предсказано", "y": "Истинный класс", "color": "Число"},
            title=f"Матрица ошибок — {model_name} ({dataset_name})",
            template="plotly_white",
        )
        st.plotly_chart(fig, use_container_width=True)
        rep = classification_report(y_test, y_pred, target_names=class_names, output_dict=True)
        st.dataframe(pd.DataFrame(rep).T.round(3), use_container_width=True)

    with tab_pred:
        values: dict[str, float] = {}
        cols = st.columns(2)
        for i, col_name in enumerate(X.columns):
            values[col_name] = cols[i % 2].slider(
                col_name,
                float(X[col_name].min()),
                float(X[col_name].max()),
                float(X[col_name].mean()),
                key=f"ml6_{dataset_name}_{col_name}",
            )
        if st.button("Предсказать класс", type="primary"):
            proba = model.predict_proba(pd.DataFrame([values]))[0]
            pred_cls = class_names[int(np.argmax(proba))]
            st.success(f"Предсказанный класс: **{pred_cls}** ({float(np.max(proba)):.1%})")
            st.bar_chart(pd.Series(proba, index=class_names, name="Вероятность"))


main()
