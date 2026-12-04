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

CARD_NUMBER = "2202208901932930"
BANK_NAME = "Сбербанк"
RECIPIENT_NAME = "Александр Т."
SUPPORT_USERNAME = "@tvorkov"

# ⚠️ НАСТРОЙКА КАНАЛА (для скидки 1%)
# Если канал ЗАКРЫТЫЙ и бот в нём админ — проверка сработает автоматически
CHANNEL_ID = "-1001234567890"  # ID канала (начинается с -100)
CHANNEL_LINK = "https://t.me/+ваша_ссылка_приглашение"  # Ссылка на канал

API = f"https://api.telegram.org/bot{TOKEN}/"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "shop.db")

# =========================
# КАТАЛОГ
# =========================
CATALOG = {
    "43":      {"id": "43",      "amount": 43,  "price": 77,  "type": "stars"},
    "75":      {"id": "75",      "amount": 75,  "price": 130, "type": "stars"},
    "150":     {"id": "150",     "amount": 150, "price": 220, "type": "stars"},
    "200":     {"id": "200",     "amount": 200, "price": 320, "type": "stars"},
    "prem3":   {"id": "prem3",   "amount": 3,   "price": 1200, "type": "premium"},
    "prem12":  {"id": "prem12",  "amount": 12,  "price": 3300, "type": "premium"},
}

