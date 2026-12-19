#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Пятёрочка Stars — переработанная версия.
Python 3.10+, только стандартная библиотека.
"""

import os
import json
import time
import sqlite3
import uuid
import re
import html
import logging
import traceback
import urllib.request
import urllib.error
from pathlib import Path
from contextlib import contextmanager

# ============================================================
# НАСТРОЙКИ — ЗАПОЛНИ СВОИМИ ДАННЫМИ
# ============================================================

TOKEN = "9219587274:AAF3fHOPWSui4tFxjmdmuetgTFrdidzZXwI"
OWNER_ID = 8930073392  # Telegram ID владельца

CARD_NUMBER = "2202208901932930"
BANK_NAME = "Сбербанк"
RECIPIENT_NAME = "Александр Т"
PAYMENT_LINK = "https://www.sberbank.ru/ru/choise_bank?requisiteNumber=79954861125&bankCode=100000000111"

SUPPORT_USERNAME = "@tvorkov"

CHANNEL_ID = "@PIATEROCKASTARS"
CHANNEL_LINK = "https://t.me/piaterockastars"

REVIEWS_CHANNEL_ID = "@otpatorocka"
REVIEWS_CHANNEL_LINK = "https://t.me/otpatorocka"

ERROR_GROUP_ID = "erorstars"
ERROR_GROUP_LINK = "https://t.me/+x-WX43XgWcNkMGQy"

BOT_USERNAME = "patarockastars_bot"
MAX_CUSTOM_STARS = 100000

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"
API = f"https://api.telegram.org/bot{TOKEN}/"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)
log = logging.getLogger("piatero_stars")

# ============================================================
# КАТАЛОГ
# ============================================================

CATALOG_STARS = {
    "50": {"id": "50", "amount": 50, "price": 70},
    "75": {"id": "75", "amount": 75, "price": 115},
    "100": {"id": "100", "amount": 100, "price": 134},
    "150": {"id": "150", "amount": 150, "price": 205},
    "250": {"id": "250", "amount": 250, "price": 340},
    "350": {"id": "350", "amount": 350, "price": 470},
    "500": {"id": "500", "amount": 500, "price": 671},
    "750": {"id": "750", "amount": 750, "price": 1010},
    "1000": {"id": "1000", "amount": 1000, "price": 1350},
    "1500": {"id": "1500", "amount": 1500, "price": 2020},
    "2500": {"id": "2500", "amount": 2500, "price": 3352},
    "5000": {"id": "5000", "amount": 5000, "price": 6700},
    "10000": {"id": "10000", "amount": 10000, "price": 13410},
}

CATALOG_PREMIUM = {
    "prem3": {"id": "prem3", "amount": 3, "price": 1200},
    "prem12": {"id": "prem12", "amount": 12, "price": 3300},
}

STARS_PAGES = [
    ["50", "75", "100", "150"],
    ["250", "350", "500", "750"],
    ["1000", "1500", "2500"],
    ["5000", "10000"]
]

# ============================================================
# ТЕКСТЫ БОТА
# ============================================================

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

    "sub_required": "🔒 Для использования бота необходимо подписаться на наш канал!\n\n📢 {channel}\n\nНажми «Подписаться», а затем «Я подписался».",
    "stars_title": "🎄 **Пятёрочка Stars** 🎅\n\n🌟 Страница {page}/{total} каталога звезд:",
    "prem_title": "🎄 **Пятёрочка Stars** 🎅\n\n💎 Выбери подписку Premium:",
    "ask_custom_amount": "🔢 Напиши, сколько звезд ты хочешь купить?\n\nМинимум 50, максимум {maximum}.",
    "invalid_amount": "⚠️ Введи целое число от 50 до {maximum}.",
    "choose_recipient": "🎅 Отлично! Кому отправим?\n\nВыбери вариант на кнопках ниже:",
    "btn_send_me": "👤 Отправить себе",
    "btn_send_friend": "👥 Отправить другу",
    "ask_friend_username": "👥 Введи юзернейм друга (например, @username) или его числовой ID:",
    "invalid_user": "⚠️ Неверный формат! Введи @username или числовой ID.",

    "pay_stars": "🎁 Получатель: {recipient}\n🌟 Товар: {amount} ⭐\n💰 Скидка: {discount}%\n💵 Итого: {final_price} ₽\n\nВыбери способ оплаты:",
    "pay_prem": "🎁 Получатель: {recipient}\n💎 Товар: Telegram Premium ({months} мес.)\n💰 Скидка: {discount}%\n💵 Итого: {final_price} ₽\n\nВыбери способ оплаты:",
    "pay_card_text": "💳 **Оплата по номеру карты**\n\nБанк: {bank}\nПолучатель: {name}\nКарта: `{card}`\n\n📌 Нажми на карту, чтобы скопировать.\n\nПосле перевода нажми кнопку «Я оплатил».",
    "pay_link_text": "🔗 **Оплата по ссылке**\n\nПерейди по ссылке и оплати:\n{link}\n\nПосле оплаты нажми кнопку «Я оплатил».",
    "send_receipt": "📸 Отправь сюда фото (скриншот) чека.",
    "receipt_ok": "✅ Чек отправлен на проверку!\n\n⏳ Заказ в обработке. Пожалуйста, ожидайте до 15 минут. 🎄",
    "receipt_rejected": "❌ Администратор не смог подтвердить оплату.\n\nОтправь чек повторно или обратись в поддержку: {support}",
    "only_photo": "⚠️ Пожалуйста, отправь именно фото (скриншот), а не видео или файл.",
    "already_sent": "⚠️ Ты уже отправил чек! Ожидай проверки.",
    "sub_granted": "🎉 Спасибо за подписку!",
    "discount_loyalty": "🎁 За каждую 3-ю покупку тебе начислено 5% скидки!",

    "profile_text": "👤 Твой профиль\n\n🌟 Куплено звезд: {stars}\n💵 Потрачено рублей: {rub}\n🛍 Всего покупок: {purchases}\n\n🎟 Статус промокода: {promo_status}\n\n🔗 **Реферальная система:**\n👥 Твои рефералы: {refs} чел.\n⭐ Баланс реф. звезд: {ref_stars} / 43\n\nТвоя ссылка:\n`https://t.me/{bot_name}?start=ref_{user_id}`",
    "promo_active": "✅ Активен (+3% на 1 покупку)",
    "promo_inactive": "❌ Не активирован",
    "ask_promo": "🎟 Напиши промокод в чат:",
    "promo_invalid": "❌ Такого промокода нет, он использован или скидка уже активна.",
    "promo_success": "✅ Промокод применен! Скидка 3% сгорит после следующей покупки.",
    "promo_limit": "⚠️ Слишком много попыток ввода промокода. Попробуй позже.",

    "orders_history": "🧾 Твои заказы:\n\n{orders_text}",
    "orders_empty": "У тебя пока нет заказов.",
    "order_item": "🎁 {item_name} на {recipient}\n💰 {price} ₽ | Статус: {status}\n\n",
    "status_waiting": "⏳ На проверке",
    "status_paid": "✅ Оплачен",
    "status_rejected": "❌ Отклонен",

    "ref_new_user": "🎉 Ты пришел по приглашению! После первой покупки другу начислится бонус.",
    "ref_reward": "🎁 Твой друг совершил первую покупку! Тебе начислено +0.5 ⭐ к реферальному балансу.",
    "ref_goal_reached": "🎉 Ты накопил 43 реферальные звезды. Они зачислены в твой профиль!",

    "rules_text": "📜 **Правила магазина**\n\n1. **Честность:** Работаем честно, не берем деньги за то, что не выдадим.\n2. **Ночные задержки:** С 02:00 до 08:00 МСК возможны задержки.\n3. **Бета-тест:** Бот в стадии бета-тестирования.\n4. **Возврат:** В крайних случаях (сбой) админ вернет деньги в полном объеме.\n5. **Ошибки в реквизитах:** Если указал неверный юзернейм, сразу напиши в поддержку до выдачи.\n\nСпасибо, что выбираешь нас! 🎄🎅",

    "ask_review": "✍️ Напиши свой отзыв (максимум 100 символов).",
    "review_thanks": "🙏 Спасибо за твой отзыв! Нам очень важно твое мнение. Будем ждать тебя снова! 🎄",
    "review_too_long": "⚠️ Отзыв слишком длинный! Напиши не более 100 символов.",
    "review_only_after_purchase": "⚠️ Отзывы доступны после покупки. Один отзыв на пользователя.",
    "reviews_menu_title": "⭐ **Раздел отзывов**\n\nЗдесь ты можешь прочитать отзывы других покупателей или оставить свой.",
    "btn_read_reviews": "📖 Читать отзывы",
    "btn_write_review": "✍️ Написать отзыв",
    "no_reviews": "Пока нет отзывов. Стань первым! 😉",
    "btn_read_channel_reviews": "📢 Читать отзывы в канале",
    "reviews_list": "⭐ **Отзывы (Стр. {page}/{total}):**\n\n{reviews_text}",
    "order_completed_ask_review": "🎉 **Твой заказ оплачен!** Спасибо за покупку в Пятёрочка Stars!\n\nПосле выдачи можешь оставить отзыв.",
    "btn_anon_review": "🕵️ Анонимный отзыв",
    "btn_public_review": "👤 Публичный отзыв",
    "choose_review_type": "Как ты хочешь оставить отзыв?",

    "error_restarted": "⚠️ Произошла ошибка. Попробуй ещё раз или напиши в поддержку.",
    "btn_faq": "❓ Частые вопросы (FAQ)",
    "btn_support_chat": "💬 Написать в поддержку",
    "support_title": "🆘 **Поддержка**\n\nПеред тем как писать нам, ознакомься с частыми вопросами.",
    "faq_text": "❓ **Часто задаваемые вопросы**\n\n**1. Сколько ждать выдачи?** Обычно до 15 минут, ночью возможны задержки.\n\n**2. Что делать при ошибке в юзернейме?** Сразу пиши в поддержку, пока заказ не выдан.\n\n**3. Почему бот не принимает чек?** Отправь именно фото чека.\n\n**4. Как работают скидки?** 5% на каждую третью покупку и промокод 3% на одну покупку.\n\n**5. Как получить звезды бесплатно?** Приглашай друзей. После первой оплаченной покупки приглашённого начисляется 0.5 реферальной звезды.",

    "owner_panel": "👑 **Панель Владельца**\n\nВыбери действие:",
    "owner_stats": "📊 Оборот за сегодня: **{turnover} ₽**\n🛍 Оплаченных заказов сегодня: {orders_count}\n👥 Всего пользователей: {users_count}",
    "owner_logs": "🧾 **Последние 10 покупок:**\n\n{logs}",
    "owner_broadcast": "📢 Напиши текст для рассылки:",
    "owner_broadcast_ok": "✅ Рассылка завершена. Сообщение доставлено {count} пользователям.",
    "owner_reset_user": "🔄 Сбросить статистику пользователя",
    "owner_reset_prompt": "Введи @username или ID пользователя, чью статистику нужно обнулить:",
    "owner_reset_done": "✅ Статистика пользователя {user} обнулена.",
    "owner_reset_fail": "❌ Пользователь не найден в базе.",
    "owner_reviews_title": "⭐ **Управление отзывами (Стр. {page}/{total}):**\n\n{reviews_text}",
    "btn_clear_reviews": "🗑 Удалить ВСЕ отзывы",
    "confirm_clear_reviews": "⚠️ **Удалить ВСЕ отзывы?** Действие необратимо.",
    "btn_yes_clear": "✅ Да, удалить все",
    "btn_no_clear": "❌ Отмена",
    "reviews_cleared": "✅ Все отзывы удалены!",
    "review_deleted": "✅ Отзыв удалён!",
    "owner_users_title": "👥 **Пользователи (Стр. {page}/{total}):**\n\n{users_text}",
    "btn_users_list": "👥 Список пользователей",
    "btn_reviews_admin": "⭐ Управление отзывами",
    "btn_admins_list": "🛡 Управление админами",
    "owner_admins_title": "🛡 **Список админов:**\n\n{admins_text}",
    "btn_add_admin": "➕ Добавить админа (по ID)",
    "ask_admin_id": "Введи ID пользователя для назначения админом:",
    "admin_added": "✅ Пользователь {user} теперь админ!",
    "admin_not_found": "❌ Пользователь не найден: он должен сначала запустить бота.",
    "btn_give_discount": "🎁 Выдать скидку 2%",
    "ask_discount_user": "Введи @username или ID пользователя для скидки 2%.",
    "discount_added": "✅ Пользователю {user} выдана скидка 2%!",
    "discount_already": "⚠️ У пользователя уже есть активная скидка.",
    "errors_info_text": "🚨 Ошибки бота:\n{group_link}",
    "admin_stats": "📊 Оборот за сегодня: **{turnover} ₽**\n🛍 Оплаченных заказов сегодня: {orders_count}",
    "admin_new_orders": "🆕 **Заказы, ожидающие выдачи:**\n\n{orders_text}",
    "delay_msg": "⏳ Небольшая задержка! Заказ займёт чуть больше времени. Если есть вопросы — напиши в поддержку.",
}

# ============================================================
# БАЗА ДАННЫХ
# ============================================================

db = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=30)
db.row_factory = sqlite3.Row
db.execute("PRAGMA journal_mode=WAL")
db.execute("PRAGMA foreign_keys=ON")
db.execute("PRAGMA busy_timeout=30000")

user_states = {}
msg_ids = {}
promo_attempts = {}


@contextmanager
def transaction():
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_db():
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
      user_id INTEGER PRIMARY KEY, lang TEXT, username TEXT, first_name TEXT,
      purchases INTEGER NOT NULL DEFAULT 0, total_stars INTEGER NOT NULL DEFAULT 0,
      total_spent INTEGER NOT NULL DEFAULT 0, promo_discount INTEGER NOT NULL DEFAULT 0,
      referrer_id INTEGER, ref_count INTEGER NOT NULL DEFAULT 0,
      ref_stars REAL NOT NULL DEFAULT 0, ref_bonus_paid INTEGER NOT NULL DEFAULT 0,
      accepted_rules INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS orders (
      id TEXT PRIMARY KEY, buyer INTEGER NOT NULL, buyer_username TEXT, recipient TEXT,
      item_type TEXT NOT NULL, amount INTEGER NOT NULL, price INTEGER NOT NULL,
      status TEXT NOT NULL, receipt_photo TEXT, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS promo_codes (
      code TEXT PRIMARY KEY, is_used INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS reviews (
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, username TEXT,
      text TEXT NOT NULL, is_anon INTEGER NOT NULL DEFAULT 0,
      date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY);
    CREATE INDEX IF NOT EXISTS idx_orders_buyer_date ON orders(buyer, date);
    CREATE INDEX IF NOT EXISTS idx_orders_status_date ON orders(status, date);
    """)

    # Мягкая миграция старой базы данных.
    migrations = [
        ("users", "purchases", "INTEGER DEFAULT 0"),
        ("users", "total_stars", "INTEGER DEFAULT 0"),
        ("users", "total_spent", "INTEGER DEFAULT 0"),
        ("users", "promo_discount", "INTEGER DEFAULT 0"),
        ("users", "referrer_id", "INTEGER"),
        ("users", "ref_count", "INTEGER DEFAULT 0"),
        ("users", "ref_stars", "REAL DEFAULT 0"),
        ("users", "ref_bonus_paid", "INTEGER DEFAULT 0"),
        ("users", "accepted_rules", "INTEGER DEFAULT 0"),
        ("users", "username", "TEXT"),
        ("users", "first_name", "TEXT"),
        ("orders", "date", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
        ("orders", "receipt_photo", "TEXT"),
        ("reviews", "is_anon", "INTEGER DEFAULT 0"),
    ]

    for table, col, definition in migrations:
        cols = {
            row["name"]
            for row in db.execute(f"PRAGMA table_info({table})")
        }
        if col not in cols:
            db.execute(
                f"ALTER TABLE {table} ADD COLUMN {col} {definition}"
            )

    db.commit()


init_db()


def tg(method, params=None):
    if not TOKEN or TOKEN == "ВСТАВЬ_НОВЫЙ_ТОКЕН_БОТА":
        raise RuntimeError("Вставь новый токен бота в настройку TOKEN.")

    payload = json.dumps(
        params or {},
        ensure_ascii=False
    ).encode("utf-8")

    req = urllib.request.Request(
        API + method,
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Telegram HTTP {exc.code}: {body}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Ошибка сети Telegram: {exc.reason}"
        ) from exc

    if not result.get("ok"):
        raise RuntimeError(
            result.get("description", "Telegram API error")
        )

    return result["result"]
    def send(chat_id, text, keyboard=None, parse_mode="Markdown"):
    params = {"chat_id": chat_id, "text": str(text)}

    if parse_mode:
        params["parse_mode"] = parse_mode

    if keyboard:
        params["reply_markup"] = keyboard

    try:
        return tg("sendMessage", params)
    except Exception as exc:
        if parse_mode:
            params.pop("parse_mode", None)
            try:
                return tg("sendMessage", params)
            except Exception:
                log.warning(
                    "Не удалось отправить сообщение в %s: %s",
                    chat_id, exc
                )
        else:
            log.warning(
                "Не удалось отправить сообщение в %s: %s",
                chat_id, exc
            )
        return None


def send_plain(chat_id, text, keyboard=None):
    return send(chat_id, text, keyboard, parse_mode=None)


def edit(chat_id, message_id, text, keyboard=None, parse_mode="Markdown"):
    if not message_id:
        return send(chat_id, text, keyboard, parse_mode)

    params = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": str(text)
    }

    if parse_mode:
        params["parse_mode"] = parse_mode

    if keyboard:
        params["reply_markup"] = keyboard

    try:
        return tg("editMessageText", params)
    except Exception as exc:
        if "message is not modified" in str(exc):
            return None

        if parse_mode:
            params.pop("parse_mode", None)
            try:
                return tg("editMessageText", params)
            except Exception as second:
                log.warning("Не удалось изменить сообщение: %s", second)
        else:
            log.warning("Не удалось изменить сообщение: %s", exc)

        return None


