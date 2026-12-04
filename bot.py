import os
import json
import time
import math
import sqlite3
import uuid
import urllib.request
import urllib.error

# =========================
# НАСТРОЙКИ
# =========================
# Вставь сюда свой НОВЫЙ токен из @BotFather
TOKEN = "9258507053:AAHbbyfE95qcQ9p0feYIcIqkRBsrvnfx8h8"
ADMIN_ID = 8930073392

API = f"https://api.telegram.org/bot{TOKEN}/"
DB_PATH = "shop.db"

# =========================
# КАТАЛОГ ПОДАРКОВ
# =========================
CATALOG = {
    "heart":   {"id": "heart",   "star_count": 15,  "name": "Сердце",   "premium": False},
    "rose":    {"id": "rose",    "star_count": 30,  "name": "Роза",     "premium": False},
    "bear":    {"id": "bear",    "star_count": 50,  "name": "Мишка",    "premium": True},
    "rocket":  {"id": "rocket",  "star_count": 100, "name": "Ракета",   "premium": True},
}

MARKUP = 1.20  # Наценка 20%

def gift_price(gift):
    return math.ceil(gift["star_count"] * MARKUP)

# =========================
# БАЗА ДАННЫХ
# =========================
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    buyer INTEGER,
    recipient INTEGER,
    gift_id TEXT,
    gift_name TEXT,
    cost INTEGER,
    price INTEGER,
    status TEXT,
    payment_id TEXT
)
""")
db.commit()

user_states = {}

# =========================
# TELEGRAM API
# =========================
def tg(method, params=None):
    data = json.dumps(params or {}).encode("utf-8")
    request = urllib.request.Request(
        API + method,
        data=data,
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not result.get("ok"):
            raise Exception(result.get("description", "Telegram API error"))
        return result["result"]
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise Exception(details)
    except urllib.error.URLError as error:
        raise Exception(f"Сетевая ошибка: {error.reason}")

def send(chat_id, text, keyboard=None):
    params = {"chat_id": chat_id, "text": text}
    if keyboard:
        params["reply_markup"] = keyboard
    try:
        return tg("sendMessage", params)
    except Exception as e:
        print(f"Не удалось отправить сообщение в {chat_id}: {e}")

def answer_callback(callback_id, text=""):
    try:
        tg("answerCallbackQuery", {
            "callback_query_id": callback_id,
            "text": text
        })
    except Exception as e:
        print("answerCallbackQuery error:", e)

# =========================
# МЕНЮ И КАТАЛОГ
# =========================
def show_catalog(chat_id):
    if not CATALOG:
        send(chat_id, "Сейчас подарки недоступны.")
        return

    buttons = []
    for gift in CATALOG.values():
        price = gift_price(gift)
        name = f"{gift['name']} — {price} ⭐"
        if gift.get("premium"):
            name += " (Premium)"
        buttons.append([{
            "text": name,
            "callback_data": "gift:" + gift["id"]
        }])

    send(
        chat_id,
        "🎁 Каталог Telegram Gifts\n\n"
        "Выбери подарок:\n"
        f"Наценка магазина: {int((MARKUP - 1) * 100)}%",
        {"inline_keyboard": buttons}
    )

# =========================
# СОЗДАНИЕ ЗАКАЗА
# =========================
def create_order(buyer, recipient, gift):
    order_id = uuid.uuid4().hex[:12]
    cost = gift["star_count"]
    price = gift_price(gift)

    db.execute("""
        INSERT INTO orders
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        order_id, buyer, recipient, gift["id"], gift["name"],
        cost, price, "pending", None
    ))
    db.commit()

    tg("sendInvoice", {
        "chat_id": buyer,
        "title": "Telegram Gift",
        "description": (
            f"Подарок «{gift['name']}» для Telegram ID {recipient}. "
            "Выдача после подтверждения администратора."
        ),
        "payload": order_id,
        "currency": "XTR",
        "prices": [{
            "label": "Telegram Gift",
            "amount": price
        }]
    })

    return order_id