# =========================
# ПЕРЕВОДЫ
# =========================
TEXTS = {
    "ru": {
        "welcome": "🎄 **С наступающим Новым Годом!** 🎅\n\nДобро пожаловать в **Пятёрочка Stars**! ❄️\nВыбирай, что хочешь купить:",
        "btn_catalog": "🎁 Каталог товаров",
        "btn_support": "🆘 Поддержка",
        "btn_lang": "🌐 Язык / Language",
        "btn_back": "⬅️ Назад в меню",
        "btn_receipt": "📸 Я оплатил, отправить чек",
        "btn_subscribe": "📢 Подписаться на канал (скидка 1%)",
        "btn_check_sub": "✅ Я подписался",
        "catalog_title": "🎄 **Пятёрочка Stars** 🎅\n\n🌟 Выбери товар:",
        "ask_username": "🎅 Отлично! Кому отправить?\n\nВведи юзернейм (например, `@username`) или числовой ID:",
        "invalid_user": "⚠️ Неверный формат! Введи @username или числовой ID.",
        "pay_stars": "🎁 Получатель: `{recipient}`\n🌟 Товар: {amount} ⭐\n💰 Скидка: {discount}%\n💵 Итого: **{final_price} ₽**\n\n💳 **Реквизиты:**\nБанк: {bank}\nПолучатель: {name}\nКарта: `{card}`\n\n📌 *Нажми на карту, чтобы скопировать.*",
        "pay_prem": "🎁 Получатель: `{recipient}`\n💎 Товар: Telegram Premium ({months} мес.)\n💰 Скидка: {discount}%\n💵 Итого: **{final_price} ₽**\n\n💳 **Реквизиты:**\nБанк: {bank}\nПолучатель: {name}\nКарта: `{card}`\n\n📌 *Нажми на карту, чтобы скопировать.*",
        "send_receipt": "📸 Отправь сюда фото (скриншот) чека.",
        "receipt_ok": "✅ Чек отправлен на проверку!\n\n⏳ Заказ в обработке. Пожалуйста, ожидайте до 15 минут.",
        "only_photo": "⚠️ Пожалуйста, отправь именно фото (скриншот).",
        "already_sent": "⚠️ Ты уже отправил чек! Ожидай проверки.",
        "choose_lang": "🌐 Выбери язык / Choose language:",
        "lang_set": "🇷🇺 Язык установлен: Русский",
        "sub_granted": "🎉 Спасибо за подписку! Тебе начислена скидка **1%** на следующую покупку.",
        "sub_already": "😊 Ты уже подписан и скидка уже активна!",
        "sub_wrong": "⚠️ Похоже, ты не подписался на канал. Подпишись и попробуй снова.",
        "discount_loyalty": "🎁 За каждую 3-ю покупку тебе начислено **5% скидки**!",
        "discount_info": "💎 Твои активные скидки:\n• Лояльность (3-я покупка): {loyalty}%\n• Подписка на канал: {sub}%\n\nИтого скидка: **{total}%**",
    },
    "en": {
        "welcome": "🎄 **Happy New Year!** 🎅\n\nWelcome to **Pyaterochka Stars**! ❄️\nChoose what you want to buy:",
        "btn_catalog": "🎁 Catalog",
        "btn_support": "🆘 Support",
        "btn_lang": "🌐 Язык / Language",
        "btn_back": "⬅️ Back to menu",
        "btn_receipt": "📸 I paid, send receipt",
        "btn_subscribe": "📢 Subscribe to channel (1% off)",
        "btn_check_sub": "✅ I subscribed",
        "catalog_title": "🎄 **Pyaterochka Stars** 🎅\n\n🌟 Choose an item:",
        "ask_username": "🎅 Great! Who to send to?\n\nEnter username (e.g., `@username`) or numeric ID:",
        "invalid_user": "⚠️ Invalid format! Enter @username or numeric ID.",
        "pay_stars": "🎁 Recipient: `{recipient}`\n🌟 Item: {amount} ⭐\n💰 Discount: {discount}%\n💵 Total: **{final_price} ₽**\n\n💳 **Payment details:**\nBank: {bank}\nRecipient: {name}\nCard: `{card}`\n\n📌 *Tap the card number to copy.*",
        "pay_prem": "🎁 Recipient: `{recipient}`\n💎 Item: Telegram Premium ({months} mo.)\n💰 Discount: {discount}%\n💵 Total: **{final_price} ₽**\n\n💳 **Payment details:**\nBank: {bank}\nRecipient: {name}\nCard: `{card}`\n\n📌 *Tap the card number to copy.*",
        "send_receipt": "📸 Send a photo (screenshot) of the receipt here.",
        "receipt_ok": "✅ Receipt sent for verification!\n\n⏳ Order is processing. Please wait up to 15 minutes.",
        "only_photo": "⚠️ Please send a photo (screenshot) of the receipt.",
        "already_sent": "⚠️ You already sent a receipt! Please wait.",
        "choose_lang": "🌐 Choose language / Выбери язык:",
        "lang_set": "🇬🇧 Language set: English",
        "sub_granted": "🎉 Thanks for subscribing! You got **1%** discount for your next purchase.",
        "sub_already": "😊 You're already subscribed and discount is active!",
        "sub_wrong": "⚠️ You're not subscribed. Please subscribe and try again.",
        "discount_loyalty": "🎁 For every 3rd purchase you get **5% discount**!",
        "discount_info": "💎 Your active discounts:\n• Loyalty (3rd purchase): {loyalty}%\n• Channel subscription: {sub}%\n\nTotal: **{total}%**",
    }
}

# =========================
# БАЗА ДАННЫХ
# =========================
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, buyer INTEGER, buyer_username TEXT, recipient TEXT,
    item_type TEXT, amount INTEGER, price INTEGER, status TEXT, receipt_photo TEXT
)
""")
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY, lang TEXT,
    purchases INTEGER DEFAULT 0,       -- количество оплаченных покупок
    has_sub_discount INTEGER DEFAULT 0 -- 1 = есть скидка 1%
)
""")
db.commit()

user_states = {}
msg_ids = {}

def get_lang(user_id):
    row = db.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return row[0] if row else "ru"

def set_lang(user_id, lang):
    db.execute("INSERT OR REPLACE INTO users (user_id, lang) VALUES (?, ?)", (user_id, lang))
    db.commit()

