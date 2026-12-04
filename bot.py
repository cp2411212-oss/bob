import os
import json
import time
import sqlite3
import uuid
import urllib.request
import urllib.error

# =========================
# НАСТРОЙКИ
# =========================
# ⚠️ ВСТАВЬ СВОЙ ТОКЕН
TOKEN = "9219587274:AAF3fHOPWSui4tFxjmdmuetgTFrdidzZXwI"
ADMIN_ID = 8930073392

# ⚠️ ВСТАВЬ СВОИ РЕКВИЗИТЫ
CARD_NUMBER = "2202208901932930"
BANK_NAME = "Сбербанк"
RECIPIENT_NAME = "Александр Т."

# ⚠️ ВСТАВЬ ЮЗЕРНЕЙМ ПОДДЕРЖКИ (с собачкой @)
SUPPORT_USERNAME = "@tvorkov" 

API = f"https://api.telegram.org/bot{TOKEN}/"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "shop.db")

# =========================
# КАТАЛОГ ЗВЕЗД
# =========================
CATALOG = {
    "43":  {"id": "43",  "amount": 43,  "price": 77},
    "75":  {"id": "75",  "amount": 75,  "price": 130},
    "150": {"id": "150", "amount": 150, "price": 220},
    "200": {"id": "200", "amount": 200, "price": 320},
}

# =========================
# БАЗА ДАННЫХ
# =========================
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    buyer INTEGER,
    buyer_username TEXT,
    recipient TEXT,
    stars INTEGER,
    price INTEGER,
    status TEXT,
    receipt_photo TEXT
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

def send_photo_to_admin(photo_id, caption, keyboard=None):
    params = {
        "chat_id": ADMIN_ID,
        "photo": photo_id,
        "caption": caption
    }
    if keyboard:
        params["reply_markup"] = keyboard
    try:
        return tg("sendPhoto", params)
    except Exception as e:
        print(f"Ошибка отправки фото админу: {e}")

# =========================
# МЕНЮ
# =========================
def show_catalog(chat_id):
    buttons = []
    for item in CATALOG.values():
        name = f"❄️ {item['amount']} ⭐ — {item['price']} ₽ 🎄"
        buttons.append([{
            "text": name,
            "callback_data": "buy:" + item["id"]
        }])
    
    buttons.append([{
        "text": "🆘 Поддержка",
        "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"
    }])
    
    send(
        chat_id,
        "🎄 **Пятёрочка Stars** 🎅\n\n"
        "🌟 Новогодний каталог звезд! 🌟\n"
        "Выбери нужное количество:\n",
        {"inline_keyboard": buttons}
    )