def answer_callback(callback_id, text=""):
    try:
        tg("answerCallbackQuery", {
            "callback_query_id": callback_id,
            "text": text
        })
    except Exception as exc:
        log.debug("answerCallbackQuery: %s", exc)


def get_user_info(user_id):
    db.execute(
        "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
        (user_id,)
    )
    db.commit()

    row = db.execute("""
        SELECT purchases,total_stars,total_spent,promo_discount,
               ref_count,ref_stars,accepted_rules
        FROM users WHERE user_id=?
    """, (user_id,)).fetchone()

    return tuple(row) if row else (0, 0, 0, 0, 0, 0.0, 0)


def is_admin(user_id):
    if user_id == OWNER_ID and OWNER_ID:
        return True

    return db.execute(
        "SELECT 1 FROM admins WHERE user_id=?",
        (user_id,)
    ).fetchone() is not None


def get_admins_list():
    return [
        row[0]
        for row in db.execute("SELECT user_id FROM admins").fetchall()
    ]


def check_subscription(user_id):
    try:
        member = tg("getChatMember", {
            "chat_id": CHANNEL_ID,
            "user_id": user_id
        })
        return member.get("status") in (
            "member", "administrator", "creator"
        )
    except Exception as exc:
        log.warning("Проверка подписки не удалась: %s", exc)
        return False


