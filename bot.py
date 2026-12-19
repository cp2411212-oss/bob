import os
import json
import time
import sqlite3
import uuid
import re
import html
import traceback
import urllib.request
import urllib.error

# =========================
# НАСТРОЙКИ
# =========================
# ⚠️ ВСТАВЬ СВОЙ НОВЫЙ ТОКЕН ИЗ BOTFATHER
TOKEN = "9219587274:AAF3fHOPWSui4tFxjmdmuetgTFrdidzZXwI"
OWNER_ID = 8930073392

CARD_NUMBER = "2202208901932930"
BANK_NAME = "Сбербанк"
RECIPIENT_NAME = "Александр"
SUPPORT_USERNAME = "@tvorkov"

# Ссылка для оплаты (если есть). Если нет — оставь пустой строкой ""
PAYMENT_LINK = "https://www.sberbank.ru/ru/choise_bank?requisiteNumber=79954861125&bankCode=100000000111"

CHANNEL_ID = "@PIATEROCKASTARS"
CHANNEL_LINK = "https://t.me/piaterockastars"

REVIEWS_CHANNEL_ID = "@otpatorocka"
REVIEWS_CHANNEL_LINK = "https://t.me/otpatorocka"

ERROR_GROUP_ID = "@erorstars"
ERROR_GROUP_LINK = "https://t.me/erorstars"

API = f"https://api.telegram.org/bot{TOKEN}/"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "shop.db")
BOT_USERNAME = "patarockastars_bot"

promo_attempts = {}
user_states = {}
msg_ids = {}

# =========================
# КАТАЛОГ (ОБНОВЛЕННЫЕ ЦЕНЫ)
# =========================
CATALOG_STARS = {
    "50":    {"id": "50",    "amount": 50,    "price": 70},
    "75":    {"id": "75",    "amount": 75,    "price": 115},
    "100":   {"id": "100",   "amount": 100,   "price": 134},
    "150":   {"id": "150",   "amount": 150,   "price": 205},
    "250":   {"id": "250",   "amount": 250,   "price": 340},
    "350":   {"id": "350",   "amount": 350,   "price": 470},
    "500":   {"id": "500",   "amount": 500,   "price": 671},
    "750":   {"id": "750",   "amount": 750,   "price": 1010},
    "1000":  {"id": "1000",  "amount": 1000,  "price": 1350},
    "1500":  {"id": "1500",  "amount": 1500,  "price": 2020},
    "2500":  {"id": "2500",  "amount": 2500,  "price": 3352},
    "5000":  {"id": "5000",  "amount": 5000,  "price": 6700},
    "10000": {"id": "10000", "amount": 10000, "price": 13410},
}

CATALOG_PREMIUM = {
    "prem3": {"id": "prem3", "amount": 3,  "price": 1200},
    "prem12":{"id": "prem12","amount": 12, "price": 3300},
}

STARS_PAGES = [
    ["50", "75", "100", "150"],
    ["250", "350", "500", "750"],
    ["1000", "1500", "2500"],
    ["5000", "10000"],
]

def calc_price(stars):
    if stars < 100: return round(stars * 1.40)
    elif stars < 500: return round(stars * 1.36)
    elif stars < 1000: return round(stars * 1.35)
    else: return round(stars * 1.34)