# =========================
# УВЕДОМЛЕНИЕ АДМИНА
# =========================
def notify_admin(order_id):
    order = db.execute("""
        SELECT buyer, recipient, gift_id, gift_name,
               cost, price, payment_id
        FROM orders WHERE id = ?
    """, (order_id,)).fetchone()
    if not order:
        return

    buyer, recipient, gift_id, gift_name, cost, price, payment_id = order

    keyboard = {
        "inline_keyboard": [[{
            "text": "🎁 Подтвердить выдачу",
            "callback_data": "deliver:" + order_id
        }]]
    }

    send(
        ADMIN_ID,
        f"💰 ОПЛАЧЕННЫЙ ЗАКАЗ\n\n"
        f"Номер: {order_id}\n"
        f"Покупатель ID: {buyer}\n"
        f"Получатель ID: {recipient}\n"
        f"Подарок: {gift_name} (id={gift_id})\n"
        f"Себестоимость: {cost} ⭐\n"
        f"Цена: {price} ⭐\n"
        f"Платёж: {payment_id or '—'}\n\n"
        f"Проверь заказ и подтверди выдачу.",
        keyboard
    )

# =========================
# ОБРАБОТКА СООБЩЕНИЙ
# =========================
def handle_message(message):
    chat_id = message["chat"]["id"]
    user_id = message["from"]["id"]
    text = message.get("text", "")

    # Успешная оплата
    payment = message.get("successful_payment")
    if payment:
        order_id = payment.get("invoice_payload")
        order = db.execute(
            "SELECT price, status FROM orders WHERE id = ?", (order_id,)
        ).fetchone()

        if not order:
            send(chat_id, "Оплата получена, но заказ не найден. Обратись к администратору.")
            return

        if (payment.get("currency") != "XTR"
                or payment.get("total_amount") != order[0]):
            send(chat_id, "Ошибка проверки платежа. Обратись к администратору.")
            return

        cur = db.execute("""
            UPDATE orders SET status = 'paid', payment_id = ?
            WHERE id = ? AND status = 'pending'
        """, (payment.get("telegram_payment_charge_id"), order_id))
        db.commit()

        if cur.rowcount == 0:
            send(chat_id, "Заказ уже обработан.")
            return

        send(
            chat_id,
            "✅ Оплата получена!\n"
            "Заказ передан администратору.\n"
            "Ожидай выдачи подарка."
        )
        notify_admin(order_id)
        return

    # КОМАНДЫ
    if text == "/start":
        keyboard = {
            "inline_keyboard": [[{
                "text": "🎁 Открыть каталог",
                "callback_data": "catalog"
            }]]
        }
        send(
            chat_id,
            "Добро пожаловать в Telegram Gifts Shop!\n\n"
            "Выбирай подарок и оформляй заказ.",
            keyboard
        )
        return

    if text == "/cancel":
        user_states.pop(user_id, None)
        send(chat_id, "Оформление отменено.")
        return

    if text == "/admin" and user_id == ADMIN_ID:
        count = db.execute(
            "SELECT COUNT(*) FROM orders WHERE status = 'paid'"
        ).fetchone()[0]
        send(
            chat_id,
            f"⚙️ Админ-панель\n\n"
            f"Ожидают выдачи: {count}\n"
            f"Заказы сохраняются в shop.db."
        )
        return

    if text == "/orders" and user_id == ADMIN_ID:
        rows = db.execute("SELECT id, gift_name, price, status FROM orders WHERE status='paid'").fetchall()
        if not rows:
            send(chat_id, "Нет оплаченных заказов, ожидающих выдачи.")
            return
        msg = "📦 Ожидают выдачи:\n\n"
        for r in rows:
            msg += f"ID: {r[0]} | {r[1]} | {r[2]} ⭐\n"
        send(chat_id, msg)
        return

    # Ожидаем Telegram ID получателя
    if user_id in user_states:
        if not text.isdigit():
            send(chat_id, "Введи числовой Telegram ID получателя.")
            return

        recipient = int(text)
        gift_id = user_states[user_id]
        gift = CATALOG.get(gift_id)

        if not gift:
            user_states.pop(user_id, None)
            send(chat_id, "Этот подарок больше недоступен.")
            return

        try:
            create_order(user_id, recipient, gift)
            user_states.pop(user_id, None)
            send(chat_id, "Счёт создан! Оплати его в Telegram.")
        except Exception as error:
            send(chat_id, "Не удалось создать счёт: " + str(error))
        return