def calc_price(stars):
    if stars < 100:
        return round(stars * 1.40)
    if stars < 500:
        return round(stars * 1.36)
    if stars < 1000:
        return round(stars * 1.35)
    return round(stars * 1.34)


def get_discount(user_id):
    purchases, _, _, promo, *_ = get_user_info(user_id)
    loyalty = 5 if (purchases + 1) % 3 == 0 else 0

    return {
        "loyalty": loyalty,
        "promo": promo,
        "total": min(100, loyalty + promo)
    }


def is_valid_target(target):
    target = target.strip()
    return (
        target.isdigit()
        or bool(re.fullmatch(r"@[A-Za-z0-9_]{5,32}", target))
    )


def has_purchases(user_id):
    return db.execute("""
        SELECT 1 FROM orders
        WHERE buyer=? AND status IN ('paid','delivered')
        LIMIT 1
    """, (user_id,)).fetchone() is not None


def has_left_review(user_id):
    return db.execute(
        "SELECT 1 FROM reviews WHERE user_id=? LIMIT 1",
        (user_id,)
    ).fetchone() is not None


def target_row(target):
    target = target.strip()

    if target.isdigit():
        return db.execute(
            "SELECT user_id FROM users WHERE user_id=?",
            (int(target),)
        ).fetchone()

    return db.execute(
        "SELECT user_id FROM users WHERE lower(username)=lower(?)",
        (target.lstrip("@"),)
    ).fetchone()


def main_menu_kb(user_id):
    last_order = db.execute("""
        SELECT 1 FROM orders
        WHERE buyer=? AND status IN ('paid','delivered')
        ORDER BY date DESC,rowid DESC LIMIT 1
    """, (user_id,)).fetchone()

    buttons = [
        [{
            "text": TEXTS["btn_buy_stars"],
            "callback_data": "catalog_stars:1"
        }],
        [{
            "text": TEXTS["btn_buy_prem"],
            "callback_data": "catalog_prem"
        }],
    ]

    if last_order:
        buttons.append([{
            "text": TEXTS["btn_repeat"],
            "callback_data": "repeat_last"
        }])

    buttons.extend([
        [{
            "text": TEXTS["btn_custom"],
            "callback_data": "custom_stars"
        }],
        [{
            "text": TEXTS["btn_profile"],
            "callback_data": "profile"
        }],
        [{
            "text": TEXTS["btn_reviews"],
            "callback_data": "reviews_menu"
        }],
        [{
            "text": TEXTS["btn_rules"],
            "callback_data": "rules"
        }],
        [{
            "text": TEXTS["btn_support"],
            "callback_data": "support_menu"
        }],
    ])

    return {"inline_keyboard": buttons}


def show_main_menu(chat_id, message_id, user_id, name=""):
    edit(
        chat_id,
        message_id,
        TEXTS["welcome"].format(name=name or "друг"),
        main_menu_kb(user_id)
    )


def choose_recipient(
    chat_id, message_id, user_id, state, username=None
):
    buttons = []

    if username:
        buttons.append([{
            "text": TEXTS["btn_send_me"],
            "callback_data": f"self_user:@{username}"
        }])

    buttons += [
        [{
            "text": TEXTS["btn_send_friend"],
            "callback_data": "enter_friend"
        }],
        [{
            "text": TEXTS["btn_back"],
            "callback_data": "main_menu"
        }],
    ]

    edit(
        chat_id,
        message_id,
        TEXTS["choose_recipient"],
        {"inline_keyboard": buttons}
    )


def render_payment(
    chat_id, message_id, user_id, state, prefix=""
):
    discount = get_discount(user_id)
    base_price = int(state["price"])

    final_price = max(
        0,
        round(base_price * (1 - discount["total"] / 100))
    )

    state.update(
        status="awaiting_payment",
        discount=discount["total"],
        final_price=final_price
    )

    user_states[user_id] = state

    if state["type"] == "stars":
        body = TEXTS["pay_stars"].format(
            recipient=state["recipient"],
            amount=state["amount"],
            discount=discount["total"],
            final_price=final_price
        )
    else:
        body = TEXTS["pay_prem"].format(
            recipient=state["recipient"],
            months=state["amount"],
            discount=discount["total"],
            final_price=final_price
        )

    keyboard = {
        "inline_keyboard": [
            [{
                "text": TEXTS["btn_pay_card"],
                "callback_data": "pay_card"
            }],
            [{
                "text": TEXTS["btn_pay_link"],
                "callback_data": "pay_link"
            }],
            [{
                "text": TEXTS["btn_back"],
                "callback_data": "main_menu"
            }],
        ]
    }

    edit(chat_id, message_id, prefix + body, keyboard)


def show_catalog_stars(chat_id, message_id, user_id, page=1):
    page = max(1, min(int(page), len(STARS_PAGES)))
    discount = get_discount(user_id)
    buttons = []

    for item_id in STARS_PAGES[page - 1]:
        item = CATALOG_STARS[item_id]
        price = round(
            item["price"] * (1 - discount["total"] / 100)
        )

        label = f"❄️ {item['amount']} ⭐ — "

        if discount["total"]:
            label += f"~{item['price']}~ {price} ₽"
        else:
            label += f"{price} ₽"

        buttons.append([{
            "text": label,
            "callback_data": "buy:" + item_id
        }])

    nav = []

    if page > 1:
        nav.append({
            "text": TEXTS["btn_prev"],
            "callback_data": f"catalog_stars:{page-1}"
        })

    if page < len(STARS_PAGES):
        nav.append({
            "text": TEXTS["btn_next"],
            "callback_data": f"catalog_stars:{page+1}"
        })

    if nav:
        buttons.append(nav)

    buttons += [
        [{
            "text": TEXTS["btn_custom"],
            "callback_data": "custom_stars"
        }],
        [{
            "text": TEXTS["btn_back_menu"],
            "callback_data": "main_menu"
        }],
    ]

    title = TEXTS["stars_title"].format(
        page=page,
        total=len(STARS_PAGES)
    )

    if discount["total"]:
        title += f"\n\nТвоя скидка: {discount['total']}%"

    edit(
        chat_id,
        message_id,
        title,
        {"inline_keyboard": buttons}
    )


def show_catalog_premium(chat_id, message_id, user_id):
    discount = get_discount(user_id)
    buttons = []

    for item in CATALOG_PREMIUM.values():
        price = round(
            item["price"] * (1 - discount["total"] / 100)
        )

        label = "3 мес." if item["amount"] == 3 else "1 год"

        if discount["total"]:
            price_text = f"~{item['price']}~ {price} ₽"
        else:
            price_text = f"{price} ₽"

        buttons.append([{
            "text": f"💎 Premium {label} — {price_text}",
            "callback_data": "buy:" + item["id"]
        }])

    buttons.append([{
        "text": TEXTS["btn_back_menu"],
        "callback_data": "main_menu"
    }])

    title = TEXTS["prem_title"]

    if discount["total"]:
        title += f"\n\nТвоя скидка: {discount['total']}%"

    edit(
        chat_id,
        message_id,
        title,
        {"inline_keyboard": buttons}
    )


def show_profile(chat_id, message_id, user_id):
    purchases, stars, rub, promo, refs, ref_stars, _accepted = (
        get_user_info(user_id)
    )

    promo_status = (
        TEXTS["promo_active"] if promo
        else TEXTS["promo_inactive"]
    )

    body = TEXTS["profile_text"].format(
        stars=stars,
        rub=rub,
        purchases=purchases,
        promo_status=promo_status,
        refs=refs,
        ref_stars=f"{ref_stars:g}",
        bot_name=BOT_USERNAME,
        user_id=user_id
    )

    kb = {
        "inline_keyboard": [
            [{
                "text": TEXTS["btn_my_orders"],
                "callback_data": "my_orders"
            }],
            [{
                "text": "🎟 Ввести промокод",
                "callback_data": "enter_promo"
            }],
            [{
                "text": TEXTS["btn_back_menu"],
                "callback_data": "main_menu"
            }],
        ]
    }

    edit(chat_id, message_id, body, kb)