TEXTS = {
    "welcome": "🎄 **С наступающим Новым Годом, {name}!** 🎅\n\n❄️ Добро пожаловать в **Пятёрочка Stars**! ⛄\nВыбери, что хочешь купить:",
    "btn_buy_stars": "⭐ Купить звезды",
    "btn_buy_prem": "💎 Купить Telegram Premium",
    "btn_custom": "🔢 Свое количество звезд",
    "btn_repeat": "🔁 Повторить заказ",
    "btn_profile": "👤 Мой профиль",
    "btn_my_orders": "🧾 Мои заказы",
    "btn_reviews": "⭐ Отзывы",
    "btn_rules": "📜 Правила",
    "btn_support": "🆘 Поддержка",
    "btn_back": "⬅️ Назад",
    "btn_back_menu": "⬅️ Назад в меню",
    "btn_prev": "⬅️ Назад",
    "btn_next": "Вперед ➡️",
    "btn_receipt": "📸 Я оплатил, отправить чек",
    "btn_subscribe": "📢 Подписаться на канал",
    "btn_check_sub": "✅ Я подписался",
    "btn_accept_rules": "✅ Я ознакомлен с правилами",
    "btn_pay_card": "💳 Оплатить по номеру карты",
    "btn_pay_link": "🔗 Оплатить по ссылке",
    
    "sub_required": "🔒 Для использования бота необходимо подписаться на наш канал!\n\n📢 @PIATEROCKASTARS\n\nНажми кнопку «Подписаться», а затем «Я подписался».",
    
    "stars_title": "🎄 **Пятёрочка Stars** 🎅\n\n🌟 Страница {page}/{total} каталога звезд:",
    "prem_title": "🎄 **Пятёрочка Stars** 🎅\n\n💎 Выбери подписку Premium:",
    
    "ask_custom_amount": "🔢 Напиши, сколько звезд ты хочешь купить?\n\n(Минимум 50 штук. Цена от 1.40₽ до 1.34₽ за штуку) ❄️",
    "invalid_amount": "⚠️ Введи число 50 или больше. Без букв и пробелов.",
    "choose_recipient": "🎅 Отлично! Кому отправим?\n\nВыбери вариант на кнопках ниже:",
    "btn_send_me": "👤 Отправить себе",
    "btn_send_friend": "👥 Отправить другу",
    "ask_friend_username": "👥 Введи юзернейм друга (например, @username) или его числовой ID:",
    "invalid_user": "⚠️ Неверный формат! Введи @username или числовой ID.",
    "pay_stars": "🎁 Получатель: {recipient}\n🌟 Товар: {amount} ⭐\n💰 Скидка: {discount}%\n💵 Итого: {final_price} ₽\n\nВыбери способ оплаты:",
    "pay_prem": "🎁 Получатель: {recipient}\n💎 Товар: Telegram Premium ({months} мес.)\n💰 Скидка: {discount}%\n💵 Итого: {final_price} ₽\n\nВыбери способ оплаты:",
    "pay_card_text": "💳 **Оплата по номеру карты**\n\nБанк: {bank}\nПолучатель: {name}\nКарта: `{card}`\n\n📌 *Нажми на карту, чтобы скопировать.*\n\nПосле перевода нажми кнопку «Я оплатил».",
    "pay_link_text": "🔗 **Оплата по ссылке**\n\nПерейди по ссылке и оплати:\n{link}\n\nПосле оплаты нажми кнопку «Я оплатил».",
    "send_receipt": "📸 Отправь сюда фото (скриншот) чека.",
    "receipt_ok": "✅ Чек отправлен на проверку!\n\n⏳ Заказ в обработке. Пожалуйста, ожидайте до 15 минут. 🎄",
    "receipt_rejected": "❌ Администратор не смог подтвердить оплату.\n\nПожалуйста, отправьте скриншот чека повторно или обратитесь в поддержку: " + SUPPORT_USERNAME,
    "only_photo": "⚠️ Пожалуйста, отправь именно фото (скриншот), а не видео или файл.",
    "already_sent": "⚠️ Ты уже отправил чек! Ожидай проверки.",
    "sub_granted": "🎉 Спасибо за подписку!",
    "discount_loyalty": "🎁 За каждую 3-ю покупку тебе начислено 5% скидки!",
    
    "profile_text": "👤 Твой профиль\n\n🌟 Куплено звезд: {stars}\n💵 Потрачено рублей: {rub}\n🛍 Всего покупок: {purchases}\n\n🎟 Статус промокода: {promo_status}\n\n🔗 **Реферальная система:**\n👥 Твои рефералы: {refs} чел.\n⭐ Баланс реф. звезд: {ref_stars} / 43\n\nТвоя ссылка:\n`https://t.me/{bot_name}?start=ref_{user_id}`",
    "promo_active": "✅ Активен (+3% на 1 покупку)",
    "promo_inactive": "❌ Не активирован",
    "ask_promo": "🎟 Напиши промокод в чат:",
    "promo_invalid": "❌ Такого промокода нет или он уже использован.",
    "promo_success": "✅ Промокод применен! Скидка 3% сгорит после следующей покупки.",
    "promo_limit": "⚠️ Слишком много попыток ввода промокода. Попробуй позже.",
    
    "orders_history": "🧾 Твои заказы:\n\n{orders_text}",
    "orders_empty": "У тебя пока нет заказов.",
    "order_item": "🎁 {item_name} на {recipient}\n💰 {price} ₽ | Статус: {status}\n\n",
    "status_waiting": "⏳ На проверке",
    "status_paid": "✅ Выполнен",
    "status_rejected": "❌ Отклонен",
    
    "ref_new_user": "🎉 Ты пришел по приглашению! Твой друг получит +0.5 ⭐!",
    "ref_reward": "🎁 Твой друг присоединился! Тебе начислено +0.5 ⭐ к реферальному балансу.",
    "ref_goal_reached": "🎉 Поздравляем! Ты накопил 43 реферальные звезды. Они зачислены в твой профиль!",
    
    "rules_text": "📜 **Правила магазина**\n\n1. **Честность:** Работаем честно, не берем деньги за то, что не выдадим.\n2. **Ночные задержки:** С 02:00 до 08:00 МСК возможны задержки (админ спит).\n3. **Бета-тест:** Бот в стадии бета-тестирования.\n4. **Возврат:** В крайних случаях (сбой) админ вернет деньги в полном объеме.\n5. **Ошибки в реквизитах:** Если вы перевели деньги на другой счет или указали неверный юзернейм — за это ответственности мы не несем. Если вы поняли, что ошиблись с юзернеймом, как можно скорее напишите в поддержку, пока заказ не выдан!\n\nСпасибо, что выбираете нас! 🎄🎅",
    "ask_review": "✍️ Напиши свой отзыв (максимум 100 символов).", 
    "review_thanks": "🙏 Спасибо за твой отзыв! Нам очень важно твое мнение. Будем ждать тебя снова! 🎄",
    "review_too_long": "⚠️ Отзыв слишком длинный! Пожалуйста, напиши не более 100 символов.",
    "review_only_after_purchase": "⚠️ Оставлять отзывы могут только те, кто уже совершил покупку. И только 1 раз!",
    "reviews_menu_title": "⭐ **Раздел отзывов**\n\nЗдесь ты можешь прочитать отзывы других покупателей или оставить свой.",
    "btn_read_reviews": "📖 Читать отзывы",
    "btn_write_review": "✍️ Написать отзыв",
    "no_reviews": "Пока нет отзывов. Стань первым! 😉",
    "btn_read_channel_reviews": "📢 Читать отзывы в канале",
    "reviews_list": "⭐ **Отзывы (Стр. {page}/{total}):**\n\n{reviews_text}",
    "order_completed_ask_review": "🎉 **Твой заказ выполнен!**\nСпасибо за покупку в Пятёрочка Stars!\n\nПожалуйста, оставь отзыв о нашем сервисе. Нам важно твое мнение! 👇",
    "btn_anon_review": "🕵️ Анонимный отзыв",
    "btn_public_review": "👤 Публичный отзыв",
    "choose_review_type": "Как ты хочешь оставить отзыв?",
    "error_restarted": "⚠️ Произошла небольшая ошибка. Я всё исправил и вернул тебя в меню!",
    "btn_faq": "❓ Частые вопросы (FAQ)",
    "btn_support_chat": "💬 Написать в поддержку",
    "support_title": "🆘 **Поддержка**\n\nПеред тем как писать нам, пожалуйста, ознакомься с частыми вопросами. Возможно, там уже есть ответ!",
    "faq_text": "❓ **Часто задаваемые вопросы**\n\n**1. Сколько ждать выдачи?**\nОбычно до 15 минут. Ночью (с 02:00 до 08:00 МСК) заказы могут выдаваться дольше, так как администратор спит.\n\n**2. Что делать, если я ошибся с юзернеймом?**\nСразу пиши в поддержку! Если заказ еще не выдан, мы сможем отменить его или изменить получателя.\n\n**3. Бот не принимает чек. Почему?**\nУбедись, что ты отправляешь именно фото (скриншот), а не текст или файл. Также проверь, что сумма перевода совпадает с той, что указана в заказе.\n\n**4. Как работают скидки?**\nУ нас есть скидка 5% на каждую 3-ю покупку и промокоды на 3% (действуют на 1 покупку).\n\n**5. Как получить звезды бесплатно?**\nПриглашай друзей по реферальной ссылке из профиля! За каждого друга ты получаешь 0.5 звезды. Когда накопится 43, они зачислятся на твой счет.\n\n**6. Я оплатил, но заказ отменили.**\nТакое бывает в крайних случаях (сбой системы). Напиши в поддержку, мы вернем деньги в полном объеме.\n\nЕсли ответа нет, жми кнопку ниже 👇",
    
    "owner_panel": "👑 **Панель Владельца**\n\nВыбери действие:",
    "owner_hello": "👑 **Привет, {name}!**\n\n👤 Юзернейм: @{username}\n🛡 Статус: Владелец\n\n☕️ Предлагаю выпить газявой и похрустеть кириками!",
    "owner_stats": "📊 Оборот за сегодня: **{turnover} ₽**\n🛍 Заказов сегодня: {orders_count}\n👥 Всего пользователей в боте: {users_count}",
    "owner_logs": "🧾 **Последние 10 покупок:**\n\n{logs}",
    "owner_broadcast": "📢 Напиши текст для рассылки:",
    "owner_broadcast_ok": "✅ Рассылка запущена! Сообщение получат {count} чел.",
    "owner_reset_user": "🔄 Сбросить статистику пользователя",
    "owner_reset_prompt": "Введи @username или ID пользователя, чью статистику нужно обнулить:",
    "owner_reset_done": "✅ Статистика пользователя {user} успешно обнулена.",
    "owner_reset_fail": "❌ Пользователь не найден в базе.",
    "owner_reviews_title": "⭐ **Управление отзывами (Стр. {page}/{total}):**\n\n{reviews_text}",
    "btn_clear_reviews": "🗑 Удалить ВСЕ отзывы",
    "confirm_clear_reviews": "⚠️ **Вы уверены, что хотите удалить ВСЕ отзывы?** Это действие необратимо.",
    "btn_yes_clear": "✅ Да, удалить все",
    "btn_no_clear": "❌ Отмена",
    "reviews_cleared": "✅ Все отзывы успешно удалены!",
    "review_deleted": "✅ Отзыв успешно удален!",
    "owner_users_title": "👥 **Пользователи (Стр. {page}/{total}):**\n\n{users_text}",
    "btn_users_list": "👥 Список пользователей",
    "btn_reviews_admin": "⭐ Управление отзывами",
    
    "btn_admins_list": "🛡 Управление админами",
    "owner_admins_title": "🛡 **Список админов:**\n\n{admins_text}",
    "btn_add_admin": "➕ Добавить админа (по ID)",
    "ask_admin_id": "Введи ID пользователя, которого хочешь назначить админом:",
    "admin_added": "✅ Пользователь {user} теперь админ!",
    "admin_not_found": "❌ Пользователь не найден в базе (он должен сначала зайти в бота).",
    
    "btn_give_discount": "🎁 Выдать скидку 2%",
    "ask_discount_user": "Введи @username или ID пользователя, которому нужно выдать скидку 2%:",
    "discount_added": "✅ Пользователю {user} успешно выдана скидка 2%!",
    "discount_already": "⚠️ У пользователя уже есть активная скидка (промокод или выданная).",
    
    "btn_errors_info": "🚨 Группа для ошибок",
    "errors_info_text": "🚨 Ошибки бота отправляются сюда:\n{group_link}\n\nЕсли тут указан неверный ID, ошибки будут приходить вам в личку.",
    
    "admin_panel": "⚙️ **Панель Админа**\n\nВыбери действие:",
    "admin_hello": "⚙️ **Привет, админ {name}!**\n\n👤 Юзернейм: @{username}\n🛡 Статус: Админ\n\n☕️ Предлагаю выпить газявой и похрустеть кириками!",
    "admin_stats": "📊 Оборот за сегодня: **{turnover} ₽**\n🛍 Заказов сегодня: {orders_count}",
    "admin_new_orders": "🆕 **Одобренные заказы (для выдачи):**\n\n{orders_text}",
}

# =========================
# БАЗА ДАННЫХ
# =========================
def init_db():
    try:
        global db
        db = sqlite3.connect(DB_PATH, check_same_thread=False)
        
        db.execute("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, buyer INTEGER, buyer_username TEXT, recipient TEXT, item_type TEXT, amount INTEGER, price INTEGER, status TEXT, receipt_photo TEXT, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        db.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, lang TEXT, username TEXT, first_name TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS promo_codes (code TEXT PRIMARY KEY, is_used INTEGER DEFAULT 0)")
        db.execute("CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT, text TEXT, is_anon INTEGER DEFAULT 0, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        db.execute("CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY)")
        
        cols = [
            ("users", "purchases", "INTEGER DEFAULT 0"),
            ("users", "total_stars", "INTEGER DEFAULT 0"),
            ("users", "total_spent", "INTEGER DEFAULT 0"),
            ("users", "promo_discount", "INTEGER DEFAULT 0"),
            ("users", "referrer_id", "INTEGER DEFAULT NULL"),
            ("users", "ref_count", "INTEGER DEFAULT 0"),
            ("users", "ref_stars", "REAL DEFAULT 0"),
            ("users", "ref_bonus_paid", "INTEGER DEFAULT 0"),
            ("users", "accepted_rules", "INTEGER DEFAULT 0"),
            ("users", "username", "TEXT"),
            ("users", "first_name", "TEXT"),
            ("reviews", "is_anon", "INTEGER DEFAULT 0"),
            ("orders", "date", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        ]
        for table, col, col_type in cols:
            try: db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}")
            except: pass
        db.commit()
    except Exception as e:
        print(f"Ошибка БД: {e}")

init_db()

