import os
import sys
import joblib
import pandas as pd
import streamlit as st

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(BASE_DIR, "ml_models"))
sys.path.append(os.path.join(BASE_DIR, "app"))

from prepare_data import OUTPUT_PATH, load_from_mssql
from train_model import MODEL_PATH, train
from rag_engine import SalesRAGAssistant

st.set_page_config(page_title="ІС Відділу збуту — ML & RAG", layout="wide")

@st.cache_data
def get_data():
    if not os.path.exists(OUTPUT_PATH):
        return load_from_mssql()
    return pd.read_csv(OUTPUT_PATH)

@st.cache_resource
def get_model():
    if not os.path.exists(MODEL_PATH):
        train()
    return joblib.load(MODEL_PATH)

@st.cache_resource
def get_rag():
    return SalesRAGAssistant()

df = get_data()
model = get_model()
rag = get_rag()

st.title("Інтелектуальна система підтримки відділу збуту автозапчастин")
st.caption("Інтеграція сховища даних TruckPartsDWH (MS SQL Server), ML-прогнозування та RAG-асистента")

tab1, tab2, tab3 = st.tabs([
    "1. Аналітика зі сховища даних (DWH)",
    "2. ML-прогноз прибутку замовлення",
    "3. AI-асистент менеджера (RAG)"
])

with tab1:
    st.subheader("Ключові показники продажів (на основі TruckPartsDWH)")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Загальна виручка", f"{df['total_revenue'].sum():,.0f} грн")
    col2.metric("Чистий прибуток", f"{df['net_profit'].sum():,.0f} грн")
    col3.metric("Продано одиниць", f"{int(df['quantity_sold'].sum()):,} шт.")
    col4.metric("Середній чек", f"{df['total_revenue'].mean():,.0f} грн")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Чистий прибуток за категоріями запчастин**")
        cat_chart = df.groupby("category")["net_profit"].sum().sort_values(ascending=False)
        st.bar_chart(cat_chart)
    with c2:
        st.markdown("**Виручка за марками вантажних автомобілів**")
        brand_chart = df.groupby("truck_brand")["total_revenue"].sum().sort_values(ascending=False)
        st.bar_chart(brand_chart)

with tab2:
    st.subheader("Прогнозування фінансового результату угоди (Random Forest)")
    with st.form("ml_form"):
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            category = st.selectbox("Категорія товару", sorted(df["category"].unique()))
            truck_brand = st.selectbox("Марка вантажівки", sorted(df["truck_brand"].unique()))
            month_num = st.slider("Місяць продажу", 1, 12, 11)
        with col_b:
            customer_type = st.selectbox("Тип клієнта", sorted(df["customer_type"].unique()))
            region = st.selectbox("Регіон клієнта", sorted(df["region"].unique()))
            delivery_method = st.selectbox("Спосіб доставки", sorted(df["delivery_method"].unique()))
        with col_c:
            quantity_sold = st.number_input("Кількість одиниць", min_value=1, max_value=100, value=5)
            unit_price = st.number_input("Ціна за одиницю (грн)", min_value=100.0, max_value=50000.0, value=4200.0, step=100.0)
            discount_percent = st.slider("Знижка (%)", 0, 20, 10)

        submitted = st.form_submit_button("Розрахувати прогноз")

    if submitted:
        gross = quantity_sold * unit_price
        discount_amount = round(gross * (discount_percent / 100.0), 2)
        total_revenue = round(gross - discount_amount, 2)

        input_df = pd.DataFrame([{
            "month_num": month_num,
            "category": category,
            "truck_brand": truck_brand,
            "customer_type": customer_type,
            "region": region,
            "delivery_method": delivery_method,
            "quantity_sold": quantity_sold,
            "unit_price": unit_price,
            "discount_amount": discount_amount,
        }])

        predicted_profit = float(model.predict(input_df)[0])
        margin_pct = (predicted_profit / total_revenue * 100) if total_revenue > 0 else 0

        res1, res2, res3 = st.columns(3)
        res1.metric("Очікувана валова виручка", f"{total_revenue:,.2f} грн", f"-{discount_amount:,.2f} грн знижка")
        res2.metric("Прогнозований чистий прибуток (ML)", f"{predicted_profit:,.2f} грн")
        res3.metric("Прогнозна рентабельність", f"{margin_pct:.1f} %")

with tab3:
    st.subheader("Інтелектуальний помічник менеджера зі збуту (RAG)")
    sample_queries = [
        "Яку знижку надати юридичній особі при замовленні 6 колодок?",
        "Що запропонувати клієнту в комплекті до гальмівних колодок MAN TGX?",
        "Які умови безкоштовної доставки фільтрів для ТО?",
        "Як оформити дефіцитну запчастину, якої немає на складі?"
    ]
    selected_example = st.selectbox("Оберіть типовий запит або введіть власний нижче:", [""] + sample_queries)
    user_query = st.text_input("Запитання до бази знань відділу збуту:", value=selected_example)

    if st.button("Згенерувати рекомендацію"):
        result = rag.retrieve_and_generate(user_query)
        st.markdown(result["answer"])
        if result["sources"]:
            with st.expander("Переглянути знайдені фрагменти з бази знань (Context Retrieval)"):
                for src in result["sources"]:
                    st.markdown(f"**{src['title']}** *(релевантність: {src['score']})*")
                    st.write(src["text"])