# =========================
# ОБРАБОТКА КНОПОК
# =========================
def handle_callback(query):
    data = query.get("data", "")
    user_id = query["from"]["id"]
    chat_id = query["message"]["chat"]["id"]

    answer_callback(query["id"])

    if data == "catalog":
        show_catalog(chat_id)
        return

    if data.startswith("gift:"):
        gift_id = data.split(":", 1)[1]
        if gift_id not in CATALOG:
            send(chat_id, "Подарок не найден.")
            return
        user_states[user_id] = gift_id
        send(
            chat_id,
            "Введи числовой Telegram ID человека, "
            "которому отправить подарок.\n\n"
            "Для отмены напиши /cancel."
        )
        return

    if data.startswith("deliver:"):
        if user_id != ADMIN_ID:
            return
        order_id = data.split(":", 1)[1]
        order = db.execute("""
            SELECT recipient, gift_id, status, buyer
            FROM orders WHERE id = ?
        """, (order_id,)).fetchone()

        if not order:
            send(chat_id, "Заказ не найден.")
            return

        recipient, gift_id, status, buyer = order
        if status != "paid":
            send(chat_id, "Заказ не оплачен или уже обработан.")
            return

        cur = db.execute(
            "UPDATE orders SET status='delivering' WHERE id=? AND status='paid'",
            (order_id,)
        )
        db.commit()
        if cur.rowcount == 0:
            send(chat_id, "Заказ уже обрабатывается.")
            return

        try:
            # Попытка отправить подарок
            tg("sendGift", {
                "user_id": recipient,
                "gift_id": gift_id
            })
            db.execute(
                "UPDATE orders SET status='delivered' WHERE id=?",
                (order_id,)
            )
            db.commit()
            send(chat_id, "✅ Подарок успешно отправлен!")
            try:
                send(buyer, "🎁 Твой подарок отправлен!\nСпасибо за покупку.")
            except Exception:
                pass
        except Exception as error:
            # Если sendGift не сработал (например, API не поддерживает)
            db.execute(
                "UPDATE orders SET status='paid' WHERE id=?",
                (order_id,)
            )
            db.commit()
            send(
                chat_id,
                f"❌ Не удалось отправить подарок автоматически.\n"
                f"Заказ оставлен оплаченным.\n"
                f"Ошибка: {error}\n\n"
                f"Выдай подарок вручную."
            )
        return

# =========================
# ПРОВЕРКА ОПЛАТЫ
# =========================
def handle_pre_checkout(query):
    order_id = query.get("invoice_payload")
    order = db.execute(
        "SELECT price, status FROM orders WHERE id = ?", (order_id,)
    ).fetchone()

    valid = (
        order is not None
        and order[1] == "pending"
        and query.get("currency") == "XTR"
        and query.get("total_amount") == order[0]
    )

    params = {
        "pre_checkout_query_id": query["id"],
        "ok": valid
    }
    if not valid:
        params["error_message"] = "Заказ недействителен или уже обработан."

    try:
        tg("answerPreCheckoutQuery", params)
    except Exception as e:
        print("answerPreCheckoutQuery error:", e)

# =========================
# ЗАПУСК
# =========================
def main():
    print("Подключаем магазин...")
    try:
        bot = tg("getMe")
        print("Магазин запущен!")
        print("Бот:", bot.get("username"))
        print("Администратор:", ADMIN_ID)
    except Exception as e:
        print("ОШИБКА АВТОРИЗАЦИИ! Проверь токен.", e)
        return

    offset = None
    while True:
        try:
            params = {
                "timeout": 25,
                "allowed_updates": [
                    "message",
                    "callback_query",
                    "pre_checkout_query"
                ]
            }
            if offset is not None:
                params["offset"] = offset

            updates = tg("getUpdates", params)
            for update in updates:
                offset = update["update_id"] + 1
                if "message" in update:
                    handle_message(update["message"])
                elif "callback_query" in update:
                    handle_callback(update["callback_query"])
                elif "pre_checkout_query" in update:
                    handle_pre_checkout(update["pre_checkout_query"])

        except KeyboardInterrupt:
            print("Магазин остановлен.")
            break
        except Exception as error:
            print("Ошибка:", error)
            time.sleep(3)

if __name__ == "__main__":
    main()