def show_orders(chat_id, message_id, user_id):
    rows = db.execute("""
        SELECT item_type,amount,price,recipient,status
        FROM orders
        WHERE buyer=?
        ORDER BY date DESC,rowid DESC
        LIMIT 10
    """, (user_id,)).fetchall()

    if not rows:
        edit(
            chat_id,
            message_id,
            TEXTS["orders_empty"],
            {"inline_keyboard": [[{
                "text": TEXTS["btn_back"],
                "callback_data": "profile"
            }]]}
        )
        return

    parts = []

    for row in rows:
        if row["item_type"] == "stars":
            item = f"{row['amount']} ⭐"
        else:
            item = f"Premium {row['amount']} мес."

        status = {
            "paid": "✅ Оплачен",
            "delivered": "🎉 Выдан",
            "rejected": TEXTS["status_rejected"],
            "waiting_check": "⏳ Проверка чека",
            "admin_checked": "🛠 Готовится к выдаче"
        }.get(row["status"], row["status"])

        parts.append(
            TEXTS["order_item"].format(
                item_name=item,
                recipient=row["recipient"],
                price=row["price"],
                status=status
            )
        )

    edit(
        chat_id,
        message_id,
        TEXTS["orders_history"].format(
            orders_text="".join(parts)
        ),
        {"inline_keyboard": [[{
            "text": TEXTS["btn_back"],
            "callback_data": "profile"
        }]]}
    )


def pay_referral_bonus(user_id):
    notify_id = None
    goal = False

    with transaction():
        user = db.execute("""
            SELECT referrer_id,ref_bonus_paid
            FROM users WHERE user_id=?
        """, (user_id,)).fetchone()

        if (
            not user
            or user["referrer_id"] is None
            or user["ref_bonus_paid"]
        ):
            return

        referrer = user["referrer_id"]

        exists = db.execute(
            "SELECT 1 FROM users WHERE user_id=?",
            (referrer,)
        ).fetchone()

        if not exists or referrer == user_id:
            return

        db.execute("""
            UPDATE users SET ref_bonus_paid=1
            WHERE user_id=? AND ref_bonus_paid=0
        """, (user_id,))

        if db.execute("SELECT changes()").fetchone()[0] != 1:
            return

        db.execute("""
            UPDATE users
            SET ref_stars=ref_stars+0.5,
                ref_count=ref_count+1
            WHERE user_id=?
        """, (referrer,))

        row = db.execute(
            "SELECT ref_stars FROM users WHERE user_id=?",
            (referrer,)
        ).fetchone()

        if row and row["ref_stars"] >= 43:
            db.execute("""
                UPDATE users
                SET total_stars=total_stars+43,
                    ref_stars=ref_stars-43
                WHERE user_id=?
            """, (referrer,))
            goal = True

        notify_id = referrer

    if notify_id:
        send(
            notify_id,
            TEXTS["ref_goal_reached"] if goal
            else TEXTS["ref_reward"]
        )


def approve_payment(order_id):
    """Начисляет покупку только при переходе admin_checked -> paid."""
    with transaction():
        order = db.execute(
            "SELECT * FROM orders WHERE id=?",
            (order_id,)
        ).fetchone()

        if not order or order["status"] != "admin_checked":
            return None

        cur = db.execute("""
            UPDATE orders SET status='paid'
            WHERE id=? AND status='admin_checked'
        """, (order_id,))

        if cur.rowcount != 1:
            return None

        stars = (
            order["amount"]
            if order["item_type"] == "stars"
            else 0
        )

        db.execute("""
            UPDATE users
            SET purchases=purchases+1,
                total_stars=total_stars+?,
                total_spent=total_spent+?,
                promo_discount=0
            WHERE user_id=?
        """, (stars, order["price"], order["buyer"]))

        purchases = db.execute(
            "SELECT purchases FROM users WHERE user_id=?",
            (order["buyer"],)
        ).fetchone()["purchases"]

    pay_referral_bonus(order["buyer"])

    return dict(order), purchases % 3 == 0


def reject_order(order_id, allowed_statuses):
    placeholders = ",".join("?" for _ in allowed_statuses)

    with transaction():
        order = db.execute(
            "SELECT buyer,status FROM orders WHERE id=?",
            (order_id,)
        ).fetchone()

        if not order or order["status"] not in allowed_statuses:
            return None

        cur = db.execute(
            f"""
            UPDATE orders SET status='rejected'
            WHERE id=? AND status IN ({placeholders})
            """,
            (order_id, *allowed_statuses)
        )

        return order["buyer"] if cur.rowcount == 1 else None