def get_user_info(user_id):
    try:
        db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        db.commit()
        row = db.execute("SELECT purchases, total_stars, total_spent, promo_discount, ref_count, ref_stars, accepted_rules FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if row:
            return row
        return (0, 0, 0, 0, 0, 0.0, 0)
    except Exception as e:
        print(f"Ошибка get_user_info: {e}")
        return (0, 0, 0, 0, 0, 0.0, 0)

def pay_referral_bonus(user_id):
    try:
        row = db.execute("SELECT referrer_id, ref_bonus_paid FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if not row or row[0] is None or row[1] == 1: return
        referrer_id = row[0]
        db.execute("UPDATE users SET ref_bonus_paid = 1 WHERE user_id = ?", (user_id,))
        db.execute("UPDATE users SET ref_stars = ref_stars + 0.5, ref_count = ref_count + 1 WHERE user_id = ?", (referrer_id,))
        db.commit()
        
        ref_stars = db.execute("SELECT ref_stars FROM users WHERE user_id = ?", (referrer_id,)).fetchone()[0]
        if ref_stars >= 43:
            db.execute("UPDATE users SET total_stars = total_stars + 43, ref_stars = ref_stars - 43 WHERE user_id = ?", (referrer_id,))
            db.commit()
            send(referrer_id, TEXTS["ref_goal_reached"])
        else:
            send(referrer_id, TEXTS["ref_reward"])
    except: pass

def add_purchase(user_id, stars, rub):
    try:
        db.execute("UPDATE users SET purchases = purchases + 1, total_stars = total_stars + ?, total_spent = total_spent + ? WHERE user_id = ?", (stars, rub, user_id))
        db.execute("UPDATE users SET promo_discount = 0 WHERE user_id = ?", (user_id,))
        db.commit()
        
        row = db.execute("SELECT purchases FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return row[0] % 3 == 0
    except: return False

def get_discount(user_id):
    row = get_user_info(user_id)
    purchases = row[0]
    promo_disc = row[3]
    loyalty_active = 5 if (purchases + 1) % 3 == 0 else 0
    return {"loyalty": loyalty_active, "promo": promo_disc, "total": loyalty_active + promo_disc}

def is_valid_target(target):
    if target.isdigit(): return True
    if re.match(r"^@[a-zA-Z0-9_]{5,32}$", target): return True
    return False

def has_purchases(user_id):
    try:
        row = db.execute("SELECT COUNT(*) FROM orders WHERE buyer = ? AND status = 'paid'", (user_id,)).fetchone()
        return row[0] > 0
    except: return False

def has_left_review(user_id):
    try:
        row = db.execute("SELECT COUNT(*) FROM reviews WHERE user_id = ?", (user_id,)).fetchone()
        return row[0] > 0
    except: return False

def is_admin(user_id):
    if user_id == OWNER_ID: return True
    try:
        row = db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,)).fetchone()
        return row is not None
    except: return False

def get_admins_list():
    try:
        rows = db.execute("SELECT user_id FROM admins").fetchall()
        return [r[0] for r in rows]
    except: return []

def check_subscription(user_id):
    try:
        res = tg("getChatMember", {"chat_id": CHANNEL_ID, "user_id": user_id})
        return res.get("status") in ["member", "administrator", "creator"]
    except:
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
        if not res.get("ok"): raise Exception(res.get("description", "Error"))
        return res["result"]
    except urllib.error.HTTPError as e: raise Exception(e.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as e: raise Exception(f"Network error: {e.reason}")

def send(chat_id, text, keyboard=None):
    params = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    if keyboard: params["reply_markup"] = keyboard
    try: return tg("sendMessage", params)
    except Exception:
        params.pop("parse_mode", None)
        try: return tg("sendMessage", params)
        except: pass

def edit(chat_id, message_id, text, keyboard=None):
    params = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "Markdown"}
    if keyboard: params["reply_markup"] = keyboard
    try: return tg("editMessageText", params)
    except Exception as e:
        if "message is not modified" in str(e): return
        params.pop("parse_mode", None)
        try: tg("editMessageText", params)
        except: pass

def answer_callback(callback_id, text=""):
    try: tg("answerCallbackQuery", {"callback_query_id": callback_id, "text": text})
    except: pass

def send_receipt_to_admin(photo_id, caption, keyboard=None):
    targets = [OWNER_ID] + get_admins_list()
    for target in targets:
        params = {"chat_id": target, "photo": photo_id, "caption": caption}
        if keyboard: params["reply_markup"] = keyboard
        try: tg("sendPhoto", params)
        except: pass

# =========================
# МЕНЮ
# =========================
def main_menu_kb(user_id):
    last_order = db.execute("SELECT item_type, amount, recipient FROM orders WHERE buyer = ? AND status = 'paid' ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    
    buttons = [
        [{"text": TEXTS["btn_buy_stars"], "callback_data": "catalog_stars:1"}],
        [{"text": TEXTS["btn_buy_prem"], "callback_data": "catalog_prem"}],
    ]
    if last_order: buttons.append([{"text": TEXTS["btn_repeat"], "callback_data": "repeat_last"}])

    buttons.extend([
        [{"text": TEXTS["btn_profile"], "callback_data": "profile"}],
        [{"text": TEXTS["btn_reviews"], "callback_data": "reviews_menu"}],
        [{"text": TEXTS["btn_rules"], "callback_data": "rules"}],
        [{"text": TEXTS["btn_support"], "callback_data": "support_menu"}]
    ])
    return {"inline_keyboard": buttons}

def show_main_menu(chat_id, message_id, user_id, notify_loyalty=False, name=""):
    text = TEXTS["welcome"].format(name=name)
    if notify_loyalty: text = f"{TEXTS['discount_loyalty']}\n\n" + text
    edit(chat_id, message_id, text, main_menu_kb(user_id))

def show_catalog_stars(chat_id, message_id, user_id, page=1):
    discount = get_discount(user_id)
    page_idx = page - 1
    
    if page_idx < 0 or page_idx >= len(STARS_PAGES):
        page_idx = 0
        
    items_on_page = STARS_PAGES[page_idx]
    total_pages = len(STARS_PAGES)
    
    buttons = []
    for item_id in items_on_page:
        item = CATALOG_STARS.get(item_id)
        if not item: continue
        final_price = round(item["price"] * (1 - discount["total"] / 100))
        price_text = f"~{item['price']}~ {final_price} ₽" if discount["total"] > 0 else f"{item['price']} ₽"
        name = f"❄️ {item['amount']} ⭐ — {price_text}"
        buttons.append([{"text": name, "callback_data": "buy:" + item["id"]}])
    
    nav_buttons = []
    if page_idx > 0: nav_buttons.append({"text": TEXTS["btn_prev"], "callback_data": f"catalog_stars:{page_idx}"})
    if page_idx < total_pages - 1: nav_buttons.append({"text": TEXTS["btn_next"], "callback_data": f"catalog_stars:{page_idx + 2}"})
    if nav_buttons: buttons.append(nav_buttons)
    
    buttons.append([{"text": TEXTS["btn_custom"], "callback_data": "custom_stars"}])
    buttons.append([{"text": TEXTS["btn_back_menu"], "callback_data": "main_menu"}])
    
    cat_text = TEXTS["stars_title"].format(page=page_idx + 1, total=total_pages)
    if discount["total"] > 0: cat_text += f"\n\nТвоя скидка: {discount['total']}%"
    edit(chat_id, message_id, cat_text, {"inline_keyboard": buttons})

def show_catalog_premium(chat_id, message_id, user_id):
    discount = get_discount(user_id)
    
    buttons = []
    for item in CATALOG_PREMIUM.values():
        final_price = round(item["price"] * (1 - discount["total"] / 100))
        price_text = f"~{item['price']}~ {final_price} ₽" if discount["total"] > 0 else f"{item['price']} ₽"
        label = "3 мес." if item['amount'] == 3 else "1 год"
        name = f"💎 Premium {label} — {price_text}"
        buttons.append([{"text": name, "callback_data": "buy:" + item["id"]}])
    
    buttons.append([{"text": TEXTS["btn_back_menu"], "callback_data": "main_menu"}])
    cat_text = TEXTS["prem_title"]
    if discount["total"] > 0: cat_text += f"\n\nТвоя скидка: {discount['total']}%"
    edit(chat_id, message_id, cat_text, {"inline_keyboard": buttons})

def show_profile(chat_id, message_id, user_id):
    row = get_user_info(user_id)
    purchases, _, stars, rub, promo, refs, ref_stars = row 
    promo_status = TEXTS["promo_active"] if promo > 0 else TEXTS["promo_inactive"]
    text = TEXTS["profile_text"].format(stars=stars, rub=rub, purchases=purchases, promo_status=promo_status, refs=refs, ref_stars=ref_stars, bot_name=BOT_USERNAME, user_id=user_id)
    keyboard = {"inline_keyboard": [[{"text": TEXTS["btn_my_orders"], "callback_data": "my_orders"}], [{"text": "🎟 Ввести промокод", "callback_data": "enter_promo"}], [{"text": TEXTS["btn_back_menu"], "callback_data": "main_menu"}]]}
    edit(chat_id, message_id, text, keyboard)

def show_orders(chat_id, message_id, user_id):
    rows = db.execute("SELECT item_type, amount, price, recipient, status FROM orders WHERE buyer = ? ORDER BY id DESC LIMIT 10", (user_id,)).fetchall()
    
    if not rows:
        edit(chat_id, message_id, TEXTS["orders_empty"], {"inline_keyboard": [[{"text": TEXTS["btn_back"], "callback_data": "profile"}]]})
        return
        
    orders_text = ""
    for r in rows:
        item_type, amount, price, recipient, status = r
        item_name = f"{amount} ⭐" if item_type == "stars" else f"Premium {amount} мес."
        status_text = TEXTS["status_paid"] if status == "paid" else (TEXTS["status_rejected"] if status == "rejected" else TEXTS["status_waiting"])
        orders_text += TEXTS["order_item"].format(item_name=item_name, recipient=recipient, price=price, status=status_text)
    
    keyboard = {"inline_keyboard": [[{"text": TEXTS["btn_back"], "callback_data": "profile"}]]}
    edit(chat_id, message_id, TEXTS["orders_history"].format(orders_text=orders_text), keyboard)

# =========================
# ОБРАБОТКА СООБЩЕНИЙ
# =========================
def handle_message(message):
    chat_id = message["chat"]["id"]
    user_id = message["from"]["id"]
    text = message.get("text", "")
    username = message["from"].get("username", "нет_юзернейма")
    first_name = message["from"].get("first_name", "друг")
    state = user_states.get(user_id, {})
    
    safe_text = html.escape(text)
    safe_username = html.escape(username)
    safe_first_name = html.escape(first_name)

    if message.get("video") or message.get("animation") or message.get("document") or message.get("sticker"):
        send(chat_id, TEXTS["only_photo"])
        return

    # --- ВЛАДЕЛЕЦ: ВЫДАЧА СКИДКИ ---
    if state.get("status") == "owner_give_discount" and user_id == OWNER_ID:
        target = text.strip()
        row = db.execute("SELECT user_id, promo_discount FROM users WHERE username = ? OR user_id = ?", (target.replace("@", ""), target)).fetchone()
        
        if row:
            target_id, current_disc = row
            if current_disc >= 2:
                send(chat_id, TEXTS["discount_already"])
            else:
                db.execute("UPDATE users SET promo_discount = 2 WHERE user_id = ?", (target_id,))
                db.commit()
                send(chat_id, TEXTS["discount_added"].format(user=target))
        else:
            send(chat_id, TEXTS["owner_reset_fail"])
            
        user_states.pop(user_id, None)
        send(chat_id, "Готово.", {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_menu"}]]})
        return

    # --- ВЛАДЕЛЕЦ: СБРОС СТАТИСТИКИ ---
    if state.get("status") == "owner_reset_user" and user_id == OWNER_ID:
        target = text.strip()
        row = db.execute("SELECT user_id FROM users WHERE username = ? OR user_id = ?", (target.replace("@", ""), target)).fetchone()
        
        if row:
            target_id = row[0]
            db.execute("UPDATE users SET purchases=0, total_stars=0, total_spent=0, promo_discount=0 WHERE user_id=?", (target_id,))
            db.commit()
            send(chat_id, TEXTS["owner_reset_done"].format(user=target))
        else:
            send(chat_id, TEXTS["owner_reset_fail"])
            
        user_states.pop(user_id, None)
        send(chat_id, "Готово.", {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_menu"}]]})
        return

    # --- ВЛАДЕЛЕЦ: ДОБАВЛЕНИЕ АДМИНА ---
    if state.get("status") == "owner_add_admin" and user_id == OWNER_ID:
        target = text.strip()
        if not target.isdigit():
            send(chat_id, "⚠️ Введи числовой ID пользователя.")
            return
        
        target_id = int(target)
        row = db.execute("SELECT user_id FROM users WHERE user_id = ?", (target_id,)).fetchone()
        if row:
            try:
                db.execute("INSERT INTO admins (user_id) VALUES (?)", (target_id,))
                db.commit()
                send(chat_id, TEXTS["admin_added"].format(user=target_id))
            except:
                send(chat_id, "⚠️ Этот пользователь уже админ.")
        else:
            send(chat_id, TEXTS["admin_not_found"])
            
        user_states.pop(user_id, None)
        send(chat_id, "Готово.", {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_admins"}]]})
        return

    # --- ВЛАДЕЛЕЦ: РАССЫЛКА ---
    if state.get("status") == "owner_broadcast" and user_id == OWNER_ID:
        users = db.execute("SELECT user_id FROM users").fetchall()
        count = 0
        send(chat_id, f"⏳ Начинаю рассылку для {len(users)} пользователей...")
        for u in users:
            try:
                send(u[0], safe_text)
                count += 1
                time.sleep(0.05)
            except: pass
        send(chat_id, TEXTS["owner_broadcast_ok"].format(count=count))
        user_states.pop(user_id, None)
        return

    # --- ВЛАДЕЛЕЦ: СОЗДАНИЕ ПРОМО ---
    if state.get("status") == "owner_create_promo" and user_id == OWNER_ID:
        code = text.strip().upper()
        if len(code) < 3:
            send(chat_id, "Слишком короткий промокод.")
            return
        try:
            db.execute("INSERT INTO promo_codes (code) VALUES (?)", (code,))
            db.commit()
            send(chat_id, f"✅ Промокод {code} создан!")
        except: send(chat_id, "Такой промокод уже существует.")
        user_states.pop(user_id, None)
        return

    # --- ПОЛЬЗОВАТЕЛЬ: ПРОМОКОД ---
    if state.get("status") == "user_enter_promo":
        attempts = promo_attempts.get(user_id, 0)
        if attempts >= 5:
            send(chat_id, TEXTS["promo_limit"])
            user_states.pop(user_id, None)
            return
        promo_attempts[user_id] = attempts + 1

        code = text.strip().upper()
        row = db.execute("SELECT is_used FROM promo_codes WHERE code = ?", (code,)).fetchone()
        
        if not row or row[0] == 1:
            send(chat_id, TEXTS["promo_invalid"])
            user_states.pop(user_id, None)
            return
            
        db.execute("UPDATE promo_codes SET is_used = 1 WHERE code = ?", (code,))
        db.execute("UPDATE users SET promo_discount = promo_discount + 3 WHERE user_id = ?", (user_id,))
        db.commit()
        send(chat_id, TEXTS["promo_success"])
        user_states.pop(user_id, None)
        return

    # --- ОТЗЫВ И ПУБЛИКАЦИЯ В КАНАЛ ---
    if state.get("status") == "waiting_review":
        if len(text) > 100:
            send(chat_id, TEXTS["review_too_long"])
            return

        is_anon = state.get("is_anon", 0)
        display_name = "Аноним" if is_anon else f"@{safe_username}"
        
        db.execute("INSERT INTO reviews (user_id, username, text, is_anon) VALUES (?, ?, ?, ?)", (user_id, display_name, safe_text, is_anon))
        db.commit()
        
        review_text = f"⭐ НОВЫЙ ОТЗЫВ ⭐\n\nОт: {display_name} (ID: {user_id})\n\nТекст: {safe_text}"
        send(OWNER_ID, review_text)
        
        try:
            send(REVIEWS_CHANNEL_ID, f"⭐ **Новый отзыв!**\n\n👤 **Автор:** {display_name}\n💬 **Текст:** {safe_text}")
        except: pass
        
        send(chat_id, TEXTS["review_thanks"])
        user_states.pop(user_id, None)
        res = send(chat_id, TEXTS["welcome"].format(name=safe_first_name), main_menu_kb(user_id))
        if res: msg_ids[user_id] = res["message_id"]
        return

    if text == "/start":
        user_states.pop(user_id, None)
        db.execute("INSERT OR IGNORE INTO users (user_id, lang, username, first_name) VALUES (?, 'ru', ?, ?)", (user_id, safe_username, safe_first_name))
        db.execute("UPDATE users SET username = ?, first_name = ? WHERE user_id = ?", (safe_username, safe_first_name, user_id))
        db.commit()
        
        # ПРОВЕРКА ПОДПИСКИ
        if not check_subscription(user_id):
            kb = {"inline_keyboard": [[{"text": TEXTS["btn_subscribe"], "url": CHANNEL_LINK}], [{"text": TEXTS["btn_check_sub"], "callback_data": "check_sub"}]]}
            send(chat_id, TEXTS["sub_required"], kb)
            return
        
        row = get_user_info(user_id)
        accepted = row[6] if len(row) > 6 else 0
        
        if accepted == 0:
            kb = {"inline_keyboard": [[{"text": TEXTS["btn_accept_rules"], "callback_data": "accept_rules"}]]}
            rules_formatted = TEXTS["rules_text"].replace("📜 **Правила магазина**", "").strip()
            send(chat_id, f"👋 **Добро пожаловать в Пятёрочка Stars!**\n\nПеред началом работы, пожалуйста, ознакомься с нашими правилами:\n\n{rules_formatted}\n\nНажимая кнопку ниже, ты подтверждаешь, что согласен с правилами.", kb)
        else:
            res = send(chat_id, TEXTS["welcome"].format(name=safe_first_name), main_menu_kb(user_id))
            if res: msg_ids[user_id] = res["message_id"]
        return

    if text.startswith("/start ref_"):
        try:
            ref_id = int(text.split("_")[1])
            db.execute("INSERT OR IGNORE INTO users (user_id, lang, username, first_name) VALUES (?, 'ru', ?, ?)", (user_id, safe_username, safe_first_name))
            db.execute("UPDATE users SET username = ?, first_name = ? WHERE user_id = ?", (safe_username, safe_first_name, user_id))
            
            row = db.execute("SELECT referrer_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
            if row and row[0] is None and ref_id != user_id:
                db.execute("UPDATE users SET referrer_id = ? WHERE user_id = ?", (ref_id, user_id))
                db.commit()
                pay_referral_bonus(user_id)
                
            send(chat_id, TEXTS["ref_new_user"])
        except: pass
        
        # Проверка подписки
        if not check_subscription(user_id):
            kb = {"inline_keyboard": [[{"text": TEXTS["btn_subscribe"], "url": CHANNEL_LINK}], [{"text": TEXTS["btn_check_sub"], "callback_data": "check_sub"}]]}
            send(chat_id, TEXTS["sub_required"], kb)
            return
        
        row = get_user_info(user_id)
        accepted = row[6] if len(row) > 6 else 0
        if accepted == 0:
            kb = {"inline_keyboard": [[{"text": TEXTS["btn_accept_rules"], "callback_data": "accept_rules"}]]}
            send(chat_id, "Нажми кнопку ниже, чтобы продолжить.", kb)
        else:
            res = send(chat_id, TEXTS["welcome"].format(name=safe_first_name), main_menu_kb(user_id))
            if res: msg_ids[user_id] = res["message_id"]
        return

    if text == "/admin" and user_id == OWNER_ID:
        user_states.pop(user_id, None)
        text_hello = TEXTS["owner_hello"].format(name=safe_first_name, username=safe_username)
        keyboard = {"inline_keyboard": [
            [{"text": "📊 Статистика", "callback_data": "owner_stats"}],
            [{"text": "🧾 Последние покупки", "callback_data": "owner_logs"}],
            [{"text": "➕ Создать промокод", "callback_data": "owner_new_promo"}],
            [{"text": "📢 Сделать рассылку", "callback_data": "owner_broadcast"}],
            [{"text": "🎁 Выдать скидку 2%", "callback_data": "owner_give_discount"}],
            [{"text": "🚨 Ошибки", "callback_data": "owner_errors"}],
            [{"text": TEXTS["owner_reset_user"], "callback_data": "owner_reset"}],
            [{"text": TEXTS["btn_users_list"], "callback_data": "owner_users:1"}],
            [{"text": TEXTS["btn_reviews_admin"], "callback_data": "owner_reviews:1"}],
            [{"text": TEXTS["btn_admins_list"], "callback_data": "owner_admins"}],
            [{"text": "⬅️ В меню", "callback_data": "main_menu"}]
        ]}
        send(chat_id, text_hello, keyboard)
        return

    if text == "/admin" and is_admin(user_id):
        user_states.pop(user_id, None)
        text_hello = TEXTS["admin_hello"].format(name=safe_first_name, username=safe_username)
        keyboard = {"inline_keyboard": [
            [{"text": "📊 Статистика", "callback_data": "admin_stats"}],
            [{"text": "🆕 Новые заказы", "callback_data": "admin_new_orders"}],
            [{"text": "🚨 Ошибки", "callback_data": "admin_errors"}],
            [{"text": "⬅️ В меню", "callback_data": "main_menu"}]
        ]}
        send(chat_id, text_hello, keyboard)
        return

    if text == "/cancel":
        user_states.pop(user_id, None)
        send(chat_id, "❌ Отменено. Возврат в меню.")
        res = send(chat_id, TEXTS["welcome"].format(name=safe_first_name), main_menu_kb(user_id))
        if res: msg_ids[user_id] = res["message_id"]
        return

    if state.get("status") == "waiting_custom_amount":
        if not text.isdigit() or int(text) < 50:
            send(chat_id, TEXTS["invalid_amount"])
            return
        
        amount = int(text)
        state["amount"] = amount
        state["price"] = calc_price(amount)
        state["type"] = "stars"
        state["status"] = "waiting_username"
        user_states[user_id] = state
        
        my_username = f"@{username}" if username != "нет_юзернейма" else None
        kb_buttons = []
        if my_username: kb_buttons.append([{"text": TEXTS["btn_send_me"], "callback_data": f"self_user:{my_username}"}])
        kb_buttons.append([{"text": TEXTS["btn_send_friend"], "callback_data": "enter_friend"}])
        kb_buttons.append([{"text": TEXTS["btn_back"], "callback_data": "catalog_stars:1"}])
        
        edit(chat_id, msg_ids.get(user_id), TEXTS["choose_recipient"], {"inline_keyboard": kb_buttons})
        return

    if state.get("status") == "waiting_username":
        if not is_valid_target(text):
            send(chat_id, TEXTS["invalid_user"])
            return
        
        state["recipient"] = text
        state["status"] = "awaiting_payment"
        user_states[user_id] = state
        
        discount = get_discount(user_id)
        base_price = state.get("price") or CATALOG_STARS.get(state["item_id"], CATALOG_PREMIUM.get(state["item_id"]))["price"]
        final_price = round(base_price * (1 - discount["total"] / 100))
        
        if state["type"] == "stars": pay_text = TEXTS["pay_stars"].format(recipient=text, amount=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
        else: pay_text = TEXTS["pay_prem"].format(recipient=text, months=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
            
        keyboard = {"inline_keyboard": [
            [{"text": TEXTS["btn_pay_card"], "callback_data": "pay_card"}],
            [{"text": TEXTS["btn_pay_link"], "callback_data": "pay_link"}],
            [{"text": TEXTS["btn_back"], "callback_data": "main_menu"}]
        ]}
        
        if user_id in msg_ids: edit(chat_id, msg_ids[user_id], pay_text, keyboard)
        else:
            res = send(chat_id, pay_text, keyboard)
            if res: msg_ids[user_id] = res["message_id"]
        return

    if state.get("status") == "waiting_receipt":
        if not message.get("photo"):
            send(chat_id, TEXTS["only_photo"])
            return
        if state.get("receipt_sent"):
            send(chat_id, TEXTS["already_sent"])
            return
        
        state["receipt_sent"] = True
        discount = get_discount(user_id)
        base_price = state.get("price") or CATALOG_STARS.get(state["item_id"], CATALOG_PREMIUM.get(state["item_id"]))["price"]
        final_price = round(base_price * (1 - discount["total"] / 100))
        
        order_id = uuid.uuid4().hex[:8]
        photo_id = message["photo"][-1]["file_id"]
        
        db.execute("INSERT INTO orders (id, buyer, buyer_username, recipient, item_type, amount, price, status, receipt_photo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (order_id, user_id, username, state["recipient"], state["type"], state["amount"], final_price, "waiting_check", photo_id))
        db.commit()
        
        keyboard = {"inline_keyboard": [[{"text": "✅ Проверено (Владельцу)", "callback_data": "admin_approve:" + order_id}], [{"text": "❌ Отклонить", "callback_data": "admin_reject:" + order_id}]]}
        item_name = f"{state['amount']} ⭐" if state["type"] == "stars" else f"Premium ({state['amount']} мес.)"
        
        order_text = f"🎄 ЧЕК НА ПРОВЕРКУ 🎄\n\n🆔 ID: {order_id}\n👤 Покупатель: @{username} (ID: {user_id})\n🎯 Получатель: {state['recipient']}\n🎁 Товар: {item_name}\n💰 Скидка: {discount['total']}%\n💵 К оплате: {final_price} ₽"
        
        for adm in get_admins_list():
            try:
                send(adm, order_text)
                tg("sendPhoto", {"chat_id": adm, "photo": photo_id, "caption": "🧾 Чек на проверку", "reply_markup": keyboard})
            except: pass
            
        try:
            send(OWNER_ID, order_text)
            tg("sendPhoto", {"chat_id": OWNER_ID, "photo": photo_id, "caption": "🧾 Чек на проверку", "reply_markup": keyboard})
        except: pass
        
        user_states.pop(user_id, None)
        send(chat_id, TEXTS["receipt_ok"])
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
    first_name = query["from"].get("first_name", "друг")

    answer_callback(query["id"])

    # --- ПРОВЕРКА ПОДПИСКИ ---
    if data == "check_sub":
        if check_subscription(user_id):
            send(chat_id, TEXTS["sub_granted"])
            res = send(chat_id, TEXTS["welcome"].format(name=first_name), main_menu_kb(user_id))
            if res: msg_ids[user_id] = res["message_id"]
        else:
            kb = {"inline_keyboard": [[{"text": TEXTS["btn_subscribe"], "url": CHANNEL_LINK}], [{"text": TEXTS["btn_check_sub"], "callback_data": "check_sub"}]]}
            edit(chat_id, message_id, TEXTS["sub_required"], kb)
        return

    # --- АДМИНЫ ПРОВЕРЯЮТ ЧЕК ---
    if data.startswith("admin_approve:") and is_admin(user_id):
        order_id = data.split(":", 1)[1]
        db.execute("UPDATE orders SET status='admin_checked' WHERE id=?", (order_id,))
        db.commit()
        
        try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": f"✅ Вы подтвердили чек {order_id}. Отправлен Владельцу."})
        except: pass
        
        order = db.execute("SELECT buyer, amount, recipient, item_type, price, receipt_photo FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order:
            buyer_id, amount, recipient, item_type, price, photo_id = order
            kb = {"inline_keyboard": [[{"text": "✅ Выдать (Купить на Fragment)", "callback_data": f"confirm:{order_id}"}], [{"text": "❌ Отклонить", "callback_data": f"reject:{order_id}"}]]}
            try: 
                send(OWNER_ID, f"👑 **ЧЕК ОДОБРЕН АДМИНОМ**\n\nЗаказ: {order_id}\nПокупатель: @{buyer_id}\nПолучатель: {recipient}")
                tg("sendPhoto", {"chat_id": OWNER_ID, "photo": photo_id, "caption": "Нажми для финальной выдачи", "reply_markup": kb})
            except: pass
        return

    if data.startswith("admin_reject:") and is_admin(user_id):
        order_id = data.split(":", 1)[1]
        order = db.execute("SELECT buyer, status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not order: return
        buyer_id = order[0]
        
        db.execute("UPDATE orders SET status='rejected' WHERE id=?", (order_id,))
        db.commit()
        
        try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": f"❌ Чек {order_id} отклонен."})
        except: pass
        
        try: send(buyer_id, TEXTS["receipt_rejected"])
        except: pass
        return

    # --- ВЫБОР СПОСОБА ОПЛАТЫ ---
    if data == "pay_card" and state.get("status") == "awaiting_payment":
        discount = get_discount(user_id)
        base_price = state.get("price") or CATALOG_STARS.get(state["item_id"], CATALOG_PREMIUM.get(state["item_id"]))["price"]
        final_price = round(base_price * (1 - discount["total"] / 100))
        
        pay_text = TEXTS["pay_card_text"].format(bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
        keyboard = {"inline_keyboard": [[{"text": TEXTS["btn_receipt"], "callback_data": "send_receipt"}], [{"text": TEXTS["btn_back"], "callback_data": "main_menu"}]]}
        edit(chat_id, message_id, pay_text, keyboard)
        state["status"] = "waiting_receipt"
        user_states[user_id] = state
        return

    if data == "pay_link" and state.get("status") == "awaiting_payment":
        pay_text = TEXTS["pay_link_text"].format(link=PAYMENT_LINK)
        keyboard = {"inline_keyboard": [[{"text": TEXTS["btn_receipt"], "callback_data": "send_receipt"}], [{"text": TEXTS["btn_back"], "callback_data": "main_menu"}]]}
        edit(chat_id, message_id, pay_text, keyboard)
        state["status"] = "waiting_receipt"
        user_states[user_id] = state
        return

    # --- ВЛАДЕЛЕЦ ---
    if user_id == OWNER_ID:
        if data == "owner_errors":
            edit(chat_id, message_id, TEXTS["errors_info_text"].format(group_link=ERROR_GROUP_LINK), {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_menu"}]]})
            return

        if data == "owner_give_discount":
            user_states[user_id] = {"status": "owner_give_discount"}
            edit(chat_id, message_id, TEXTS["ask_discount_user"], {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_menu"}]]})
            return
            
        if data == "owner_admins":
            admins = get_admins_list()
            admins_text = ""
            for a in admins:
                u_row = db.execute("SELECT username, first_name FROM users WHERE user_id = ?", (a,)).fetchone()
                if u_row:
                    admins_text += f"ID: `{a}` | @{u_row[0] or 'нет'} | {u_row[1] or 'Без имени'}\n"
                else:
                    admins_text += f"ID: `{a}`\n"
            if not admins_text: admins_text = "Список пуст."
            
            kb = {"inline_keyboard": [[{"text": TEXTS["btn_add_admin"], "callback_data": "owner_add_admin"}], [{"text": "⬅️ В панель", "callback_data": "owner_menu"}]]}
            edit(chat_id, message_id, TEXTS["owner_admins_title"].format(admins_text=admins_text), kb)
            return

        if data == "owner_add_admin":
            user_states[user_id] = {"status": "owner_add_admin"}
            edit(chat_id, message_id, TEXTS["ask_admin_id"], {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_admins"}]]})
            return

        if data.startswith("owner_users"):
            page = int(data.split(":")[1]) if ":" in data else 1
            limit = 10
            offset = (page - 1) * limit
            
            total_users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            total_pages = (total_users + limit - 1) // limit if total_users > 0 else 1
            
            users = db.execute("SELECT user_id, username, first_name, purchases, total_spent FROM users LIMIT ? OFFSET ?", (limit, offset)).fetchall()
            
            users_text = ""
            for u in users:
                users_text += f"ID: `{u[0]}` | @{u[1] or 'нет'}\n👤 {u[2] or 'Без имени'} | Покупок: {u[3]} | Потрачено: {u[4]} ₽\n\n"
                
            nav_buttons = []
            if page > 1: nav_buttons.append({"text": TEXTS["btn_prev"], "callback_data": f"owner_users:{page-1}"})
            if page < total_pages: nav_buttons.append({"text": TEXTS["btn_next"], "callback_data": f"owner_users:{page+1}"})
                
            kb = {"inline_keyboard": [nav_buttons] if nav_buttons else []}
            kb["inline_keyboard"].append([{"text": "⬅️ В панель", "callback_data": "owner_menu"}])
            
            edit(chat_id, message_id, TEXTS["owner_users_title"].format(page=page, total=total_pages, users_text=users_text), kb)
            return

        if data.startswith("owner_reviews"):
            page = int(data.split(":")[1]) if ":" in data else 1
            limit = 5
            offset = (page - 1) * limit
            
            total_reviews = db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
            total_pages = (total_reviews + limit - 1) // limit if total_reviews > 0 else 1
            
            rows = db.execute("SELECT id, username, text, date FROM reviews ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
            
            reviews_text = ""
            kb_buttons = []
            for r in rows:
                reviews_text += f"🆔 {r[0]} | 👤 {r[1]} ({r[3][:10]}):\n{r[2]}\n\n---\n"
                kb_buttons.append([{"text": f"🗑 Удалить отзыв #{r[0]}", "callback_data": f"del_review:{r[0]}"}])
                
            if not reviews_text: reviews_text = "Отзывов нет."
            
            nav_buttons = []
            if page > 1: nav_buttons.append({"text": TEXTS["btn_prev"], "callback_data": f"owner_reviews:{page-1}"})
            if page < total_pages: nav_buttons.append({"text": TEXTS["btn_next"], "callback_data": f"owner_reviews:{page+1}"})
            
            if nav_buttons: kb_buttons.append(nav_buttons)
            kb_buttons.append([{"text": TEXTS["btn_clear_reviews"], "callback_data": "clear_reviews_confirm"}])
            kb_buttons.append([{"text": "⬅️ В панель", "callback_data": "owner_menu"}])
            
            kb = {"inline_keyboard": kb_buttons}
            edit(chat_id, message_id, TEXTS["owner_reviews_title"].format(page=page, total=total_pages, reviews_text=reviews_text), kb)
            return

        if data.startswith("del_review:"):
            rev_id = data.split(":")[1]
            db.execute("DELETE FROM reviews WHERE id = ?", (rev_id,))
            db.commit()
            send(chat_id, TEXTS["review_deleted"])
            
            total_reviews = db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
            total_pages = (total_reviews + 5 - 1) // 5 if total_reviews > 0 else 1
            
            rows = db.execute("SELECT id, username, text, date FROM reviews ORDER BY id DESC LIMIT 5 OFFSET 0").fetchall()
            reviews_text = ""
            kb_buttons = []
            for r in rows:
                reviews_text += f"🆔 {r[0]} | 👤 {r[1]} ({r[3][:10]}):\n{r[2]}\n\n---\n"
                kb_buttons.append([{"text": f"🗑 Удалить отзыв #{r[0]}", "callback_data": f"del_review:{r[0]}"}])
                
            if not reviews_text: reviews_text = "Отзывов нет."
            nav_buttons = []
            if total_pages > 1: nav_buttons.append({"text": TEXTS["btn_next"], "callback_data": f"owner_reviews:2"})
            if nav_buttons: kb_buttons.append(nav_buttons)
            
            kb_buttons.append([{"text": TEXTS["btn_clear_reviews"], "callback_data": "clear_reviews_confirm"}])
            kb_buttons.append([{"text": "⬅️ В панель", "callback_data": "owner_menu"}])
            edit(chat_id, message_id, TEXTS["owner_reviews_title"].format(page=1, total=total_pages, reviews_text=reviews_text), {"inline_keyboard": kb_buttons})
            return

        if data == "clear_reviews_confirm":
            kb = {"inline_keyboard": [[{"text": TEXTS["btn_yes_clear"], "callback_data": "do_clear_reviews"}], [{"text": TEXTS["btn_no_clear"], "callback_data": "owner_reviews:1"}]]}
            edit(chat_id, message_id, TEXTS["confirm_clear_reviews"], kb)
            return

        if data == "do_clear_reviews":
            db.execute("DELETE FROM reviews")
            db.commit()
            send(chat_id, TEXTS["reviews_cleared"])
            edit(chat_id, message_id, "Готово.", {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_menu"}]]})
            return

        if data == "owner_reset":
            user_states[user_id] = {"status": "owner_reset_user"}
            edit(chat_id, message_id, TEXTS["owner_reset_prompt"], {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_menu"}]]})
            return
            
        if data == "owner_stats":
            today = time.strftime('%Y-%m-%d')
            stats = db.execute("SELECT SUM(price), COUNT(*) FROM orders WHERE status='paid' AND date LIKE ?", (f"{today}%",)).fetchone()
            turnover = stats[0] if stats[0] is not None else 0
            count = stats[1] if stats[1] is not None else 0
            users_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            edit(chat_id, message_id, TEXTS["owner_stats"].format(turnover=turnover, orders_count=count, users_count=users_count), {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "owner_menu"}]]})
            return

        if data == "owner_logs":
            rows = db.execute("SELECT buyer_username, item_type, amount, price FROM orders WHERE status='paid' ORDER BY id DESC LIMIT 10").fetchall()
            logs = ""
            for r in rows:
                item = f"{r[2]} ⭐" if r[1] == "stars" else f"Prem {r[2]}м"
                logs += f"@{r[0]} купил {item} за {r[3]} ₽\n"
            if not logs: logs = "Покупок пока нет."
            edit(chat_id, message_id, TEXTS["owner_logs"].format(logs=logs), {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "owner_menu"}]]})
            return

        if data == "owner_broadcast":
            user_states[user_id] = {"status": "owner_broadcast"}
            edit(chat_id, message_id, TEXTS["owner_broadcast"], {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_menu"}]]})
            return
            
        if data == "owner_menu":
            user_states.pop(user_id, None)
            text_hello = TEXTS["owner_hello"].format(name=first_name, username=query["from"].get("username", ""))
            keyboard = {"inline_keyboard": [
                [{"text": "📊 Статистика", "callback_data": "owner_stats"}],
                [{"text": "🧾 Последние покупки", "callback_data": "owner_logs"}],
                [{"text": "➕ Создать промокод", "callback_data": "owner_new_promo"}],
                [{"text": "📢 Сделать рассылку", "callback_data": "owner_broadcast"}],
                [{"text": "🎁 Выдать скидку 2%", "callback_data": "owner_give_discount"}],
                [{"text": "🚨 Ошибки", "callback_data": "owner_errors"}],
                [{"text": TEXTS["owner_reset_user"], "callback_data": "owner_reset"}],
                [{"text": TEXTS["btn_users_list"], "callback_data": "owner_users:1"}],
                [{"text": TEXTS["btn_reviews_admin"], "callback_data": "owner_reviews:1"}],
                [{"text": TEXTS["btn_admins_list"], "callback_data": "owner_admins"}],
                [{"text": "⬅️ В меню", "callback_data": "main_menu"}]
            ]}
            edit(chat_id, message_id, text_hello, keyboard)
            return

        if data == "owner_new_promo":
            user_states[user_id] = {"status": "owner_create_promo"}
            edit(chat_id, message_id, "Введи текст нового промокода (например, NY2025):", {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_menu"}]]})
            return

        if data.startswith("confirm:"):
            order_id = data.split(":", 1)[1]
            order = db.execute("SELECT buyer, amount, recipient, item_type, price, status FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not order: return
                
            buyer_id, amount, recipient, item_type, price, status = order
            db.execute("UPDATE orders SET status='paid' WHERE id=?", (order_id,))
            db.commit()
            
            stars_to_add = amount if item_type == "stars" else 0
            got_loyalty = add_purchase(buyer_id, stars_to_add, price)
            
            clean_username = recipient.replace("@", "")
            if item_type == "stars":
                fragment_link = f"https://fragment.com/stars/buy?recipient=@{clean_username}&quantity={amount}"
                caption_text = f"✅ Чек подтвержден. Заказ {order_id}.\n\n🎁 Покупатель: @{buyer_id}\n🎯 Получатель: {recipient}\n🌟 Количество: {amount} ⭐\n\n👇 **Ссылка для выдачи:**\n{fragment_link}"
                kb = {"inline_keyboard": [[{"text": "🛒 Купить на Fragment", "url": fragment_link}], [{"text": "⏳ Задержка (уведомить клиента)", "callback_data": f"delay:{buyer_id}"}], [{"text": "✅ Отметить как выданное", "callback_data": f"delivered:{order_id}"}]]}
            else:
                caption_text = f"✅ Чек подтвержден. Заказ {order_id}.\n\n🎁 Покупатель: @{buyer_id}\n🎯 Получатель: {recipient}\n💎 Premium: {amount} мес.\n\n⚠️ Выдай вручную."
                kb = {"inline_keyboard": [[{"text": "⏳ Задержка (уведомить клиента)", "callback_data": f"delay:{buyer_id}"}], [{"text": "✅ Отметить как выданное", "callback_data": f"delivered:{order_id}"}]]}

            try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": caption_text, "reply_markup": kb})
            except: pass
            
            item_name = f"{amount} ⭐" if item_type == "stars" else f"Telegram Premium ({amount} мес.)"
            
            try:
                msg = f"🎉 Оплата подтверждена!\nТовар: {item_name}\nПолучатель: {recipient}\n\n⏳ Звезды будут зачислены в ближайшее время (до 5 минут). Спасибо за покупку! 🎄\n\n"
                msg += TEXTS["order_completed_ask_review"]
                kb_buyer = {"inline_keyboard": [[{"text": "✍️ Оставить отзыв", "callback_data": "choose_review_type"}]]}
                send(buyer_id, msg, kb_buyer)
                if got_loyalty: send(buyer_id, TEXTS["discount_loyalty"])
            except: pass
            return

        if data.startswith("delay:"):
            buyer_id = int(data.split(":", 1)[1])
            try:
                send(buyer_id, TEXTS["delay_msg"])
                answer_callback(query["id"], "Уведомление отправлено клиенту!")
            except: pass
            return

        if data.startswith("delivered:"):
            order_id = data.split(":", 1)[1]
            db.execute("UPDATE orders SET receipt_photo = NULL WHERE id = ?", (order_id,))
            db.commit()
            try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": f"✅ Заказ {order_id} успешно выдан клиенту!\n🗑 Фото чека удалено из базы."})
            except: pass
            return

        if data.startswith("reject:"):
            order_id = data.split(":", 1)[1]
            order = db.execute("SELECT buyer, status FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not order: return
            
            buyer_id = order[0]
            db.execute("UPDATE orders SET status='rejected' WHERE id=?", (order_id,))
            db.commit()
            try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": f"❌ Чек отклонен. Заказ {order_id}."})
            except: pass
            send(buyer_id, TEXTS["receipt_rejected"])
            return

    if is_admin(user_id):
        if data == "admin_errors":
            edit(chat_id, message_id, TEXTS["errors_info_text"].format(group_link=ERROR_GROUP_LINK), {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "admin_menu"}]]})
            return

        if data == "admin_stats":
            today = time.strftime('%Y-%m-%d')
            stats = db.execute("SELECT SUM(price), COUNT(*) FROM orders WHERE status='paid' AND date LIKE ?", (f"{today}%",)).fetchone()
            turnover = stats[0] if stats[0] is not None else 0
            count = stats[1] if stats[1] is not None else 0
            edit(chat_id, message_id, TEXTS["admin_stats"].format(turnover=turnover, orders_count=count), {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "admin_menu"}]]})
            return

        if data == "admin_new_orders":
            rows = db.execute("SELECT id, buyer_username, item_type, amount, price, recipient FROM orders WHERE status='admin_checked' ORDER BY id ASC").fetchall()
            orders_text = ""
            for r in rows:
                item = f"{r[3]} ⭐" if r[2] == "stars" else f"Prem {r[3]}м"
                orders_text += f"🆔 {r[0]}\n👤 @{r[1]}\n🎯 {r[5]}\n🎁 {item} | 💵 {r[4]} ₽\n\n"
            if not orders_text: orders_text = "Одобренных заказов (ждут выдачи) нет."
            edit(chat_id, message_id, TEXTS["admin_new_orders"].format(orders_text=orders_text), {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "admin_menu"}]]})
            return

        if data == "admin_menu":
            user_states.pop(user_id, None)
            text_hello = TEXTS["admin_hello"].format(name=first_name, username=query["from"].get("username", ""))
            keyboard = {"inline_keyboard": [[{"text": "📊 Статистика", "callback_data": "admin_stats"}], [{"text": "🆕 Одобренные", "callback_data": "admin_new_orders"}], [{"text": "🚨 Ошибки", "callback_data": "admin_errors"}], [{"text": "⬅️ В меню", "callback_data": "main_menu"}]]}
            edit(chat_id, message_id, text_hello, keyboard)
            return

    if data == "accept_rules":
        db.execute("UPDATE users SET accepted_rules = 1 WHERE user_id = ?", (user_id,))
        db.commit()
        res = send(chat_id, "✅ Спасибо! Теперь вы можете пользоваться ботом.\n\n" + TEXTS["welcome"].format(name=first_name), main_menu_kb(user_id))
        if res: msg_ids[user_id] = res["message_id"]
        return

    if data.startswith("self_user:"):
        my_username = data.split(":", 1)[1]
        if state.get("status") == "waiting_username":
            state["recipient"] = my_username
            state["status"] = "awaiting_payment"
            user_states[user_id] = state
            
            discount = get_discount(user_id)
            base_price = state.get("price") or CATALOG_STARS.get(state["item_id"], CATALOG_PREMIUM.get(state["item_id"]))["price"]
            final_price = round(base_price * (1 - discount["total"] / 100))
            
            if state["type"] == "stars": pay_text = TEXTS["pay_stars"].format(recipient=my_username, amount=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
            else: pay_text = TEXTS["pay_prem"].format(recipient=my_username, months=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
                
            keyboard = {"inline_keyboard": [[{"text": TEXTS["btn_receipt"], "callback_data": "send_receipt"}], [{"text": TEXTS["btn_back"], "callback_data": "catalog_menu"}]]}
            edit(chat_id, message_id, pay_text, keyboard)
        return

    if data == "enter_friend":
        if state.get("status") == "waiting_username":
            edit(chat_id, message_id, TEXTS["ask_friend_username"], {"inline_keyboard": [[{"text": TEXTS["btn_back"], "callback_data": "catalog_menu"}]]})
        return

    if data == "support_menu":
        edit(chat_id, message_id, TEXTS["support_title"], {"inline_keyboard": [[{"text": TEXTS["btn_faq"], "callback_data": "faq"}], [{"text": TEXTS["btn_support_chat"], "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}], [{"text": TEXTS["btn_back_menu"], "callback_data": "main_menu"}]]})
        return

    if data == "faq":
        edit(chat_id, message_id, TEXTS["faq_text"], {"inline_keyboard": [[{"text": TEXTS["btn_support_chat"], "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}], [{"text": TEXTS["btn_back"], "callback_data": "support_menu"}]]})
        return

    if data == "main_menu":
        user_states.pop(user_id, None)
        show_main_menu(chat_id, message_id, user_id, name=first_name)
        return

    if data == "rules":
        edit(chat_id, message_id, TEXTS["rules_text"], {"inline_keyboard": [[{"text": TEXTS["btn_back_menu"], "callback_data": "main_menu"}]]})
        return

    if data == "reviews_menu":
        edit(chat_id, message_id, TEXTS["reviews_menu_title"], {"inline_keyboard": [[{"text": TEXTS["btn_read_reviews"], "callback_data": "read_reviews:1"}], [{"text": TEXTS["btn_read_channel_reviews"], "url": REVIEWS_CHANNEL_LINK}], [{"text": TEXTS["btn_write_review"], "callback_data": "choose_review_type"}], [{"text": TEXTS["btn_back_menu"], "callback_data": "main_menu"}]]})
        return

    if data.startswith("read_reviews"):
        page = int(data.split(":")[1]) if ":" in data else 1
        limit = 5
        offset = (page - 1) * limit
        
        total_reviews = db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        total_pages = (total_reviews + limit - 1) // limit if total_reviews > 0 else 1
        
        rows = db.execute("SELECT username, text, date FROM reviews ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        
        if not rows:
            text = TEXTS["no_reviews"]
        else:
            text = ""
            for r in rows:
                text += f"👤 {r[0]} ({r[2][:10]}):\n{r[1]}\n\n---\n"
            text = TEXTS["reviews_list"].format(page=page, total=total_pages, reviews_text=text)
            
        nav_buttons = []
        if page > 1: nav_buttons.append({"text": TEXTS["btn_prev"], "callback_data": f"read_reviews:{page-1}"})
        if page < total_pages: nav_buttons.append({"text": TEXTS["btn_next"], "callback_data": f"read_reviews:{page+1}"})
            
        kb = {"inline_keyboard": [nav_buttons] if nav_buttons else []}
        kb["inline_keyboard"].append([{"text": TEXTS["btn_read_channel_reviews"], "url": REVIEWS_CHANNEL_LINK}])
        kb["inline_keyboard"].append([{"text": TEXTS["btn_write_review"], "callback_data": "choose_review_type"}])
        kb["inline_keyboard"].append([{"text": TEXTS["btn_back"], "callback_data": "reviews_menu"}])
        edit(chat_id, message_id, text, kb)
        return

    if data == "choose_review_type":
        if not has_purchases(user_id) or has_left_review(user_id):
            send(chat_id, TEXTS["review_only_after_purchase"])
            return
        edit(chat_id, message_id, TEXTS["choose_review_type"], {"inline_keyboard": [[{"text": TEXTS["btn_public_review"], "callback_data": "write_public"}], [{"text": TEXTS["btn_anon_review"], "callback_data": "write_anon"}], [{"text": TEXTS["btn_back"], "callback_data": "reviews_menu"}]]})
        return

    if data in ("write_public", "write_anon"):
        user_states[user_id] = {"status": "waiting_review", "is_anon": 1 if data == "write_anon" else 0}
        edit(chat_id, message_id, TEXTS["ask_review"], {"inline_keyboard": [[{"text": TEXTS["btn_back"], "callback_data": "reviews_menu"}]]})
        return

    if data == "profile":
        user_states.pop(user_id, None)
        show_profile(chat_id, message_id, user_id)
        return
        
    if data == "my_orders":
        show_orders(chat_id, message_id, user_id)
        return
        
    if data == "enter_promo":
        user_states[user_id] = {"status": "user_enter_promo"}
        edit(chat_id, message_id, TEXTS["ask_promo"], {"inline_keyboard": [[{"text": TEXTS["btn_back"], "callback_data": "profile"}]]})
        return

    if data == "custom_stars":
        user_states[user_id] = {"status": "waiting_custom_amount", "receipt_sent": False}
        edit(chat_id, message_id, TEXTS["ask_custom_amount"], {"inline_keyboard": [[{"text": TEXTS["btn_back_menu"], "callback_data": "main_menu"}]]})
        return

    if data == "repeat_last":
        last_order = db.execute("SELECT item_type, amount, recipient FROM orders WHERE buyer = ? AND status = 'paid' ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
        if not last_order:
            send(chat_id, "У тебя еще нет выполненных заказов для повторения.")
            return
        
        item_type, amount, recipient = last_order
        user_states[user_id] = {"status": "waiting_username", "item_id": "repeat", "type": item_type, "amount": amount, "price": calc_price(amount) if item_type == "stars" else (1200 if amount == 3 else 3300), "receipt_sent": False}
        
        state = user_states[user_id]
        state["recipient"] = recipient
        state["status"] = "awaiting_payment"
        
        discount = get_discount(user_id)
        final_price = round(state["price"] * (1 - discount["total"] / 100))
        
        if state["type"] == "stars": pay_text = TEXTS["pay_stars"].format(recipient=recipient, amount=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
        else: pay_text = TEXTS["pay_prem"].format(recipient=recipient, months=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
            
        keyboard = {"inline_keyboard": [[{"text": TEXTS["btn_receipt"], "callback_data": "send_receipt"}], [{"text": TEXTS["btn_back"], "callback_data": "catalog_stars:1"}]]}
        
        if user_id in msg_ids: edit(chat_id, msg_ids[user_id], f"🔁 Повторяем заказ!\n\n" + pay_text, keyboard)
        else:
            res = send(chat_id, f"🔁 Повторяем заказ!\n\n" + pay_text, keyboard)
            if res: msg_ids[user_id] = res["message_id"]
        return

    if data.startswith("buy:"):
        item_id = data.split(":", 1)[1]
        item = CATALOG_STARS.get(item_id) or CATALOG_PREMIUM.get(item_id)
        if not item: return

        user_states[user_id] = {"status": "waiting_username", "item_id": item_id, "type": "stars" if item_id in CATALOG_STARS else "premium", "amount": item["amount"], "price": item["price"], "receipt_sent": False}
        
        my_username = f"@{query['from'].get('username')}" if query['from'].get('username') else None
        kb_buttons = []
        if my_username: kb_buttons.append([{"text": TEXTS["btn_send_me"], "callback_data": f"self_user:{my_username}"}])
        kb_buttons.append([{"text": TEXTS["btn_send_friend"], "callback_data": "enter_friend"}])
        kb_buttons.append([{"text": TEXTS["btn_back"], "callback_data": "catalog_stars:1"}])
        
        edit(chat_id, message_id, TEXTS["choose_recipient"], {"inline_keyboard": kb_buttons})
        return

    if data == "send_receipt":
        if state.get("status") != "awaiting_payment": return
        state["status"] = "waiting_receipt"
        user_states[user_id] = state
        send(chat_id, TEXTS["send_receipt"])
        return

# =========================
# САМОВОССТАНОВЛЕНИЕ И ЗАПУСК
# =========================
def main():
    print("Бот запускается...")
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
                try:
                    if "message" in update: handle_message(update["message"])
                    elif "callback_query" in update: handle_callback(update["callback_query"])
                except Exception as inner_e:
                    print(f"Ошибка в обработке: {inner_e}")
                    user_id = update.get("message", {}).get("from", {}).get("id") or update.get("callback_query", {}).get("from", {}).get("id")
                    if user_id:
                        user_states.pop(user_id, None)
                        try: send(user_id, TEXTS["error_restarted"])
                        except: pass
                    
                    try:
                        error_trace = traceback.format_exc()
                        if ERROR_GROUP_ID:
                            send(ERROR_GROUP_ID, f"⚠️ **ОШИБКА В БОТЕ**\n\n`{error_trace[-1000:]}`")
                        else:
                            send(OWNER_ID, f"⚠️ **ОШИБКА В БОТЕ**\n\n`{error_trace[-1000:]}`")
                    except: pass

        except KeyboardInterrupt:
            break
        except Exception as error:
            print("Глобальная ошибка:", error)
            time.sleep(3)

if __name__ == "__main__":
    main()