# =========================
# ОБРАБОТКА СООБЩЕНИЙ
# =========================
def handle_message(message):
    chat_id = message["chat"]["id"]
    user_id = message["from"]["id"]
    text = message.get("text", "")
    username = message["from"].get("username", "нет_юзернейма")

    if text == "/start":
        keyboard = {
            "inline_keyboard": [
                [{"text": "🌟 Купить звезды 🎄", "callback_data": "catalog"}],
                [{"text": "🆘 Поддержка", "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}]
            ]
        }
        send(
            chat_id,
            "🎄 **С наступающим Новым Годом!** 🎅\n\n"
            "Добро пожаловать в **Пятёрочка Stars**! ❄️\n"
            "Здесь ты можешь купить звезды для Telegram.\n\n"
            "Выбирай количество, оплачивай по карте и присылай чек. "
            "Звезды зачислим быстро! 🚀",
            keyboard
        )
        return

    if text == "/cancel":
        user_states.pop(user_id, None)
        send(chat_id, "❌ Действие отменено.")
        return

    # Ждем ввод юзернейма получателя
    if user_id in user_states and user_states[user_id].get("status") == "waiting_username":
        if len(text) < 2:
            send(chat_id, "⚠️ Введи корректный юзернейм (например, @username) или ID.")
            return
        
        user_states[user_id]["recipient"] = text
        user_states[user_id]["status"] = "awaiting_payment"
        
        item = CATALOG[user_states[user_id]["item_id"]]
        
        pay_text = (
            f"🎁 Получатель: `{text}`\n"
            f"🌟 Товар: {item['amount']} ⭐\n"
            f"💰 К оплате: **{item['price']} ₽**\n\n"
            f"💳 **Реквизиты для перевода:**\n"
            f"Банк: {BANK_NAME}\n"
            f"Получатель: {RECIPIENT_NAME}\n"
            f"Номер карты: `{CARD_NUMBER}`\n\n"
            f"📌 *Нажми на номер карты, чтобы скопировать.*\n\n"
            f"После перевода нажми кнопку ниже и отправь фото чека."
        )
        
        keyboard = {
            "inline_keyboard": [
                [{"text": "📸 Я оплатил, отправить чек", "callback_data": "send_receipt"}],
                [{"text": "🆘 Поддержка", "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}]
            ]
        }
        
        try:
            tg("sendMessage", {
                "chat_id": chat_id,
                "text": pay_text,
                "parse_mode": "Markdown",
                "reply_markup": keyboard
            })
        except Exception:
            send(chat_id, pay_text, keyboard)
        return

    # Ждем чек
    if user_id in user_states and user_states[user_id].get("status") == "waiting_receipt":
        if not message.get("photo"):
            send(chat_id, "⚠️ Пожалуйста, отправь именно фото (скриншот) чека.")
            return
        
        order_info = user_states[user_id]
        amount = order_info["amount"]
        price = order_info["price"]
        recipient = order_info.get("recipient", "не указан")
        order_id = uuid.uuid4().hex[:8]
        
        photo_id = message["photo"][-1]["file_id"]
        
        db.execute("""
            INSERT INTO orders (id, buyer, buyer_username, recipient, stars, price, status, receipt_photo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_id, user_id, username, recipient, amount, price, "waiting_check", photo_id))
        db.commit()
        
        keyboard = {
            "inline_keyboard": [[{
                "text": "✅ Подтвердить оплату",
                "callback_data": "confirm:" + order_id
            }]]
        }
        
        caption = (
            f"🎄 **НОВЫЙ ЗАКАЗ В ПЯТЁРОЧКЕ** 🎄\n\n"
            f"🆔 Заказ: {order_id}\n"
            f"👤 Покупатель: @{username} (ID: {user_id})\n"
            f"🎯 Получатель звезд: {recipient}\n"
            f"🌟 Товар: {amount} ⭐\n"
            f"💰 Сумма: {price} ₽\n\n"
            f"Проверь чек и нажми кнопку ниже."
        )
        
        send_photo_to_admin(photo_id, caption, keyboard)
        
        user_states.pop(user_id, None)
        send(chat_id, "✅ Чек отправлен на проверку. Ожидай подтверждения. Спасибо! 🎅")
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

    if data.startswith("buy:"):
        item_id = data.split(":", 1)[1]
        item = CATALOG.get(item_id)
        if not item:
            send(chat_id, "Товар не найден.")
            return

        user_states[user_id] = {
            "status": "waiting_username",
            "amount": item["amount"],
            "price": item["price"],
            "item_id": item_id
        }
        
        send(
            chat_id, 
            "🎅 Отлично! Кому отправим звезды?\n\n"
            "Введи юзернейм получателя (например, `@username`) или его ID:"
        )
        return

    if data == "send_receipt":
        if user_id not in user_states:
            send(chat_id, "Сначала выбери товар из каталога.")
            return
            
        user_states[user_id]["status"] = "waiting_receipt"
        send(chat_id, "📸 Отправь сюда фото (скриншот) чека об оплате.")
        return

    if data.startswith("confirm:"):
        if user_id != ADMIN_ID:
            return
        order_id = data.split(":", 1)[1]
        order = db.execute("SELECT buyer, stars, recipient FROM orders WHERE id = ?", (order_id,)).fetchone()
        
        if not order:
            send(chat_id, "Заказ не найден.")
            return
            
        buyer_id, amount, recipient = order
        
        db.execute("UPDATE orders SET status='paid' WHERE id=?", (order_id,))
        db.commit()
        
        send(chat_id, f"✅ Заказ {order_id} подтвержден. Звезды зачислены.")
        
        try:
            send(buyer_id, 
                f"🎉 **Оплата подтверждена!**\n\n"
                f"Твои {amount} ⭐ успешно зачислены на аккаунт `{recipient}`.\n"
                f"Спасибо за покупку в Пятёрочке Stars! 🎄🎅"
            )
        except Exception:
            pass
        return

# =========================
# ЗАПУСК
# =========================
def main():
    print("🎄 Пятёрочка Stars запускается...")
    try:
        bot = tg("getMe")
        print("Бот запущен!")
        print("Имя:", bot.get("username"))
    except Exception as e:
        print("ОШИБКА ТОКЕНА!", e)
        return

    offset = None
    while True:
        try:
            params = {
                "timeout": 25,
                "allowed_updates": ["message", "callback_query"]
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

        except KeyboardInterrupt:
            print("Бот остановлен.")
            break
        except Exception as error:
            print("Ошибка:", error)
            time.sleep(3)

if __name__ == "__main__":
    main()