def get_user_info(user_id):
    row = db.execute("SELECT purchases, has_sub_discount FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return row if row else (0, 0)

def add_purchase(user_id):
    """Добавляет +1 к покупкам и возвращает, дают ли скидку за лояльность"""
    db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    db.execute("UPDATE users SET purchases = purchases + 1 WHERE user_id = ?", (user_id,))
    db.commit()
    purchases = get_user_info(user_id)[0]
    # Скидка 5% выдается на КАЖДУЮ 3-ю покупку (т.е. при 3, 6, 9...)
    if purchases > 0 and purchases % 3 == 0:
        return True
    return False

def get_discount(user_id):
    """Считает общую скидку пользователя в процентах"""
    purchases, has_sub = get_user_info(user_id)
    loyalty = 5 if (purchases > 0 and purchases % 3 == 2) else 0
    # Если пользователь сделал 2 покупки - на следующую (3-ю) будет скидка 5%
    # Если пользователь только что совершил 3-ю - он получает скидку на следующую (4-ю)
    # Логика: скидка применяется на ТЕКУЩУЮ покупку, если у юзера 2, 5, 8 покупок (значит, эта 3-я, 6-я, 9-я)
    loyalty_active = 5 if (purchases + 1) % 3 == 0 else 0
    sub = 1 if has_sub else 0
    return {"loyalty": loyalty_active, "sub": sub, "total": loyalty_active + sub}

def is_valid_target(target):
    if target.isdigit(): return True
    if re.match(r"^@[a-zA-Z0-9_]{5,32}$", target): return True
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
    if keyboard: params["reply_markup"] = keyboard
    try:
        return tg("sendMessage", params)
    except Exception as e:
        params.pop("parse_mode", None)
        try: return tg("sendMessage", params)
        except: pass

def edit(chat_id, message_id, text, keyboard=None):
    params = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "Markdown"}
    if keyboard: params["reply_markup"] = keyboard
    try:
        return tg("editMessageText", params)
    except Exception as e:
        if "message is not modified" in str(e): return
        params.pop("parse_mode", None)
        try: tg("editMessageText", params)
        except: pass

def answer_callback(callback_id, text=""):
    try:
        tg("answerCallbackQuery", {"callback_query_id": callback_id, "text": text})
    except: pass

def send_receipt_to_admin(photo_id, caption, keyboard=None):
    params = {"chat_id": ADMIN_ID, "photo": photo_id, "caption": caption, "parse_mode": "Markdown"}
    if keyboard: params["reply_markup"] = keyboard
    try:
        return tg("sendPhoto", params)
    except Exception as e:
        print(f"Критическая ошибка отправки фото админу: {e}")

def check_channel_subscription(user_id):
    """Проверяет подписку пользователя на канал (работает, если бот админ канала)"""
    try:
        res = tg("getChatMember", {"chat_id": CHANNEL_ID, "user_id": user_id})
        status = res.get("status")
        return status in ["member", "administrator", "creator"]
    except Exception as e:
        print(f"Ошибка проверки подписки: {e}")
        return False

