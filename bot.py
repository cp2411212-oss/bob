import os
import json
import time
import sqlite3
import uuid
import re
import urllib.request
import urllib.error

# =========================
# НАСТРОЙКИ
# =========================
TOKEN = "9219587274:AAF3fHOPWSui4tFxjmdmuetgTFrdidzZXwI"
ADMIN_ID = 8930073392

# Укажи юзернейм для чеков (если пусто "", чеки идут на ADMIN_ID)
RECEIPT_USERNAME = "@tvorkov" 

# Реквизиты для оплаты
CARD_NUMBER = "2202208901932930"
BANK_NAME = "Сбербанк"
RECIPIENT_NAME = "Александр"

SUPPORT_USERNAME = "@tvorkov" 

API = f"https://api.telegram.org/bot{TOKEN}/"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "shop.db")

# =========================
# КАТАЛОГ (Добавлен Premium)
# =========================
CATALOG = {
    "43":      {"id": "43",      "amount": 43,  "price": 77,  "type": "stars"},
    "75":      {"id": "75",      "amount": 75,  "price": 130, "type": "stars"},
    "150":     {"id": "150",     "amount": 150, "price": 220, "type": "stars"},
    "200":     {"id": "200",     "amount": 200, "price": 320, "type": "stars"},
    "premium": {"id": "premium", "amount": 1,   "price": 400, "type": "premium"},
}

# =========================
# СЛОВАРИ ПЕРЕВОДОВ
# =========================
TEXTS = {
    "ru": {
        "welcome": "🎄 **С наступающим Новым Годом!** 🎅\n\nДобро пожаловать в **Пятёрочка Stars**! ❄️\nВыбирай, что хочешь купить:",
        "btn_buy": "🌟 Купить звезды 🎄",
        "btn_catalog": "🎁 Каталог товаров",
        "btn_premium": "💎 Telegram Premium — 400 ₽",
        "btn_support": "🆘 Поддержка",
        "btn_lang": "🌐 Язык / Language",
        "btn_back": "⬅️ Назад",
        "btn_receipt": "📸 Я оплатил, отправить чек",
        "catalog_title": "🎄 **Пятёрочка Stars** 🎅\n\n🌟 Новогодний каталог! Выбери товар:",
        "ask_username": "🎅 Отлично! Кому отправить?\n\nВведи юзернейм (например, `@username`) или числовой ID:",
        "invalid_user": "⚠️ Неверный формат! Введи @username или числовой ID.",
        "pay_stars": "🎁 Получатель: `{recipient}`\n🌟 Товар: {amount} ⭐\n💰 К оплате: **{price} ₽**\n\n💳 **Реквизиты:**\nБанк: {bank}\nПолучатель: {name}\nКарта: `{card}`\n\n📌 *Нажми на карту, чтобы скопировать.*\n\nПосле перевода нажми кнопку ниже.",
        "pay_premium": "🎁 Получатель: `{recipient}`\n💎 Товар: Telegram Premium\n💰 К оплате: **{price} ₽**\n\n💳 **Реквизиты:**\nБанк: {bank}\nПолучатель: {name}\nКарта: `{card}`\n\n📌 *Нажми на карту, чтобы скопировать.*\n\nПосле перевода нажми кнопку ниже.",
        "send_receipt": "📸 Отправь сюда фото (скриншот) чека об оплате.",
        "receipt_ok": "✅ Чек отправлен на проверку!\n\n⏳ Заказ в обработке. Пожалуйста, ожидайте до 15 минут.",
        "only_photo": "⚠️ Пожалуйста, отправь именно фото (скриншот) чека.",
        "already_sent": "⚠️ Ты уже отправил чек! Ожидай проверки.",
        "order_confirmed": "🎉 **Оплата подтверждена!**\n\nТвой товар успешно зачислен на аккаунт `{recipient}`.\nСпасибо за покупку в Пятёрочке Stars! 🎄🎅",
        "choose_lang": "🌐 Выбери язык / Choose language:",
        "lang_set": "🇷🇺 Язык установлен: Русский",
    },
    "en": {
        "welcome": "🎄 **Happy New Year!** 🎅\n\nWelcome to **Pyaterochka Stars**! ❄️\nChoose what you want to buy:",
        "btn_buy": "🌟 Buy Stars 🎄",
        "btn_catalog": "🎁 Catalog",
        "btn_premium": "💎 Telegram Premium — 400 ₽",
        "btn_support": "🆘 Support",
        "btn_lang": "🌐 Язык / Language",
        "btn_back": "⬅️ Back",
        "btn_receipt": "📸 I paid, send receipt",
        "catalog_title": "🎄 **Pyaterochka Stars** 🎅\n\n🌟 New Year Catalog! Choose an item:",
        "ask_username": "🎅 Great! Who to send to?\n\nEnter username (e.g., `@username`) or numeric ID:",
        "invalid_user": "⚠️ Invalid format! Enter @username or numeric ID.",
        "pay_stars": "🎁 Recipient: `{recipient}`\n🌟 Item: {amount} ⭐\n💰 To pay: **{price} ₽**\n\n💳 **Payment details:**\nBank: {bank}\nRecipient: {name}\nCard: `{card}`\n\n📌 *Tap the card number to copy.*\n\nAfter payment, click the button below.",
        "pay_premium": "🎁 Recipient: `{recipient}`\n💎 Item: Telegram Premium\n💰 To pay: **{price} ₽**\n\n💳 **Payment details:**\nBank: {bank}\nRecipient: {name}\nCard: `{card}`\n\n📌 *Tap the card number to copy.*\n\nAfter payment, click the button below.",
        "send_receipt": "📸 Send a photo (screenshot) of the receipt here.",
        "receipt_ok": "✅ Receipt sent for verification!\n\n⏳ Order is processing. Please wait up to 15 minutes.",
        "only_photo": "⚠️ Please send a photo (screenshot) of the receipt.",
        "already_sent": "⚠️ You already sent a receipt! Please wait.",
        "order_confirmed": "🎉 **Payment confirmed!**\n\nYour item has been credited to `{recipient}`.\nThank you for shopping at Pyaterochka Stars! 🎄🎅",
        "choose_lang": "🌐 Choose language / Выбери язык:",
        "lang_set": "🇬🇧 Language set: English",
    }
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
    item_type TEXT,
    amount INTEGER,
    price INTEGER,
    status TEXT,
    receipt_photo TEXT
)
""")
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    lang TEXT
)
""")
db.commit()

