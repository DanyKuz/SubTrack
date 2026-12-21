import sqlite3
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

DB = str(Path(__file__).resolve().parent / "subscriptions.db")
CURRENCIES = ["CHF", "EUR", "USD", "RUB", "GBP"]
PERIODS = ["Еженедельно", "Ежемесячно", "Ежеквартально", "Ежегодно"]
CATEGORIES = ["Видео", "Музыка", "Обучение", "Игры", "ПО", "Другое"]


# Работа с базой данных
def db():
    return sqlite3.connect(DB)


def setup():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT, price REAL, currency TEXT, period TEXT,
                payment_date TEXT, category TEXT, active INTEGER DEFAULT 1
            )
        """)


def get_subscriptions():
    with db() as con:
        return con.execute(
            "SELECT id, name, price, currency, period, payment_date, "
            "category, active FROM subscriptions ORDER BY payment_date"
        ).fetchall()


def add_subscription(name, price, currency, period, payment_date, category):
    with db() as con:
        con.execute(
            "INSERT INTO subscriptions "
            "(name, price, currency, period, payment_date, category) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (name, price, currency, period, payment_date.isoformat(), category)
        )


def delete_subscription(subscription_id):
    with db() as con:
        con.execute("DELETE FROM subscriptions WHERE id = ?", (subscription_id,))


def change_status(subscription_id, active):
    with db() as con:
        con.execute(
            "UPDATE subscriptions SET active = ? WHERE id = ?",
            (active, subscription_id)
        )


def monthly_price(price, period):
    rates = {
        "Еженедельно": 52 / 12,
        "Ежемесячно": 1,
        "Ежеквартально": 1 / 3,
        "Ежегодно": 1 / 12
    }
    return price * rates[period]


def demo_data():
    examples = [
        ("Музыка", 10, "CHF", "Ежемесячно", date.today() + timedelta(days=2), "Музыка"),
        ("Кино", 15, "CHF", "Ежемесячно", date.today() + timedelta(days=8), "Видео"),
        ("Обучение", 60, "CHF", "Ежегодно", date.today() + timedelta(days=20), "Обучение")
    ]
    for item in examples:
        add_subscription(*item)


# Интерфейс
st.set_page_config(page_title="SubTrack", page_icon="📊")
setup()
st.title("📊 SubTrack")
st.caption("Простой учёт подписок и регулярных платежей")

page = st.sidebar.radio("Раздел", ["Главная", "Добавить", "Все подписки", "О проекте"])
subscriptions = get_subscriptions()
active = [s for s in subscriptions if s[7] == 1]

if page == "Главная":
    st.header("Обзор")

    if not subscriptions:
        st.info("Подписок пока нет. Добавь первую или загрузи примеры для демонстрации.")
        if st.button("Добавить демонстрационные данные"):
            demo_data()
            st.rerun()
    else:
        st.metric("Активных подписок", len(active))

        totals = {}
        for sub in active:
            currency = sub[3]
            totals[currency] = totals.get(currency, 0) + monthly_price(sub[2], sub[4])

        st.subheader("Примерные расходы в месяц")
        for currency, total in totals.items():
            st.write(f"**{total:.2f} {currency}**")

        st.subheader("Напоминания о платежах")
        today = date.today()
        upcoming = []
        for sub in active:
            payment = date.fromisoformat(sub[5])
            days = (payment - today).days
            if 0 <= days <= 7:
                upcoming.append((sub[1], payment, days, sub[2], sub[3]))

        if upcoming:
            for name, payment, days, price, currency in upcoming:
                message = f"{name}: {payment.strftime('%d.%m.%Y')} — {price:.2f} {currency}"
                if days <= 3:
                    st.warning("Скоро оплата! " + message)
                else:
                    st.info(message)
        else:
            st.success("В ближайшие 7 дней платежей нет.")

    st.caption("Расходы в разных валютах показываются отдельно.")

elif page == "Добавить":
    st.header("Новая подписка")
    with st.form("add_form"):
        name = st.text_input("Название сервиса")
        price = st.number_input("Цена одного платежа", min_value=0.01, value=5.0)
        currency = st.selectbox("Валюта", CURRENCIES)
        period = st.selectbox("Период оплаты", PERIODS)
        payment_date = st.date_input("Дата следующего платежа", value=date.today())
        category = st.selectbox("Категория", CATEGORIES)
        submitted = st.form_submit_button("Сохранить")

    if submitted:
        if name.strip():
            add_subscription(name.strip(), price, currency, period, payment_date, category)
            st.success("Подписка добавлена!")
            st.rerun()
        else:
            st.error("Напиши название сервиса.")

elif page == "Все подписки":
    st.header("Список подписок")
    if not subscriptions:
        st.info("Список пуст.")
    else:
        for sub in subscriptions:
            sid, name, price, currency, period, payment_date, category, active_status = sub
            status = "Активна" if active_status else "Неактивна"
            with st.expander(f"{name} · {status}"):
                st.write(f"Цена: {price:.2f} {currency}")
                st.write(f"Период: {period}")
                st.write(f"Следующая оплата: {payment_date}")
                st.write(f"Категория: {category}")

                if active_status:
                    if st.button("Отметить неактивной", key=f"off{sid}"):
                        change_status(sid, 0)
                        st.rerun()
                else:
                    if st.button("Отметить активной", key=f"on{sid}"):
                        change_status(sid, 1)
                        st.rerun()

                if st.button("Удалить", key=f"del{sid}"):
                    delete_subscription(sid)
                    st.rerun()

    st.caption("Изменение статуса не отменяет подписку у самого сервиса.")

elif page == "О проекте":
    st.header("О проекте SubTrack")
    st.write(
        "SubTrack помогает записывать подписки, оценивать регулярные расходы "
        "и заранее видеть даты следующих платежей."
    )
    st.subheader("Что умеет программа")
    st.markdown(
        "- Сохраняет подписки в базе SQLite.\n"
        "- Считает примерные расходы за месяц.\n"
        "- Показывает напоминания о платежах на ближайшие 7 дней.\n"
        "- Позволяет менять статус и удалять записи.\n"
        "- Имеет демонстрационные данные для показа проекта."
    )
    st.subheader("Безопасность")
    st.write(
        "Данные хранятся в локальном файле subscriptions.db на компьютере. "
        "Не вводи пароли, номера карт или банковские данные. "
        "Приложение не подключается к банку и не списывает деньги."
    )
    st.subheader("Как рассказать о проекте")
    st.write(
        "1. Добавить несколько подписок.\n"
        "2. Показать главную страницу и напоминания.\n"
        "3. Открыть список и изменить статус одной записи.\n"
        "4. Объяснить, что данные сохраняются в SQLite."
    )

st.sidebar.caption("Учебный проект · Python + Streamlit + SQLite")