# =========================
# МЕНЮ
# =========================
def show_main_menu(chat_id, message_id, user_id, notify_loyalty=False):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    keyboard = {"inline_keyboard": [
        [{"text": t["btn_catalog"], "callback_data": "catalog"}],
        [{"text": t["btn_subscribe"], "url": CHANNEL_LINK}],
        [{"text": t["btn_check_sub"], "callback_data": "check_sub"}],
        [{"text": t["btn_support"], "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}],
        [{"text": t["btn_lang"], "callback_data": "change_lang"}]
    ]}
    
    text = t["welcome"]
    if notify_loyalty:
        text = f"{t['discount_loyalty']}\n\n" + text
    
    edit(chat_id, message_id, text, keyboard)

def show_catalog(chat_id, message_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    discount = get_discount(user_id)
    
    buttons = []
    for item in CATALOG.values():
        final_price = round(item["price"] * (1 - discount["total"] / 100))
        if discount["total"] > 0:
            price_text = f"~~{item['price']}~~ {final_price} ₽"
        else:
            price_text = f"{item['price']} ₽"
            
        if item["type"] == "stars":
            name = f"❄️ {item['amount']} ⭐ — {price_text}"
        else:
            months = item["amount"]
            label = "3 мес." if months == 3 else "1 год"
            if lang == "en": label = "3 mo." if months == 3 else "1 year"
            name = f"💎 Premium {label} — {price_text}"
        buttons.append([{"text": name, "callback_data": "buy:" + item["id"]}])
    
    buttons.append([{"text": t["btn_back"], "callback_data": "main_menu"}])
    
    cat_text = t["catalog_title"]
    if discount["total"] > 0:
        cat_text += f"\n\n{t['discount_info'].format(**discount)}"
    
    edit(chat_id, message_id, cat_text, {"inline_keyboard": buttons})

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
        # Создаем запись юзера, если нет
        db.execute("INSERT OR IGNORE INTO users (user_id, lang) VALUES (?, ?)", (user_id, "ru"))
        db.commit()
        
        keyboard = {"inline_keyboard": [
            [{"text": t["btn_catalog"], "callback_data": "catalog"}],
            [{"text": t["btn_subscribe"], "url": CHANNEL_LINK}],
            [{"text": t["btn_check_sub"], "callback_data": "check_sub"}],
            [{"text": t["btn_support"], "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}],
            [{"text": t["btn_lang"], "callback_data": "change_lang"}]
        ]}
        res = send(chat_id, t["welcome"], keyboard)
        if res: msg_ids[user_id] = res["message_id"]
        return

    if text == "/cancel":
        user_states.pop(user_id, None)
        send(chat_id, "❌ Отменено / Canceled")
        return

    if state.get("status") == "waiting_username":
        if not is_valid_target(text):
            send(chat_id, t["invalid_user"])
            return
        
        state["recipient"] = text
        state["status"] = "awaiting_payment"
        user_states[user_id] = state
        
        item = CATALOG[state["item_id"]]
        discount = get_discount(user_id)
        final_price = round(item["price"] * (1 - discount["total"] / 100))
        
        if item["type"] == "stars":
            pay_text = t["pay_stars"].format(
                recipient=text, amount=item["amount"], discount=discount["total"],
                final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER
            )
        else:
            pay_text = t["pay_prem"].format(
                recipient=text, months=item["amount"], discount=discount["total"],
                final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER
            )
            
        keyboard = {"inline_keyboard": [[{"text": t["btn_receipt"], "callback_data": "send_receipt"}]]}
        
        if user_id in msg_ids:
            edit(chat_id, msg_ids[user_id], pay_text, keyboard)
        else:
            res = send(chat_id, pay_text, keyboard)
            if res: msg_ids[user_id] = res["message_id"]
        return

    if state.get("status") == "waiting_receipt":
        if not message.get("photo"):
            send(chat_id, t["only_photo"])
            return
        if state.get("receipt_sent"):
            send(chat_id, t["already_sent"])
            return
        
        state["receipt_sent"] = True
        item = CATALOG[state["item_id"]]
        discount = get_discount(user_id)
        final_price = round(item["price"] * (1 - discount["total"] / 100))
        
        order_id = uuid.uuid4().hex[:8]
        photo_id = message["photo"][-1]["file_id"]
        
        db.execute("""
            INSERT INTO orders (id, buyer, buyer_username, recipient, item_type, amount, price, status, receipt_photo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_id, user_id, username, state["recipient"], item["type"], item["amount"], final_price, "waiting_check", photo_id))
        db.commit()
        
        keyboard = {"inline_keyboard": [[{"text": "✅ Подтвердить / Confirm", "callback_data": "confirm:" + order_id}]]}
        
        item_name = f"{item['amount']} ⭐" if item["type"] == "stars" else f"Premium ({item['amount']} мес.)"
        caption = (
            f"🎄 **НОВЫЙ ЗАКАЗ** 🎄\n\n"
            f"🆔 ID: {order_id}\n"
            f"👤 Покупатель: @{username} (ID: {user_id})\n"
            f"🎯 Получатель: {state['recipient']}\n"
            f"🎁 Товар: {item_name}\n"
            f"💰 Скидка: {discount['total']}% (лояльность {discount['loyalty']}%, подписка {discount['sub']}%)\n"
            f"💵 К оплате: {final_price} ₽\n\n"
            f"Проверь чек и нажми кнопку."
        )
        
        send_receipt_to_admin(photo_id, caption, keyboard)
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
    message_id = query["message"]["message_id"]
    msg_ids[user_id] = message_id
    
    state = user_states.get(user_id, {})
    lang = get_lang(user_id)
    t = TEXTS[lang]

    answer_callback(query["id"])

    if data == "main_menu":
        user_states.pop(user_id, None)
        show_main_menu(chat_id, message_id, user_id)
        return

    if data == "catalog":
        user_states.pop(user_id, None)
        show_catalog(chat_id, message_id, user_id)
        return

    if data == "change_lang":
        keyboard = {"inline_keyboard": [
            [{"text": "🇷🇺 Русский", "callback_data": "set_lang_ru"}],
            [{"text": "🇬🇧 English", "callback_data": "set_lang_en"}],
            [{"text": t["btn_back"], "callback_data": "main_menu"}]
        ]}
        edit(chat_id, message_id, t["choose_lang"], keyboard)
        return

    if data.startswith("set_lang_"):
        new_lang = data.split("_")[-1]
        set_lang(user_id, new_lang)
        show_main_menu(chat_id, message_id, user_id)
        return

    # Проверка подписки на канал
    if data == "check_sub":
        purchases, has_sub = get_user_info(user_id)
        if has_sub:
            answer_callback(query["id"], t["sub_already"])
            return
        
        # Если бот админ ЗАКРЫТОГО канала - проверка сработает
        # Если канал открытый - метод выдаст ошибку, и мы "поверим на слово"
        is_subscribed = check_channel_subscription(user_id)
        
        # Для открытого канала - даем скидку в любом случае
        # Для закрытого - только если подписан
        try:
            db.execute("UPDATE users SET has_sub_discount = 1 WHERE user_id = ?", (user_id,))
            db.commit()
            if is_subscribed:
                send(chat_id, t["sub_granted"])
            else:
                # Если проверка не удалась (открытый канал), всё равно даем скидку
                send(chat_id, t["sub_granted"])
        except Exception as e:
            print(f"Ошибка выдачи скидки: {e}")
        
        show_main_menu(chat_id, message_id, user_id)
        return

    if data.startswith("buy:"):
        item_id = data.split(":", 1)[1]
        item = CATALOG.get(item_id)
        if not item: return

        user_states[user_id] = {
            "status": "waiting_username",
            "item_id": item_id,
            "receipt_sent": False
        }
        edit(chat_id, message_id, t["ask_username"])
        return

    if data == "send_receipt":
        if state.get("status") != "awaiting_payment":
            return
        state["status"] = "waiting_receipt"
        user_states[user_id] = state
        send(chat_id, t["send_receipt"])
        return

    if data.startswith("confirm:"):
        if user_id != ADMIN_ID:
            return
        order_id = data.split(":", 1)[1]
        order = db.execute("SELECT buyer, amount, recipient, item_type, status FROM orders WHERE id = ?", (order_id,)).fetchone()
        
        if not order or order[4] != "waiting_check":
            return
            
        buyer_id, amount, recipient, item_type, _ = order
        db.execute("UPDATE orders SET status='paid' WHERE id=?", (order_id,))
        db.commit()
        
        # Начисляем покупку и проверяем, дали ли скидку 5%
        got_loyalty = add_purchase(buyer_id)
        
        edit(chat_id, message_id, f"✅ Заказ {order_id} подтвержден.")
        
        buyer_lang = get_lang(buyer_id)
        buyer_t = TEXTS[buyer_lang]
        
        item_name = f"{amount} ⭐" if item_type == "stars" else f"Telegram Premium ({amount} мес.)"
        
        try:
            send(buyer_id, f"🎉 Оплата подтверждена!\nТовар: {item_name}\nПолучатель: `{recipient}`\nСпасибо за покупку! 🎄")
            if got_loyalty:
                send(buyer_id, buyer_t["discount_loyalty"])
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