# Состояния пользователей (временные)
user_states = {}

def get_lang(user_id):
    row = db.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return row[0] if row else "ru"

def set_lang(user_id, lang):
    db.execute("INSERT OR REPLACE INTO users (user_id, lang) VALUES (?, ?)", (user_id, lang))
    db.commit()

# =========================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# =========================
def is_valid_target(target):
    if target.isdigit():
        return True
    if re.match(r"^@[a-zA-Z0-9_]{5,32}$", target):
        return True
    return False

# =========================
# TELEGRAM API
# =========================
def tg(method, params=None):
    data = json.dumps(params or {}).encode("utf-8")
    req = urllib.request.Request(API + method, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        if not res.get("ok"):
            raise Exception(res.get("description", "Error"))
        return res["result"]
    except urllib.error.HTTPError as e:
        raise Exception(e.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as e:
        raise Exception(f"Network error: {e.reason}")

def send(chat_id, text, keyboard=None):
    params = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    if keyboard:
        params["reply_markup"] = keyboard
    try:
        return tg("sendMessage", params)
    except Exception as e:
        print(f"Send error to {chat_id}: {e}")
        # Если Markdown сломался, отправляем без него
        params.pop("parse_mode", None)
        try: return tg("sendMessage", params)
        except: pass

def answer_callback(callback_id):
    try: tg("answerCallbackQuery", {"callback_query_id": callback_id})
    except: pass

def send_photo_to_admin(photo_id, caption, keyboard=None):
    target = RECEIPT_USERNAME if RECEIPT_USERNAME.startswith("@") else ADMIN_ID
    params = {"chat_id": target, "photo": photo_id, "caption": caption, "parse_mode": "Markdown"}
    if keyboard: params["reply_markup"] = keyboard
    try:
        return tg("sendPhoto", params)
    except Exception as e:
        print(f"Photo error: {e}")
        params["chat_id"] = ADMIN_ID
        try: return tg("sendPhoto", params)
        except Exception as e2: print(f"Final photo error: {e2}")

# =========================
# МЕНЮ
# =========================
def show_main_menu(chat_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    
    keyboard = {
        "inline_keyboard": [
            [{"text": t["btn_catalog"], "callback_data": "catalog"}],
            [{"text": t["btn_support"], "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}],
            [{"text": t["btn_lang"], "callback_data": "change_lang"}]
        ]
    }
    send(chat_id, t["welcome"], keyboard)

def show_catalog(chat_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    buttons = []
    
    for item in CATALOG.values():
        if item["type"] == "stars":
            name = f"❄️ {item['amount']} ⭐ — {item['price']} ₽ 🎄"
        else:
            name = f"💎 Telegram Premium — {item['price']} ₽"
        buttons.append([{"text": name, "callback_data": "buy:" + item["id"]}])
    
    buttons.append([{"text": t["btn_back"], "callback_data": "main_menu"}])
    
    send(chat_id, t["catalog_title"], {"inline_keyboard": buttons})

# =========================
# ОБРАБОТКА СООБЩЕНИЙ
# =========================
def handle_message(message):
    chat_id = message["chat"]["id"]
    user_id = message["from"]["id"]
    text = message.get("text", "")
    username = message["from"].get("username", "нет_юзернейма")
    state = user_states.get(user_id, {})
    
    lang = get_lang(user_id)
    t = TEXTS[lang]

    if text == "/start":
        user_states.pop(user_id, None)
        show_main_menu(chat_id, user_id)
        return

    if text == "/cancel":
        user_states.pop(user_id, None)
        send(chat_id, "❌ Отменено / Canceled")
        show_main_menu(chat_id, user_id)
        return

    if text == "/lang":
        keyboard = {"inline_keyboard": [
            [{"text": "🇷🇺 Русский", "callback_data": "set_lang_ru"}],
            [{"text": "🇬🇧 English", "callback_data": "set_lang_en"}]
        ]}
        send(chat_id, t["choose_lang"], keyboard)
        return

    # Шаг 1: Ввод получателя
    if state.get("status") == "waiting_username":
        if not is_valid_target(text):
            send(chat_id, t["invalid_user"])
            return
        
        state["recipient"] = text
        state["status"] = "awaiting_payment"
        user_states[user_id] = state
        
        item = CATALOG[state["item_id"]]
        if item["type"] == "stars":
            pay_text = t["pay_stars"].format(
                recipient=text, amount=item["amount"], price=item["price"], 
                bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER
            )
        else:
            pay_text = t["pay_premium"].format(
                recipient=text, price=item["price"], 
                bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER
            )
            
        keyboard = {"inline_keyboard": [[{"text": t["btn_receipt"], "callback_data": "send_receipt"}]]}
        send(chat_id, pay_text, keyboard)
        return

    # Шаг 2: Прием чека
    if state.get("status") == "waiting_receipt":
        if not message.get("photo"):
            send(chat_id, t["only_photo"])
            return
        if state.get("receipt_sent"):
            send(chat_id, t["already_sent"])
            return
        
        state["receipt_sent"] = True
        amount = state["amount"]
        price = state["price"]
        recipient = state["recipient"]
        item_type = state["type"]
        order_id = uuid.uuid4().hex[:8]
        photo_id = message["photo"][-1]["file_id"]
        
        db.execute("""
            INSERT INTO orders (id, buyer, buyer_username, recipient, item_type, amount, price, status, receipt_photo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_id, user_id, username, recipient, item_type, amount, price, "waiting_check", photo_id))
        db.commit()
        
        keyboard = {"inline_keyboard": [[{"text": "✅ Подтвердить / Confirm", "callback_data": "confirm:" + order_id}]]}
        
        item_name = f"{amount} ⭐" if item_type == "stars" else "Telegram Premium"
        caption = (
            f"🎄 **НОВЫЙ ЗАКАЗ / NEW ORDER** 🎄\n\n"
            f"🆔 ID: {order_id}\n"
            f"👤 Покупатель: @{username} (ID: {user_id})\n"
            f"🎯 Получатель: {recipient}\n"
            f"🎁 Товар: {item_name}\n"
            f"💰 Сумма: {price} ₽\n\n"
            f"Проверь чек и нажми кнопку."
        )
        
        send_photo_to_admin(photo_id, caption, keyboard)
        user_states.pop(user_id, None)
        send(chat_id, t["receipt_ok"])
        return

# =========================
# ОБРАБОТКА КНОПОК
# =========================
def handle_callback(query):
    data = query.get("data", "")
    user_id = query["from"]["id"]
    chat_id = query["message"]["chat"]["id"]
    state = user_states.get(user_id, {})
    lang = get_lang(user_id)
    t = TEXTS[lang]

    answer_callback(query["id"])

    if data == "main_menu":
        user_states.pop(user_id, None)
        show_main_menu(chat_id, user_id)
        return

    if data == "catalog":
        user_states.pop(user_id, None)
        show_catalog(chat_id, user_id)
        return

    if data == "change_lang":
        keyboard = {"inline_keyboard": [
            [{"text": "🇷🇺 Русский", "callback_data": "set_lang_ru"}],
            [{"text": "🇬🇧 English", "callback_data": "set_lang_en"}]
        ]}
        send(chat_id, t["choose_lang"], keyboard)
        return

    if data.startswith("set_lang_"):
        new_lang = data.split("_")[-1]
        set_lang(user_id, new_lang)
        send(chat_id, TEXTS[new_lang]["lang_set"])
        show_main_menu(chat_id, user_id)
        return

    if data.startswith("buy:"):
        item_id = data.split(":", 1)[1]
        item = CATALOG.get(item_id)
        if not item: return

        user_states[user_id] = {
            "status": "waiting_username",
            "amount": item["amount"],
            "price": item["price"],
            "item_id": item_id,
            "type": item["type"],
            "receipt_sent": False
        }
        send(chat_id, t["ask_username"])
        return

    if data == "send_receipt":
        if state.get("status") != "awaiting_payment":
            return
        state["status"] = "waiting_receipt"
        user_states[user_id] = state
        send(chat_id, t["send_receipt"])
        return

    if data.startswith("confirm:"):
        if user_id != ADMIN_ID and str(user_id) != str(RECEIPT_USERNAME):
            return
            
        order_id = data.split(":", 1)[1]
        order = db.execute("SELECT buyer, amount, recipient, item_type, status FROM orders WHERE id = ?", (order_id,)).fetchone()
        
        if not order or order[4] != "waiting_check":
            return
            
        buyer_id, amount, recipient, item_type, _ = order
        
        db.execute("UPDATE orders SET status='paid' WHERE id=?", (order_id,))
        db.commit()
        
        send(chat_id, f"✅ Заказ {order_id} подтвержден.")
        
        buyer_lang = get_lang(buyer_id)
        buyer_t = TEXTS[buyer_lang]
        
        item_name = f"{amount} ⭐" if item_type == "stars" else "Telegram Premium"
        
        try:
            send(buyer_id, f"🎉 Оплата подтверждена!\nТовар: {item_name}\nПолучатель: `{recipient}`\nСпасибо за покупку! 🎄")
        except: pass
        return

# =========================
# ЗАПУСК
# =========================
def main():
    print("🎄 Бот запускается...")
    try:
        bot = tg("getMe")
        print("Бот запущен! Имя:", bot.get("username"))
    except Exception as e:
        print("ОШИБКА ТОКЕНА!", e)
        return

    offset = None
    while True:
        try:
            params = {"timeout": 25, "allowed_updates": ["message", "callback_query"]}
            if offset is not None: params["offset"] = offset

            updates = tg("getUpdates", params)
            for update in updates:
                offset = update["update_id"] + 1
                if "message" in update:
                    handle_message(update["message"])
                elif "callback_query" in update:
                    handle_callback(update["callback_query"])
        except KeyboardInterrupt:
            break
        except Exception as error:
            print("Ошибка:", error)
            time.sleep(3)

if __name__ == "__main__":
    main()
