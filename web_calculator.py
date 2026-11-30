import streamlit as st
import joblib
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# --- 1. Настройка страницы ---
st.set_page_config(page_title="Калькулятор ТЭЛА", layout="centered")
st.title("Калькулятор риска ТЭЛА")
st.write("Введите клинические показатели пациента для оценки вероятности летального исхода.")

# --- 2. Загрузка модели ---
@st.cache_resource # Кэшируем, чтобы модель не загружалась при каждом клике
def load_model():
    return joblib.load("reports/model.pkl")

try:
    model = load_model()
except Exception as e:
    st.error(f"Ошибка загрузки модели: {e}. Убедитесь, что файл reports/model.pkl существует.")
    st.stop()

# --- 3. Форма ввода данных ---
# Делаем два столбца для красоты
col1, col2 = st.columns(2)

with col1:
    st.subheader("Основные данные")
    age = st.number_input("Возраст (лет)", min_value=18, max_value=100, value=60)
    sex = st.selectbox("Пол", options=[0, 1], format_func=lambda x: "Женский" if x == 0 else "Мужской")
    sad = st.number_input("САД (систолическое давление, мм рт.ст.)", min_value=40, max_value=250, value=120)
    chss = st.number_input("ЧСС (пульс при поступлении)", min_value=30, max_value=200, value=80)
    chd = st.number_input("ЧД (частота дыхания)", min_value=8, max_value=60, value=18)

with col2:
    st.subheader("Лабораторные и Эхо-данные")
    ddimer = st.number_input("D-димер (нг/мл)", min_value=0.0, max_value=50000.0, value=1000.0, step=100.0)
    troponin = st.number_input("Тропонин (нг/мл)", min_value=0.0, max_value=100.0, value=0.02, step=0.01)
    dla = st.number_input("Эхо: сист. ДЛА (мм рт.ст.)", min_value=10, max_value=120, value=30)
    fv = st.number_input("Эхо: ФВ (фракция выброса, %)", min_value=10, max_value=90, value=60)

# --- 4. Кнопка расчета ---
if st.button("Рассчитать риск", type="primary", use_container_width=True):
    
      # 1. Собираем все возможные данные, которые ввел пользователь
    # (используем те названия, которые изначально были в Excel)
    user_data = {
        "Возраст": age,
        "Пол: 0-ж, 1-м": sex,
        "САД, уровень, приемн покой": sad,
        "ЧСС при поступлении": chss,
        "ЧД при поступлении": chd,
        "D-димер: уровень": ddimer,
        "Тропонин: колич": troponin,
        "Эхо1: сист ДЛА": dla,
        "Эхо1: ФВ": fv
    }

    # 2. Узнаем, какие 8 (или 9) признаков реально ждет модель
    expected_features = model.feature_names_in_

    # 3. Оставляем только те признаки, которые нужны модели!
    model_input_data = {}
    for feature in expected_features:
        # Если точное название совпадает, берем его
        if feature in user_data:
            model_input_data[feature] = user_data[feature]
        else:
            # Если модель ждет название с дефисом или пробелом (как было в Excel), 
            # мы просто ищем его по ключевому слову
            for key, val in user_data.items():
                if key.split(':')[0] in feature or feature.split(':')[0] in key:
                    model_input_data[feature] = val
                    break

    # 4. Формируем DataFrame строго с теми колонками и в том порядке, которые ждет модель
    df_patient = pd.DataFrame([model_input_data])
    df_patient = df_patient[expected_features]
    
    # Прогноз
    prob = model.predict_proba(df_patient)[0][1]
    prob_percent = prob * 100
    
    # Вывод результатов
    st.divider()
    st.subheader("Результаты прогноза")
    
    if prob > 0.7:
        st.error(f"🔴 **Вероятность летального исхода: {prob_percent:.1f}%** (Высокий риск)")
        st.write("**Рекомендация:** Рассмотреть ТЛТ (тромболизис) или эмболэктомию. Госпитализация в ОРИТ.")
    elif prob > 0.3:
        st.warning(f"🟡 **Вероятность летального исхода: {prob_percent:.1f}%** (Промежуточный риск)")
        st.write("**Рекомендация:** Антикоагулянтная терапия. Тщательный мониторинг в условиях стационара.")
    else:
        st.success(f"🟢 **Вероятность летального исхода: {prob_percent:.1f}%** (Низкий риск)")
        st.write("**Рекомендация:** Антикоагулянты. Возможна ранняя выписка.")
        
     