def handle_photo_receipt(message, state):
    user_id = message["from"]["id"]
    chat_id = message["chat"]["id"]

    if state.get("status") != "waiting_receipt":
        return False

    if not message.get("photo"):
        send(chat_id, TEXTS["only_photo"])
        return True

    if state.get("receipt_sent"):
        send(chat_id, TEXTS["already_sent"])
        return True

    order_id = uuid.uuid4().hex[:10]
    photo_id = message["photo"][-1]["file_id"]
    price = int(state["final_price"])
    username = message["from"].get("username") or ""

    with transaction():
        db.execute("""
            INSERT INTO orders
            (id,buyer,buyer_username,recipient,item_type,amount,
             price,status,receipt_photo)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            order_id,
            user_id,
            username,
            state["recipient"],
            state["type"],
            state["amount"],
            price,
            "waiting_check",
            photo_id
        ))

    item_name = (
        f"{state['amount']} ⭐"
        if state["type"] == "stars"
        else f"Premium ({state['amount']} мес.)"
    )

    caption = (
        f"🎄 ЧЕК НА ПРОВЕРКУ 🎄\n\n"
        f"🆔 Заказ: {order_id}\n"
        f"👤 Покупатель: @{username or 'без username'} "
        f"(ID: {user_id})\n"
        f"🎯 Получатель: {state['recipient']}\n"
        f"🎁 Товар: {item_name}\n"
        f"💰 Скидка: {state.get('discount', 0)}%\n"
        f"💵 К оплате: {price} ₽"
    )

    keyboard = {
        "inline_keyboard": [
            [{
                "text": "✅ Проверить чек",
                "callback_data": f"admin_approve:{order_id}"
            }],
            [{
                "text": "❌ Отклонить",
                "callback_data": f"admin_reject:{order_id}"
            }],
        ]
    }

    for admin_id in set([OWNER_ID] + get_admins_list()):
        try:
            tg("sendPhoto", {
                "chat_id": admin_id,
                "photo": photo_id,
                "caption": caption,
                "reply_markup": keyboard
            })
        except Exception as exc:
            log.warning(
                "Не удалось отправить чек админу %s: %s",
                admin_id, exc
            )

    user_states.pop(user_id, None)
    send(chat_id, TEXTS["receipt_ok"])
    return True


def owner_keyboard():
    return {
        "inline_keyboard": [
            [{
                "text": "📊 Статистика",
                "callback_data": "owner_stats"
            }],
            [{
                "text": "🧾 Последние покупки",
                "callback_data": "owner_logs"
            }],
            [{
                "text": "➕ Создать промокод",
                "callback_data": "owner_new_promo"
            }],
            [{
                "text": "📢 Сделать рассылку",
                "callback_data": "owner_broadcast"
            }],
            [{
                "text": TEXTS["btn_give_discount"],
                "callback_data": "owner_give_discount"
            }],
            [{
                "text": "🚨 Ошибки",
                "callback_data": "owner_errors"
            }],
            [{
                "text": TEXTS["owner_reset_user"],
                "callback_data": "owner_reset"
            }],
            [{
                "text": TEXTS["btn_users_list"],
                "callback_data": "owner_users:1"
            }],
            [{
                "text": TEXTS["btn_reviews_admin"],
                "callback_data": "owner_reviews:1"
            }],
            [{
                "text": TEXTS["btn_admins_list"],
                "callback_data": "owner_admins"
            }],
            [{
                "text": "⬅️ В меню",
                "callback_data": "main_menu"
            }],
        ]
    }


def admin_keyboard():
    return {
        "inline_keyboard": [
            [{
                "text": "📊 Статистика",
                "callback_data": "admin_stats"
            }],
            [{
                "text": "🆕 Новые заказы",
                "callback_data": "admin_new_orders"
            }],
            [{
                "text": "🚨 Ошибки",
                "callback_data": "admin_errors"
            }],
            [{
                "text": "⬅️ В меню",
                "callback_data": "main_menu"
            }],
        ]
    }def handle_message(message):
    chat_id = message["chat"]["id"]
    user = message.get("from", {})
    user_id = user.get("id")

    if not user_id:
        return

    text = message.get("text", "")
    username = user.get("username") or ""
    first_name = user.get("first_name") or "друг"
    state = user_states.get(user_id, {})

    db.execute("""
        INSERT OR IGNORE INTO users
        (user_id,lang,username,first_name)
        VALUES(?,'ru',?,?)
    """, (user_id, username, first_name))

    db.execute("""
        UPDATE users SET username=?,first_name=?
        WHERE user_id=?
    """, (username, first_name, user_id))
    db.commit()

    if (
        message.get("video")
        or message.get("animation")
        or message.get("document")
        or message.get("sticker")
    ):
        send(chat_id, TEXTS["only_photo"])
        return

    if state.get("status") == "waiting_receipt":
        if handle_photo_receipt(message, state):
            return

    status = state.get("status")

    if status == "owner_give_discount" and user_id == OWNER_ID:
        row = target_row(text)

        if row:
            with transaction():
                cur = db.execute("""
                    UPDATE users SET promo_discount=2
                    WHERE user_id=? AND promo_discount=0
                """, (row["user_id"],))

            if cur.rowcount:
                send(
                    chat_id,
                    TEXTS["discount_added"].format(user=text)
                )
            else:
                send(chat_id, TEXTS["discount_already"])
        else:
            send(chat_id, TEXTS["owner_reset_fail"])

        user_states.pop(user_id, None)
        send(chat_id, "Готово.", owner_keyboard())
        return

    if status == "owner_reset_user" and user_id == OWNER_ID:
        row = target_row(text)

        if row:
            db.execute("""
                UPDATE users
                SET purchases=0,
                    total_stars=0,
                    total_spent=0,
                    promo_discount=0
                WHERE user_id=?
            """, (row["user_id"],))
            db.commit()

            send(
                chat_id,
                TEXTS["owner_reset_done"].format(user=text)
            )
        else:
            send(chat_id, TEXTS["owner_reset_fail"])

        user_states.pop(user_id, None)
        send(chat_id, "Готово.", owner_keyboard())
        return

    if status == "owner_add_admin" and user_id == OWNER_ID:
        if not text.strip().isdigit():
            send(chat_id, "⚠️ Введи числовой ID.")
            return

        target_id = int(text.strip())

        if not db.execute(
            "SELECT 1 FROM users WHERE user_id=?",
            (target_id,)
        ).fetchone():
            send(chat_id, TEXTS["admin_not_found"])
        else:
            db.execute(
                "INSERT OR IGNORE INTO admins(user_id) VALUES(?)",
                (target_id,)
            )
            db.commit()

            send(
                chat_id,
                TEXTS["admin_added"].format(user=target_id)
            )

        user_states.pop(user_id, None)
        send(chat_id, "Готово.", owner_keyboard())
        return

    if status == "owner_create_promo" and user_id == OWNER_ID:
        code = text.strip().upper()

        if not re.fullmatch(r"[A-ZА-Я0-9_-]{3,32}", code):
            send(
                chat_id,
                "Промокод: 3–32 символа, буквы/цифры/дефис."
            )
            return

        try:
            db.execute(
                "INSERT INTO promo_codes(code) VALUES(?)",
                (code,)
            )
            db.commit()
            send(chat_id, f"✅ Промокод {code} создан!")
        except sqlite3.IntegrityError:
            send(chat_id, "Такой промокод уже существует.")

        user_states.pop(user_id, None)
        return

    if status == "owner_broadcast" and user_id == OWNER_ID:
        rows = db.execute(
            "SELECT user_id FROM users"
        ).fetchall()

        send(
            chat_id,
            f"⏳ Начинаю рассылку для {len(rows)} пользователей..."
        )

        count = 0

        for row in rows:
            if send_plain(row["user_id"], text):
                count += 1
            time.sleep(0.05)

        send(
            chat_id,
            TEXTS["owner_broadcast_ok"].format(count=count)
        )

        user_states.pop(user_id, None)
        return

    if status == "user_enter_promo":
        attempts = promo_attempts.get(user_id, 0)

        if attempts >= 5:
            send(chat_id, TEXTS["promo_limit"])
            user_states.pop(user_id, None)
            return

        promo_attempts[user_id] = attempts + 1

        with transaction():
            current = db.execute("""
                SELECT promo_discount FROM users
                WHERE user_id=?
            """, (user_id,)).fetchone()

            if current and current["promo_discount"]:
                applied = False
            else:
                cur = db.execute("""
                    UPDATE promo_codes
                    SET is_used=1
                    WHERE code=? AND is_used=0
                """, (text.strip().upper(),))

                applied = cur.rowcount == 1

                if applied:
                    db.execute("""
                        UPDATE users SET promo_discount=3
                        WHERE user_id=? AND promo_discount=0
                    """, (user_id,))

        send(
            chat_id,
            TEXTS["promo_success"] if applied
            else TEXTS["promo_invalid"]
        )

        user_states.pop(user_id, None)
        return

    if status == "waiting_review":
        if len(text) > 100:
            send(chat_id, TEXTS["review_too_long"])
            return

        if not text.strip():
            send(chat_id, "Отзыв не должен быть пустым.")
            return

        is_anon = int(state.get("is_anon", 0))

        display = (
            "Аноним"
            if is_anon
            else ("@" + username if username else first_name)
        )

        with transaction():
            db.execute("""
                INSERT INTO reviews(user_id,username,text,is_anon)
                VALUES(?,?,?,?)
            """, (user_id, display, text.strip(), is_anon))

        send_plain(
            OWNER_ID,
            f"⭐ НОВЫЙ ОТЗЫВ ⭐\n\n"
            f"От: {display} (ID: {user_id})\n\n{text.strip()}"
        )

        if REVIEWS_CHANNEL_ID:
            send_plain(
                REVIEWS_CHANNEL_ID,
                f"⭐ Новый отзыв!\n\n"
                f"Автор: {display}\nТекст: {text.strip()}"
            )

        send(chat_id, TEXTS["review_thanks"])
        user_states.pop(user_id, None)

        send(
            chat_id,
            TEXTS["welcome"].format(name=first_name),
            main_menu_kb(user_id)
        )
        return

    if text.startswith("/start"):
        user_states.pop(user_id, None)

        if text.startswith("/start ref_"):
            try:
                ref_id = int(
                    text.split("ref_", 1)[1].split()[0]
                )

                if (
                    ref_id != user_id
                    and db.execute(
                        "SELECT 1 FROM users WHERE user_id=?",
                        (ref_id,)
                    ).fetchone()
                ):
                    db.execute("""
                        UPDATE users SET referrer_id=?
                        WHERE user_id=? AND referrer_id IS NULL
                    """, (ref_id, user_id))
                    db.commit()

                    send(chat_id, TEXTS["ref_new_user"])

            except (ValueError, IndexError):
                pass

        if not check_subscription(user_id):
            send(
                chat_id,
                TEXTS["sub_required"].format(channel=CHANNEL_ID),
                {
                    "inline_keyboard": [
                        [{
                            "text": TEXTS["btn_subscribe"],
                            "url": CHANNEL_LINK
                        }],
                        [{
                            "text": TEXTS["btn_check_sub"],
                            "callback_data": "check_sub"
                        }]
                    ]
                }
            )
            return

        accepted = get_user_info(user_id)[6]

        if not accepted:
            rules = TEXTS["rules_text"].replace(
                "📜 **Правила магазина**", ""
            ).strip()

            send(
                chat_id,
                "👋 Добро пожаловать в Пятёрочка Stars!\n\n"
                f"{rules}\n\n"
                "Нажимая кнопку ниже, ты подтверждаешь согласие.",
                {
                    "inline_keyboard": [[{
                        "text": TEXTS["btn_accept_rules"],
                        "callback_data": "accept_rules"
                    }]]
                }
            )
        else:
            res = send(
                chat_id,
                TEXTS["welcome"].format(name=first_name),
                main_menu_kb(user_id)
            )

            if res:
                msg_ids[user_id] = res["message_id"]

        return

    if text == "/admin":
        if not is_admin(user_id):
            send(chat_id, "⛔ Нет доступа.")
            return

        user_states.pop(user_id, None)

        if user_id == OWNER_ID:
            send(
                chat_id,
                "👑 Панель владельца\n\n"
                "☕️ Самое время для газявы!",
                owner_keyboard()
            )
        else:
            send(
                chat_id,
                "⚙️ Панель администратора",
                admin_keyboard()
            )

        return

    if text == "/cancel":
        user_states.pop(user_id, None)
        send(chat_id, "❌ Отменено.")
        send(
            chat_id,
            TEXTS["welcome"].format(name=first_name),
            main_menu_kb(user_id)
        )
        return

    if status == "waiting_custom_amount":
        if (
            not text.isdigit()
            or not (50 <= int(text) <= MAX_CUSTOM_STARS)
        ):
            send(
                chat_id,
                TEXTS["invalid_amount"].format(
                    maximum=MAX_CUSTOM_STARS
                )
            )
            return

        amount = int(text)

        state.update(
            amount=amount,
            price=calc_price(amount),
            type="stars",
            status="waiting_username",
            receipt_sent=False
        )

        user_states[user_id] = state

        choose_recipient(
            chat_id,
            msg_ids.get(user_id),
            user_id,
            state,
            username
        )
        return

    if status == "waiting_username":
        if not is_valid_target(text):
            send(chat_id, TEXTS["invalid_user"])
            return

        state["recipient"] = text.strip()

        render_payment(
            chat_id,
            msg_ids.get(user_id),
            user_id,
            state
        )
        return
        def handle_callback(query):
    data = query.get("data", "")
    user = query.get("from", {})
    user_id = user.get("id")
    message = query.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id", user_id)
    message_id = message.get("message_id")
    first_name = user.get("first_name") or "друг"

    if message_id:
        msg_ids[user_id] = message_id

    answer_callback(query["id"])
    state = user_states.get(user_id, {})

    if data == "check_sub":
        if check_subscription(user_id):
            send(chat_id, TEXTS["sub_granted"])
            send(
                chat_id,
                TEXTS["welcome"].format(name=first_name),
                main_menu_kb(user_id)
            )
        else:
            edit(
                chat_id,
                message_id,
                TEXTS["sub_required"].format(channel=CHANNEL_ID),
                {
                    "inline_keyboard": [
                        [{
                            "text": TEXTS["btn_subscribe"],
                            "url": CHANNEL_LINK
                        }],
                        [{
                            "text": TEXTS["btn_check_sub"],
                            "callback_data": "check_sub"
                        }]
                    ]
                }
            )
        return

    if data == "accept_rules":
        db.execute(
            "UPDATE users SET accepted_rules=1 WHERE user_id=?",
            (user_id,)
        )
        db.commit()

        send(
            chat_id,
            TEXTS["welcome"].format(name=first_name),
            main_menu_kb(user_id)
        )
        return

    if data in ("main_menu", "catalog_menu"):
        user_states.pop(user_id, None)
        show_main_menu(
            chat_id, message_id, user_id, first_name
        )
        return

    if data.startswith("catalog_stars:"):
        try:
            page = int(data.split(":", 1)[1])
        except ValueError:
            page = 1

        show_catalog_stars(
            chat_id, message_id, user_id, page
        )
        return

    if data == "catalog_prem":
        show_catalog_premium(
            chat_id, message_id, user_id
        )
        return

    if data.startswith("buy:"):
        item_id = data.split(":", 1)[1]
        item = (
            CATALOG_STARS.get(item_id)
            or CATALOG_PREMIUM.get(item_id)
        )

        if not item:
            return

        state = {
            "status": "waiting_username",
            "item_id": item_id,
            "type": (
                "stars"
                if item_id in CATALOG_STARS
                else "premium"
            ),
            "amount": item["amount"],
            "price": item["price"],
            "receipt_sent": False
        }

        user_states[user_id] = state

        choose_recipient(
            chat_id,
            message_id,
            user_id,
            state,
            user.get("username")
        )
        return

    if data == "custom_stars":
        user_states[user_id] = {
            "status": "waiting_custom_amount",
            "receipt_sent": False
        }

        edit(
            chat_id,
            message_id,
            TEXTS["ask_custom_amount"].format(
                maximum=MAX_CUSTOM_STARS
            ),
            {
                "inline_keyboard": [[{
                    "text": TEXTS["btn_back_menu"],
                    "callback_data": "main_menu"
                }]]
            }
        )
        return

    if (
        data.startswith("self_user:")
        and state.get("status") == "waiting_username"
    ):
        state["recipient"] = data.split(":", 1)[1]

        render_payment(
            chat_id, message_id, user_id, state
        )
        return

    if (
        data == "enter_friend"
        and state.get("status") == "waiting_username"
    ):
        edit(
            chat_id,
            message_id,
            TEXTS["ask_friend_username"],
            {
                "inline_keyboard": [[{
                    "text": TEXTS["btn_back"],
                    "callback_data": "main_menu"
                }]]
            }
        )
        return

    if (
        data in ("pay_card", "pay_link")
        and state.get("status") == "awaiting_payment"
    ):
        if data == "pay_card":
            if not CARD_NUMBER:
                send(
                    chat_id,
                    "Оплата картой временно недоступна. "
                    "Напиши в поддержку."
                )
                return

            body = TEXTS["pay_card_text"].format(
                bank=BANK_NAME,
                name=RECIPIENT_NAME,
                card=CARD_NUMBER
            )
        else:
            if not PAYMENT_LINK:
                send(
                    chat_id,
                    "Оплата по ссылке временно недоступна. "
                    "Напиши в поддержку."
                )
                return

            body = TEXTS["pay_link_text"].format(
                link=PAYMENT_LINK
            )

        state["status"] = "waiting_receipt"
        user_states[user_id] = state

        edit(
            chat_id,
            message_id,
            body,
            {
                "inline_keyboard": [
                    [{
                        "text": TEXTS["btn_receipt"],
                        "callback_data": "send_receipt"
                    }],
                    [{
                        "text": TEXTS["btn_back"],
                        "callback_data": "main_menu"
                    }]
                ]
            }
        )
        return

    if data == "send_receipt":
        if state.get("status") != "waiting_receipt":
            answer_callback(
                query["id"],
                "Сначала выбери способ оплаты."
            )
        else:
            send(chat_id, TEXTS["send_receipt"])
        return

    if data == "repeat_last":
        row = db.execute("""
            SELECT item_type,amount,recipient,price
            FROM orders
            WHERE buyer=?
              AND status IN ('paid','delivered')
            ORDER BY date DESC,rowid DESC
            LIMIT 1
        """, (user_id,)).fetchone()

        if not row:
            send(
                chat_id,
                "У тебя ещё нет оплаченных заказов."
            )
            return

        state = {
            "status": "awaiting_payment",
            "type": row["item_type"],
            "amount": row["amount"],
            "recipient": row["recipient"],
            "price": row["price"],
            "receipt_sent": False
        }

        render_payment(
            chat_id,
            message_id,
            user_id,
            state,
            prefix="🔁 Повторяем заказ!\n\n"
        )
        return

    if data == "profile":
        user_states.pop(user_id, None)
        show_profile(chat_id, message_id, user_id)
        return

    if data == "my_orders":
        show_orders(chat_id, message_id, user_id)
        return

    if data == "enter_promo":
        user_states[user_id] = {
            "status": "user_enter_promo"
        }

        edit(
            chat_id,
            message_id,
            TEXTS["ask_promo"],
            {
                "inline_keyboard": [[{
                    "text": TEXTS["btn_back"],
                    "callback_data": "profile"
                }]]
            }
        )
        return

    if data == "rules":
        edit(
            chat_id,
            message_id,
            TEXTS["rules_text"],
            {
                "inline_keyboard": [[{
                    "text": TEXTS["btn_back_menu"],
                    "callback_data": "main_menu"
                }]]
            }
        )
        return

    if data == "reviews_menu":
        edit(
            chat_id,
            message_id,
            TEXTS["reviews_menu_title"],
            {
                "inline_keyboard": [
                    [{
                        "text": TEXTS["btn_read_reviews"],
                        "callback_data": "read_reviews:1"
                    }],
                    [{
                        "text": TEXTS["btn_read_channel_reviews"],
                        "url": REVIEWS_CHANNEL_LINK
                    }],
                    [{
                        "text": TEXTS["btn_write_review"],
                        "callback_data": "choose_review_type"
                    }],
                    [{
                        "text": TEXTS["btn_back_menu"],
                        "callback_data": "main_menu"
                    }]
                ]
            }
        )
        return

    if data.startswith("read_reviews:"):
        page = max(1, int(data.split(":")[1]))
        limit = 5

        total = db.execute(
            "SELECT COUNT(*) FROM reviews"
        ).fetchone()[0]

        pages = max(1, (total + limit - 1) // limit)
        page = min(page, pages)

        rows = db.execute("""
            SELECT username,text,date
            FROM reviews
            ORDER BY date DESC,id DESC
            LIMIT ? OFFSET ?
        """, (limit, (page - 1) * limit)).fetchall()

        if not rows:
            body = TEXTS["no_reviews"]
        else:
            reviews_text = "".join(
                f"👤 {r['username']} "
                f"({(r['date'] or '')[:10]}):\n"
                f"{r['text']}\n\n---\n"
                for r in rows
            )

            body = TEXTS["reviews_list"].format(
                page=page,
                total=pages,
                reviews_text=reviews_text
            )

        nav = []

        if page > 1:
            nav.append({
                "text": TEXTS["btn_prev"],
                "callback_data": f"read_reviews:{page-1}"
            })

        if page < pages:
            nav.append({
                "text": TEXTS["btn_next"],
                "callback_data": f"read_reviews:{page+1}"
            })

        kb = {"inline_keyboard": []}

        if nav:
            kb["inline_keyboard"].append(nav)

        kb["inline_keyboard"] += [
            [{
                "text": TEXTS["btn_read_channel_reviews"],
                "url": REVIEWS_CHANNEL_LINK
            }],
            [{
                "text": TEXTS["btn_write_review"],
                "callback_data": "choose_review_type"
            }],
            [{
                "text": TEXTS["btn_back"],
                "callback_data": "reviews_menu"
            }]
        ]

        edit(chat_id, message_id, body, kb)
        return

    if data == "choose_review_type":
        if (
            not has_purchases(user_id)
            or has_left_review(user_id)
        ):
            send(
                chat_id,
                TEXTS["review_only_after_purchase"]
            )
            return

        edit(
            chat_id,
            message_id,
            TEXTS["choose_review_type"],
            {
                "inline_keyboard": [
                    [{
                        "text": TEXTS["btn_public_review"],
                        "callback_data": "write_public"
                    }],
                    [{
                        "text": TEXTS["btn_anon_review"],
                        "callback_data": "write_anon"
                    }],
                    [{
                        "text": TEXTS["btn_back"],
                        "callback_data": "reviews_menu"
                    }]
                ]
            }
        )
        return

    if data in ("write_public", "write_anon"):
        if (
            not has_purchases(user_id)
            or has_left_review(user_id)
        ):
            send(
                chat_id,
                TEXTS["review_only_after_purchase"]
            )
            return

        user_states[user_id] = {
            "status": "waiting_review",
            "is_anon": int(data == "write_anon")
        }

        edit(
            chat_id,
            message_id,
            TEXTS["ask_review"],
            {
                "inline_keyboard": [[{
                    "text": TEXTS["btn_back"],
                    "callback_data": "reviews_menu"
                }]]
            }
        )
        return

    if data == "support_menu":
        support = SUPPORT_USERNAME.lstrip("@")

        edit(
            chat_id,
            message_id,
            TEXTS["support_title"],
            {
                "inline_keyboard": [
                    [{
                        "text": TEXTS["btn_faq"],
                        "callback_data": "faq"
                    }],
                    [{
                        "text": TEXTS["btn_support_chat"],
                        "url": f"https://t.me/{support}"
                    }],
                    [{
                        "text": TEXTS["btn_back_menu"],
                        "callback_data": "main_menu"
                    }]
                ]
            }
        )
        return

    if data == "faq":
        edit(
            chat_id,
            message_id,
            TEXTS["faq_text"],
            {
                "inline_keyboard": [
                    [{
                        "text": TEXTS["btn_support_chat"],
                        "url": (
                            "https://t.me/"
                            f"{SUPPORT_USERNAME.lstrip('@')}"
                        )
                    }],
                    [{
                        "text": TEXTS["btn_back"],
                        "callback_data": "support_menu"
                    }]
                ]
            }
        )
        return

    # Административные действия — только для администраторов.
    admin_actions = (
        "admin_approve:",
        "admin_reject:",
        "confirm:",
        "reject:",
        "delivered:",
        "delay:"
    )

    if data.startswith(admin_actions) and not is_admin(user_id):
        answer_callback(query["id"], "Нет доступа.")
        return

    if data.startswith("admin_approve:"):
        order_id = data.split(":", 1)[1]

        with transaction():
            cur = db.execute("""
                UPDATE orders
                SET status='admin_checked'
                WHERE id=? AND status='waiting_check'
            """, (order_id,))

        if cur.rowcount != 1:
            answer_callback(
                query["id"],
                "Заказ уже обработан."
            )
            return

        order = db.execute(
            "SELECT * FROM orders WHERE id=?",
            (order_id,)
        ).fetchone()

        if order:
            keyboard = {
                "inline_keyboard": [
                    [{
                        "text": (
                            "✅ Подтвердить оплату "
                            "и подготовить выдачу"
                        ),
                        "callback_data": f"confirm:{order_id}"
                    }],
                    [{
                        "text": "❌ Отклонить",
                        "callback_data": f"reject:{order_id}"
                    }]
                ]
            }

            send(
                OWNER_ID,
                f"👑 Администратор проверил чек.\n"
                f"Заказ: {order_id}\n"
                f"Покупатель ID: {order['buyer']}\n"
                f"Получатель: {order['recipient']}"
            )

            if order["receipt_photo"]:
                try:
                    tg("sendPhoto", {
                        "chat_id": OWNER_ID,
                        "photo": order["receipt_photo"],
                        "caption": "Чек проверен администратором",
                        "reply_markup": keyboard
                    })
                except Exception as exc:
                    log.warning(
                        "Не удалось переслать чек владельцу: %s",
                        exc
                    )

        return

    if data.startswith("admin_reject:"):
        order_id = data.split(":", 1)[1]

        buyer = reject_order(
            order_id,
            ("waiting_check", "admin_checked")
        )

        if buyer:
            send(
                buyer,
                TEXTS["receipt_rejected"].format(
                    support=SUPPORT_USERNAME
                )
            )

            try:
                tg("editMessageCaption", {
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "caption": (
                        f"❌ Чек заказа {order_id} отклонён."
                    )
                })
            except Exception:
                pass
        else:
            answer_callback(
                query["id"],
                "Заказ уже обработан."
            )

        return

    if data.startswith("confirm:"):
        order_id = data.split(":", 1)[1]
        result = approve_payment(order_id)

        if not result:
            answer_callback(
                query["id"],
                "Заказ уже обработан."
            )
            return

        order, loyalty = result

        amount = order["amount"]
        recipient = order["recipient"]
        item_type = order["item_type"]
        buyer_id = order["buyer"]

        if item_type == "stars":
            link = (
                "https://fragment.com/stars/buy?"
                f"recipient={recipient.lstrip('@')}"
                f"&quantity={amount}"
            )

            details = (
                f"🌟 Количество: {amount} ⭐\n"
                f"Ссылка для выдачи: {link}"
            )

            action = [[{
                "text": "🛒 Купить на Fragment",
                "url": link
            }]]
        else:
            details = (
                f"💎 Premium: {amount} мес.\n"
                f"Выдай подписку вручную."
            )
            action = []

        action += [
            [{
                "text": "⏳ Задержка (уведомить клиента)",
                "callback_data": f"delay:{buyer_id}"
            }],
            [{
                "text": "✅ Отметить как выданное",
                "callback_data": f"delivered:{order_id}"
            }]
        ]

        caption = (
            f"✅ Оплата подтверждена. Заказ {order_id}\n"
            f"Покупатель ID: {buyer_id}\n"
            f"Получатель: {recipient}\n{details}"
        )

        try:
            tg("editMessageCaption", {
                "chat_id": chat_id,
                "message_id": message_id,
                "caption": caption,
                "reply_markup": {
                    "inline_keyboard": action
                }
            })
        except Exception as exc:
            log.warning(
                "Не удалось обновить карточку заказа: %s",
                exc
            )

        send(
            buyer_id,
            TEXTS["order_completed_ask_review"],
            {
                "inline_keyboard": [[{
                    "text": "✍️ Оставить отзыв",
                    "callback_data": "choose_review_type"
                }]]
            }
        )

        if loyalty:
            send(
                buyer_id,
                TEXTS["discount_loyalty"]
            )

        return

    if data.startswith("delivered:"):
        order_id = data.split(":", 1)[1]

        with transaction():
            cur = db.execute("""
                UPDATE orders
                SET status='delivered',receipt_photo=NULL
                WHERE id=? AND status='paid'
            """, (order_id,))

        if cur.rowcount == 1:
            try:
                tg("editMessageCaption", {
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "caption": (
                        f"🎉 Заказ {order_id} отмечен как выданный. "
                        f"Фото чека удалено из БД."
                    )
                })
            except Exception:
                pass

            order = db.execute(
                "SELECT buyer FROM orders WHERE id=?",
                (order_id,)
            ).fetchone()

            if order:
                send(
                    order["buyer"],
                    "🎉 Твой заказ выдан! Спасибо за покупку."
                )
        else:
            answer_callback(
                query["id"],
                "Заказ ещё не оплачен или уже выдан."
            )

        return

    if data.startswith("reject:"):
        order_id = data.split(":", 1)[1]
        buyer = reject_order(order_id, ("admin_checked",))

        if buyer:
            send(
                buyer,
                TEXTS["receipt_rejected"].format(
                    support=SUPPORT_USERNAME
                )
            )

            try:
                tg("editMessageCaption", {
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "caption": f"❌ Заказ {order_id} отклонён."
                })
            except Exception:
                pass
        else:
            answer_callback(
                query["id"],
                "Нельзя отклонить заказ в текущем статусе."
            )

        return

    if data.startswith("delay:"):
        try:
            buyer = int(data.split(":", 1)[1])
            send(buyer, TEXTS["delay_msg"])
            answer_callback(
                query["id"],
                "Уведомление отправлено."
            )
        except Exception as exc:
            answer_callback(
                query["id"],
                "Не удалось отправить уведомление."
            )
            log.warning("delay: %s", exc)

        return

    # Панель владельца.
    if user_id == OWNER_ID and OWNER_ID:
        if data == "owner_menu":
            user_states.pop(user_id, None)
            edit(
                chat_id,
                message_id,
                "👑 Панель владельца",
                owner_keyboard()
            )
            return

        if data == "owner_errors":
            edit(
                chat_id,
                message_id,
                TEXTS["errors_info_text"].format(
                    group_link=ERROR_GROUP_LINK or "не настроена"
                ),
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ В панель",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

        if data == "owner_stats":
            today = time.strftime("%Y-%m-%d")

            row = db.execute("""
                SELECT COALESCE(SUM(price),0),COUNT(*)
                FROM orders
                WHERE status IN ('paid','delivered')
                  AND date LIKE ?
            """, (today + "%",)).fetchone()

            users = db.execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0]

            edit(
                chat_id,
                message_id,
                TEXTS["owner_stats"].format(
                    turnover=row[0],
                    orders_count=row[1],
                    users_count=users
                ),
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Назад",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

        if data == "owner_logs":
            rows = db.execute("""
                SELECT buyer_username,item_type,amount,price
                FROM orders
                WHERE status IN ('paid','delivered')
                ORDER BY date DESC,rowid DESC
                LIMIT 10
            """).fetchall()

            logs = "".join(
                f"@{r['buyer_username'] or '—'} купил "
                f"{r['amount']} "
                f"{'⭐' if r['item_type']=='stars' else 'мес. Premium'} "
                f"за {r['price']} ₽\n"
                for r in rows
            ) or "Покупок пока нет."

            edit(
                chat_id,
                message_id,
                TEXTS["owner_logs"].format(logs=logs),
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Назад",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

        if data == "owner_broadcast":
            user_states[user_id] = {
                "status": "owner_broadcast"
            }

            edit(
                chat_id,
                message_id,
                TEXTS["owner_broadcast"],
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Отмена",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

        if data == "owner_give_discount":
            user_states[user_id] = {
                "status": "owner_give_discount"
            }

            edit(
                chat_id,
                message_id,
                TEXTS["ask_discount_user"],
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Отмена",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

        if data == "owner_reset":
            user_states[user_id] = {
                "status": "owner_reset_user"
            }

            edit(
                chat_id,
                message_id,
                TEXTS["owner_reset_prompt"],
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Отмена",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

        if data == "owner_new_promo":
            user_states[user_id] = {
                "status": "owner_create_promo"
            }

            edit(
                chat_id,
                message_id,
                "Введи новый промокод:",
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Отмена",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

        if data == "owner_admins":
            rows = db.execute("""
                SELECT a.user_id,u.username,u.first_name
                FROM admins a
                LEFT JOIN users u USING(user_id)
            """).fetchall()

            body = "\n".join(
                f"ID: `{r['user_id']}` | "
                f"@{r['username'] or 'нет'} | "
                f"{r['first_name'] or 'Без имени'}"
                for r in rows
            ) or "Список пуст."

            edit(
                chat_id,
                message_id,
                TEXTS["owner_admins_title"].format(
                    admins_text=body
                ),
                {
                    "inline_keyboard": [
                        [{
                            "text": TEXTS["btn_add_admin"],
                            "callback_data": "owner_add_admin"
                        }],
                        [{
                            "text": "⬅️ В панель",
                            "callback_data": "owner_menu"
                        }]
                    ]
                }
            )
            return

        if data == "owner_add_admin":
            user_states[user_id] = {
                "status": "owner_add_admin"
            }

            edit(
                chat_id,
                message_id,
                TEXTS["ask_admin_id"],
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Отмена",
                        "callback_data": "owner_admins"
                    }]]
                }
            )
            return

        if data.startswith("owner_users:"):
            page = max(1, int(data.split(":")[1]))
            limit = 10

            total = db.execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0]

            pages = max(1, (total + limit - 1) // limit)
            page = min(page, pages)

            rows = db.execute("""
                SELECT user_id,username,first_name,purchases,total_spent
                FROM users
                ORDER BY user_id
                LIMIT ? OFFSET ?
            """, (limit, (page - 1) * limit)).fetchall()

            body = "".join(
                f"ID: `{r['user_id']}` | "
                f"@{r['username'] or 'нет'}\n"
                f"👤 {r['first_name'] or 'Без имени'} | "
                f"Покупок: {r['purchases']} | "
                f"Потрачено: {r['total_spent']} ₽\n\n"
                for r in rows
            ) or "Пользователей нет."

            nav = []

            if page > 1:
                nav.append({
                    "text": TEXTS["btn_prev"],
                    "callback_data": f"owner_users:{page-1}"
                })

            if page < pages:
                nav.append({
                    "text": TEXTS["btn_next"],
                    "callback_data": f"owner_users:{page+1}"
                })

            kb = {"inline_keyboard": []}

            if nav:
                kb["inline_keyboard"].append(nav)

            kb["inline_keyboard"].append([{
                "text": "⬅️ В панель",
                "callback_data": "owner_menu"
            }])

            edit(
                chat_id,
                message_id,
                TEXTS["owner_users_title"].format(
                    page=page,
                    total=pages,
                    users_text=body
                ),
                kb
            )
            return

        if data.startswith("owner_reviews:"):
            page = max(1, int(data.split(":")[1]))
            limit = 5

            total = db.execute(
                "SELECT COUNT(*) FROM reviews"
            ).fetchone()[0]

            pages = max(1, (total + limit - 1) // limit)
            page = min(page, pages)

            rows = db.execute("""
                SELECT id,username,text,date
                FROM reviews
                ORDER BY date DESC,id DESC
                LIMIT ? OFFSET ?
            """, (limit, (page - 1) * limit)).fetchall()

            body = "".join(
                f"🆔 {r['id']} | {r['username']} "
                f"({(r['date'] or '')[:10]}):\n"
                f"{r['text']}\n\n---\n"
                for r in rows
            ) or "Отзывов нет."

            buttons = [
                [{
                    "text": f"🗑 Удалить отзыв #{r['id']}",
                    "callback_data": f"del_review:{r['id']}"
                }]
                for r in rows
            ]

            nav = []

            if page > 1:
                nav.append({
                    "text": TEXTS["btn_prev"],
                    "callback_data": f"owner_reviews:{page-1}"
                })

            if page < pages:
                nav.append({
                    "text": TEXTS["btn_next"],
                    "callback_data": f"owner_reviews:{page+1}"
                })

            if nav:
                buttons.append(nav)

            buttons += [
                [{
                    "text": TEXTS["btn_clear_reviews"],
                    "callback_data": "clear_reviews_confirm"
                }],
                [{
                    "text": "⬅️ В панель",
                    "callback_data": "owner_menu"
                }]
            ]

            edit(
                chat_id,
                message_id,
                TEXTS["owner_reviews_title"].format(
                    page=page,
                    total=pages,
                    reviews_text=body
                ),
                {"inline_keyboard": buttons}
            )
            return

        if data.startswith("del_review:"):
            db.execute(
                "DELETE FROM reviews WHERE id=?",
                (int(data.split(":")[1]),)
            )
            db.commit()

            answer_callback(
                query["id"],
                TEXTS["review_deleted"]
            )

            edit(
                chat_id,
                message_id,
                "Отзыв удалён.",
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ К отзывам",
                        "callback_data": "owner_reviews:1"
                    }]]
                }
            )
            return

        if data == "clear_reviews_confirm":
            edit(
                chat_id,
                message_id,
                TEXTS["confirm_clear_reviews"],
                {
                    "inline_keyboard": [
                        [{
                            "text": TEXTS["btn_yes_clear"],
                            "callback_data": "do_clear_reviews"
                        }],
                        [{
                            "text": TEXTS["btn_no_clear"],
                            "callback_data": "owner_reviews:1"
                        }]
                    ]
                }
            )
            return

        if data == "do_clear_reviews":
            db.execute("DELETE FROM reviews")
            db.commit()

            edit(
                chat_id,
                message_id,
                TEXTS["reviews_cleared"],
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ В панель",
                        "callback_data": "owner_menu"
                    }]]
                }
            )
            return

    # Панель администратора.
    if is_admin(user_id):
        if data == "admin_menu":
            edit(
                chat_id,
                message_id,
                "⚙️ Панель администратора",
                admin_keyboard()
            )
            return

        if data == "admin_errors":
            edit(
                chat_id,
                message_id,
                TEXTS["errors_info_text"].format(
                    group_link=ERROR_GROUP_LINK or "не настроена"
                ),
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Назад",
                        "callback_data": "admin_menu"
                    }]]
                }
            )
            return

        if data == "admin_stats":
            today = time.strftime("%Y-%m-%d")

            row = db.execute("""
                SELECT COALESCE(SUM(price),0),COUNT(*)
                FROM orders
                WHERE status IN ('paid','delivered')
                  AND date LIKE ?
            """, (today + "%",)).fetchone()

            edit(
                chat_id,
                message_id,
                TEXTS["admin_stats"].format(
                    turnover=row[0],
                    orders_count=row[1]
                ),
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Назад",
                        "callback_data": "admin_menu"
                    }]]
                }
            )
            return

        if data == "admin_new_orders":
            rows = db.execute("""
                SELECT id,buyer_username,item_type,amount,price,recipient
                FROM orders
                WHERE status='paid'
                ORDER BY date ASC,rowid ASC
            """).fetchall()

            body = "".join(
                f"🆔 {r['id']}\n"
                f"👤 @{r['buyer_username'] or '—'}\n"
                f"🎯 {r['recipient']}\n"
                f"🎁 {r['amount']} "
                f"{'⭐' if r['item_type']=='stars' else 'мес. Premium'}"
                f" | 💵 {r['price']} ₽\n\n"
                for r in rows
            ) or "Заказов для выдачи нет."

            edit(
                chat_id,
                message_id,
                TEXTS["admin_new_orders"].format(
                    orders_text=body
                ),
                {
                    "inline_keyboard": [[{
                        "text": "⬅️ Назад",
                        "callback_data": "admin_menu"
                    }]]
                }
            )
            return


def report_error(exc):
    trace = traceback.format_exc()

    log.error(
        "Ошибка обработки: %s\n%s",
        exc,
        trace
    )

    target = ERROR_GROUP_ID or (
        OWNER_ID if OWNER_ID else None
    )

    if target:
        send_plain(
            target,
            "⚠️ ОШИБКА В БОТЕ\n\n" + trace[-3000:]
        )


def main():
    if (
        not TOKEN
        or TOKEN == "ВСТАВЬ_НОВЫЙ_ТОКЕН_БОТА"
    ):
        raise SystemExit(
            "Вставь новый токен бота в настройку TOKEN."
        )

    if not OWNER_ID:
        raise SystemExit(
            "Укажи Telegram ID владельца в настройке OWNER_ID."
        )

    try:
        me = tg("getMe")
        log.info(
            "Бот запущен: @%s",
            me.get("username")
        )
    except Exception as exc:
        raise SystemExit(
            f"Не удалось запустить бота: {exc}"
        )

    offset = None

    while True:
        try:
            params = {
                "timeout": 25,
                "allowed_updates": [
                    "message",
                    "callback_query"
                ]
            }

            if offset is not None:
                params["offset"] = offset

            updates = tg("getUpdates", params)

            for update in updates:
                offset = update["update_id"] + 1

                try:
                    if "message" in update:
                        handle_message(update["message"])

                    elif "callback_query" in update:
                        handle_callback(
                            update["callback_query"]
                        )

                except Exception as exc:
                    report_error(exc)

                    user_id = (
                        update.get("message", {})
                        .get("from", {})
                        .get("id")
                        or update.get("callback_query", {})
                        .get("from", {})
                        .get("id")
                    )

                    if user_id:
                        send(
                            user_id,
                            TEXTS["error_restarted"]
                        )

        except KeyboardInterrupt:
            log.info("Остановка по Ctrl+C")
            break

        except Exception as exc:
            log.exception(
                "Ошибка long polling: %s",
                exc
            )
            time.sleep(3)


if __name__ == "__main__":
    main()
