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
TOKEN = "9219587274:AAF3fHOPWSui4tFxjmdmuetgTFrdidzZXwI"
OWNER_ID = 8930073392

CARD_NUMBER = "2202208901932930"
BANK_NAME = "Сбер"
RECIPIENT_NAME = "Александр Т."
SUPPORT_USERNAME = "@tvorkov"
CHANNEL_LINK = "https://t.me/piaterockastars" 
CHANNEL_ID = "@PIATEROCKASTARS"

API = f"https://api.telegram.org/bot{TOKEN}/"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "shop.db")
BOT_USERNAME = "patarockastars_bot"

promo_attempts = {}
user_states = {}
msg_ids = {}

# =========================
# КАТАЛОГ
# =========================
CATALOG_STARS = {
    "50":    {"id": "50",    "amount": 50,    "price": 77},
    "75":    {"id": "75",    "amount": 75,    "price": 115},
    "100":   {"id": "100",   "amount": 100,   "price": 150},
    "150":   {"id": "150",   "amount": 150,   "price": 230},
    "250":   {"id": "250",   "amount": 250,   "price": 368},
    "350":   {"id": "350",   "amount": 350,   "price": 510},
    "500":   {"id": "500",   "amount": 500,   "price": 725},
    "750":   {"id": "750",   "amount": 750,   "price": 1100},
    "1000":  {"id": "1000",  "amount": 1000,  "price": 1440},
    "1500":  {"id": "1500",  "amount": 1500,  "price": 2160},
    "2500":  {"id": "2500",  "amount": 2500,  "price": 3600},
    "5000":  {"id": "5000",  "amount": 5000,  "price": 7200},
    "10000": {"id": "10000", "amount": 10000, "price": 14350},
}

CATALOG_PREMIUM = {
    "prem3": {"id": "prem3", "amount": 3,  "price": 1200},
    "prem12":{"id": "prem12","amount": 12, "price": 3300},
}

def calc_price(stars):
    if stars < 100: return round(stars * 1.54)
    elif stars < 500: return round(stars * 1.48)
    elif stars < 1000: return round(stars * 1.46)
    else: return round(stars * 1.44)

TEXTS = {
    "ru": {
        "welcome": "🎄 **С наступающим Новым Годом!** 🎅\n\n❄️ Добро пожаловать в **Пятёрочка Stars**! ⛄\nВыбери, что хочешь купить:",
        "btn_catalog": "🛒 Выбрать товар", "btn_custom": "⭐ Свое кол-во звезд", "btn_repeat": "🔁 Повторить заказ",
        "btn_profile": "👤 Мой профиль", "btn_my_orders": "🧾 Мои заказы", "btn_reviews": "⭐ Отзывы", "btn_rules": "📜 Правила",
        "btn_support": "🆘 Поддержка", "btn_lang": "🌐 Язык / Language", "btn_back": "⬅️ Назад", "btn_back_menu": "⬅️ Назад в меню",
        "btn_receipt": "📸 Я оплатил, отправить чек", "btn_subscribe": "📢 Подписаться на канал", "btn_check_sub": "✅ Я подписался",
        
        "cat_choice": "🎁 **Выбери категорию товара:**",
        "btn_stars_cat": "⭐ Звезды (Stars)",
        "btn_prem_cat": "💎 Telegram Premium",
        
        "stars_title": "🎄 **Пятёрочка Stars** 🎅\n\n🌟 Выбери пакет звезд:",
        "prem_title": "🎄 **Пятёрочка Stars** 🎅\n\n💎 Выбери подписку Premium:",
        
        "ask_custom_amount": "🔢 Напиши, сколько звезд ты хочешь купить?\n\n(Минимум 50 штук. Цена от 1.54₽ до 1.44₽ за штуку) ❄️",
        "invalid_amount": "⚠️ Введи число 50 или больше. Без букв и пробелов.",
        "choose_recipient": "🎅 Отлично! Кому отправим звезды?\n\nВыбери вариант на кнопках ниже:",
        "btn_send_me": "👤 Отправить себе", "btn_send_friend": "👥 Отправить другу",
        "ask_friend_username": "👥 Введи юзернейм друга (например, @username) или его числовой ID:",
        "invalid_user": "⚠️ Неверный формат! Введи @username или числовой ID.",
        "pay_stars": "🎁 Получатель: {recipient}\n🌟 Товар: {amount} ⭐\n💰 Скидка: {discount}%\n💵 Итого: {final_price} ₽\n\n💳 Реквизиты:\nБанк: {bank}\nПолучатель: {name}\nКарта: {card}\n\nПосле перевода нажми кнопку ниже. ⛄",
        "pay_prem": "🎁 Получатель: {recipient}\n💎 Товар: Telegram Premium ({months} мес.)\n💰 Скидка: {discount}%\n💵 Итого: {final_price} ₽\n\n💳 Реквизиты:\nБанк: {bank}\nПолучатель: {name}\nКарта: {card}\n\nПосле перевода нажми кнопку ниже. ⛄",
        "send_receipt": "📸 Отправь сюда фото (скриншот) чека.",
        "receipt_ok": "✅ Чек отправлен на проверку!\n\n⏳ Заказ в обработке. Пожалуйста, ожидайте до 15 минут. 🎄",
        "receipt_rejected": "❌ Администратор не смог подтвердить оплату.\n\nПожалуйста, отправьте скриншот чека повторно или обратитесь в поддержку: " + SUPPORT_USERNAME,
        "only_photo": "⚠️ Пожалуйста, отправь именно фото (скриншот), а не видео или файл.",
        "already_sent": "⚠️ Ты уже отправил чек! Ожидай проверки.",
        "choose_lang": "🌐 Выбери язык / Choose language:", "lang_set": "🇷🇺 Язык установлен: Русский",
        "sub_granted": "🎉 Спасибо за подписку! Тебе начислена скидка 1% на следующую покупку.", "sub_already": "😊 Ты уже подписан и скидка уже активна!",
        "discount_loyalty": "🎁 За каждую 3-ю покупку тебе начислено 5% скидки!",
        "profile_text": "👤 Твой профиль\n\n🌟 Куплено звезд: {stars}\n💵 Потрачено рублей: {rub}\n🛍 Всего покупок: {purchases}\n\n🎟 Статус промокода: {promo_status}\n\n🔗 **Реферальная система:**\n👥 Твои рефералы: {refs} чел.\n⭐ Баланс реф. звезд: {ref_stars} / 43\n\nТвоя ссылка:\n`https://t.me/{bot_name}?start=ref_{user_id}`",
        "promo_active": "✅ Активен (+3% на 1 покупку)", "promo_inactive": "❌ Не активирован",
        "ask_promo": "🎟 Напиши промокод в чат:", "promo_invalid": "❌ Такого промокода нет или он уже использован.",
        "promo_success": "✅ Промокод применен! Скидка 3% сгорит после следующей покупки.",
        "promo_limit": "⚠️ Слишком много попыток ввода промокода. Попробуй позже.",
        "orders_history": "🧾 Твои заказы:\n\n{orders_text}", "orders_empty": "У тебя пока нет заказов.",
        "order_item": "🎁 {item_name} на {recipient}\n💰 {price} ₽ | Статус: {status}\n\n",
        "status_waiting": "⏳ На проверке", "status_paid": "✅ Выполнен", "status_rejected": "❌ Отклонен",
        "ref_new_user": "🎉 Ты пришел по приглашению! Твой друг получит +0.5 ⭐, как только ты подпишешься на канал.",
        "ref_reward": "🎁 Твой друг подписался на канал! Тебе начислено +0.5 ⭐ к реферальному балансу.",
        "ref_goal_reached": "🎉 Поздравляем! Ты накопил 43 реферальные звезды. Они зачислены в твой профиль!",
        "check_sub_ref": "⚠️ Чтобы твой друг получил бонус, подпишись на канал и нажми кнопку ниже:",
        "rules_text": "📜 **Правила магазина**\n\n1. **Честность:** Работаем честно, не берем деньги за то, что не выдадим.\n2. **Ночные задержки:** С 02:00 до 08:00 МСК возможны задержки (админ спит).\n3. **Бета-тест:** Бот в стадии бета-тестирования.\n4. **Возврат:** В крайних случаях (сбой) админ вернет деньги в полном объеме.\n5. **Ошибки в реквизитах:** Если вы перевели деньги на другой счет или указали неверный юзернейм — за это ответственности мы не несем. Если вы поняли, что ошиблись с юзернеймом, как можно скорее напишите в поддержку, пока заказ не выдан!\n\nСпасибо, что выбираете нас! 🎄🎅",
        "ask_review": "✍️ Напиши свой отзыв (максимум 100 символов).", 
        "review_thanks": "🙏 Спасибо за твой отзыв! Нам очень важно твое мнение. Будем ждать тебя снова! 🎄",
        "review_too_long": "⚠️ Отзыв слишком длинный! Пожалуйста, напиши не более 100 символов.",
        "review_only_after_purchase": "⚠️ Оставлять отзывы могут только те, кто уже совершил покупку. И только 1 раз!",
        "reviews_menu_title": "⭐ **Раздел отзывов**\n\nЗдесь ты можешь прочитать отзывы других покупателей или оставить свой.",
        "btn_read_reviews": "📖 Читать отзывы", "btn_write_review": "✍️ Написать отзыв", "no_reviews": "Пока нет отзывов. Стань первым! 😉",
        "reviews_list": "⭐ **Отзывы (Стр. {page}/{total}):**\n\n{reviews_text}",
        "order_completed_ask_review": "🎉 **Твой заказ выполнен!**\nСпасибо за покупку в Пятёрочка Stars!\n\nПожалуйста, оставь отзыв о нашем сервисе. Нам важно твое мнение! 👇",
        "btn_anon_review": "🕵️ Анонимный отзыв", "btn_public_review": "👤 Публичный отзыв", "choose_review_type": "Как ты хочешь оставить отзыв?",
        "error_restarted": "⚠️ Произошла небольшая ошибка. Я всё исправил и вернул тебя в меню!",
        "btn_faq": "❓ Частые вопросы (FAQ)", "btn_support_chat": "💬 Написать в поддержку",
        "support_title": "🆘 **Поддержка**\n\nПеред тем как писать нам, пожалуйста, ознакомься с частыми вопросами. Возможно, там уже есть ответ!",
        "faq_text": "❓ **Часто задаваемые вопросы**\n\n**1. Сколько ждать выдачи?**\nОбычно до 15 минут. Ночью (с 02:00 до 08:00 МСК) заказы могут выдаваться дольше, так как администратор спит.\n\n**2. Что делать, если я ошибся с юзернеймом?**\nСразу пиши в поддержку! Если заказ еще не выдан, мы сможем отменить его или изменить получателя.\n\n**3. Бот не принимает чек. Почему?**\nУбедись, что ты отправляешь именно фото (скриншот), а не текст или файл. Также проверь, что сумма перевода совпадает с той, что указана в заказе.\n\n**4. Как работают скидки?**\nУ нас есть скидка 5% на каждую 3-ю покупку, 1% за подписку на канал и промокоды на 3% (действуют на 1 покупку).\n\n**5. Как получить звезды бесплатно?**\nПриглашай друзей по реферальной ссылке из профиля! За каждого друга ты получаешь 0.5 звезды. Когда накопится 43, они зачислятся на твой счет.\n\n**6. Я оплатил, но заказ отменили.**\nТакое бывает в крайних случаях (сбой системы). Напиши в поддержку, мы вернем деньги в полном объеме.\n\nЕсли ответа нет, жми кнопку ниже 👇",
        
        "owner_panel": "👑 **Панель Владельца**\n\nВыбери действие:",
        "owner_hello": "👑 **Привет, {name}!**\n\n👤 Юзернейм: @{username}\n🛡 Статус: Владелец\n\n☕️ Предлагаю выпить газявой и похрустеть кириками, пока я считаю статистику!",
        "owner_stats": "📊 Оборот за сегодня: **{turnover} ₽**\n🛍 Заказов сегодня: {orders_count}\n👥 Всего пользователей в боте: {users_count}",
        "owner_logs": "🧾 **Последние 10 покупок:**\n\n{logs}",
        "owner_broadcast": "📢 Напиши текст для рассылки:",
        "owner_broadcast_ok": "✅ Рассылка запущена! Сообщение получат {count} чел.",
        "owner_reset_user": "🔄 Сбросить статистику пользователя",
        "owner_reset_prompt": "Введи @username или ID пользователя, чью статистику нужно обнулить:",
        "owner_reset_done": "✅ Статистика пользователя {user} успешно обнулена.",
        "owner_reset_fail": "❌ Пользователь не найден в базе.",
        "owner_reviews_title": "⭐ **Управление отзывами**\nВсего отзывов: {count}",
        "btn_clear_reviews": "🗑 Удалить все отзывы",
        "confirm_clear_reviews": "⚠️ **Вы уверены, что хотите удалить все отзывы?** Это действие необратимо.",
        "btn_yes_clear": "✅ Да, удалить все",
        "btn_no_clear": "❌ Отмена",
        "reviews_cleared": "✅ Все отзывы успешно удалены!",
        "owner_users_title": "👥 **Пользователи (Стр. {page}/{total}):**\n\n{users_text}",
        "btn_users_list": "👥 Список пользователей",
        "btn_reviews_admin": "⭐ Управление отзывами",
        
        "btn_admins_list": "🛡 Управление админами",
        "owner_admins_title": "🛡 **Список админов:**\n\n{admins_text}",
        "btn_add_admin": "➕ Добавить админа (по ID)",
        "ask_admin_id": "Введи ID пользователя, которого хочешь назначить админом:",
        "admin_added": "✅ Пользователь {user} теперь админ!",
        "admin_not_found": "❌ Пользователь не найден в базе (он должен сначала зайти в бота).",
        
        "admin_panel": "⚙️ **Панель Админа**\n\nВыбери действие:",
        "admin_hello": "⚙️ **Привет, админ {name}!**\n\n👤 Юзернейм: @{username}\n🛡 Статус: Админ\n\n☕️ Предлагаю выпить газявой и похрустеть кириками!",
        "admin_stats": "📊 Оборот за сегодня: **{turnover} ₽**\n🛍 Заказов сегодня: {orders_count}",
        "admin_new_orders": "🆕 **Новые заказы (ожидают проверки):**\n\n{orders_text}",
    },
    "en": {
        "welcome": "🎄 **Happy New Year!** 🎅\n\n❄️ Welcome to **Pyaterochka Stars**! ⛄\nChoose what you want to buy:",
        "btn_catalog": "🛒 Choose Product", "btn_custom": "⭐ Custom amount of stars", "btn_repeat": "🔁 Repeat order",
        "btn_profile": "👤 My Profile", "btn_my_orders": "🧾 My Orders", "btn_reviews": "⭐ Reviews", "btn_rules": "📜 Store Rules",
        "btn_support": "🆘 Support", "btn_lang": "🌐 Язык / Language", "btn_back": "⬅️ Back", "btn_back_menu": "⬅️ Back to menu",
        "btn_receipt": "📸 I paid, send receipt", "btn_subscribe": "📢 Subscribe to channel", "btn_check_sub": "✅ I subscribed",
        
        "cat_choice": "🎁 **Choose product category:**",
        "btn_stars_cat": "⭐ Stars",
        "btn_prem_cat": "💎 Telegram Premium",
        
        "stars_title": "🎄 **Pyaterochka Stars** 🎅\n\n🌟 Choose star pack:",
        "prem_title": "🎄 **Pyaterochka Stars** 🎅\n\n💎 Choose Premium subscription:",
        
        "ask_custom_amount": "🔢 How many stars do you want to buy?\n\n(Min 50. Price from 1.54₽ to 1.44₽ per star) ❄️",
        "invalid_amount": "⚠️ Enter a number 50 or greater. No letters or spaces.",
        "choose_recipient": "🎅 Great! Who to send to?\n\nChoose an option below:",
        "btn_send_me": "👤 Send to myself", "btn_send_friend": "👥 Send to a friend",
        "ask_friend_username": "👥 Enter friend's username (e.g., @username) or numeric ID:",
        "invalid_user": "⚠️ Invalid format! Enter @username or numeric ID.",
        "pay_stars": "🎁 Recipient: {recipient}\n🌟 Item: {amount} ⭐\n💰 Discount: {discount}%\n💵 Total: {final_price} ₽\n\n💳 Payment details:\nBank: {bank}\nRecipient: {name}\nCard: {card}\n\nAfter payment, click the button below. ⛄",
        "pay_prem": "🎁 Recipient: {recipient}\n💎 Item: Telegram Premium ({months} mo.)\n💰 Discount: {discount}%\n💵 Total: {final_price} ₽\n\n💳 Payment details:\nBank: {bank}\nRecipient: {name}\nCard: {card}\n\nAfter payment, click the button below. ⛄",
        "send_receipt": "📸 Send a photo (screenshot) of the receipt here.",
        "receipt_ok": "✅ Receipt sent for verification!\n\n⏳ Order is processing. Please wait up to 15 minutes. 🎄",
        "receipt_rejected": "❌ Admin could not confirm payment.\n\nPlease send the receipt again or contact support: " + SUPPORT_USERNAME,
        "only_photo": "⚠️ Please send a photo (screenshot), not a video or file.",
        "already_sent": "⚠️ You already sent a receipt! Please wait.",
        "choose_lang": "🌐 Choose language / Выбери язык:", "lang_set": "🇬🇧 Language set: English",
        "sub_granted": "🎉 Thanks for subscribing! You got 1% discount for your next purchase.", "sub_already": "😊 You're already subscribed and discount is active!",
        "discount_loyalty": "🎁 For every 3rd purchase you get 5% discount!",
        "profile_text": "👤 Your Profile\n\n🌟 Stars bought: {stars}\n💵 Rubles spent: {rub}\n🛍 Total purchases: {purchases}\n\n🎟 Promo status: {promo_status}\n\n🔗 **Referral System:**\n👥 Referrals: {refs}\n⭐ Ref stars balance: {ref_stars} / 43\n\nYour invite link:\n`https://t.me/{bot_name}?start=ref_{user_id}`",
        "promo_active": "✅ Active (+3% for 1 purchase)", "promo_inactive": "❌ Not activated",
        "ask_promo": "🎟 Enter promo code in chat:", "promo_invalid": "❌ Invalid or used promo code.",
        "promo_success": "✅ Promo applied! 3% discount will expire after your next purchase.", "promo_limit": "⚠️ Too many promo attempts. Try later.",
        "orders_history": "🧾 Your orders:\n\n{orders_text}", "orders_empty": "You have no orders yet.",
        "order_item": "🎁 {item_name} to {recipient}\n💰 {price} ₽ | Status: {status}\n\n",
        "status_waiting": "⏳ Pending", "status_paid": "✅ Completed", "status_rejected": "❌ Rejected",
        "ref_new_user": "🎉 You joined by invitation! Your friend gets +0.5 ⭐ once you subscribe to the channel.",
        "ref_reward": "🎁 Your friend subscribed! +0.5 ⭐ added to your referral balance.",
        "ref_goal_reached": "🎉 Congratulations! You reached 43 referral stars. They are added to your profile!",
        "check_sub_ref": "⚠️ To give your friend the bonus, please subscribe to the channel and click the button below:",
        "rules_text": "📜 **Pyaterochka Stars Store Rules**\n\n1. **Honesty:** We work honestly, no money for undelivered goods.\n2. **Night delays:** From 02:00 to 08:00 MSK delays are possible.\n3. **Beta testing:** Bot is in beta.\n4. **Refund:** In case of failure, the admin refunds in full.\n5. **Details errors:** If you transferred money to another account or specified the wrong username — we are not responsible for this. If you realize you made a mistake with the username, contact support as soon as possible before the order is fulfilled!\n\nThank you for choosing us! 🎄🎅",
        "ask_review": "✍️ Write your review (maximum 100 characters).", 
        "review_thanks": "🙏 Thank you for your review! Your opinion is very important to us. We will be waiting for you again! 🎄",
        "review_too_long": "⚠️ Review is too long! Please write no more than 100 characters.",
        "review_only_after_purchase": "⚠️ Only users who have made at least one purchase can leave reviews. And only once!",
        "reviews_menu_title": "⭐ **Reviews Section**\n\nHere you can read reviews from other customers or leave your own.",
        "btn_read_reviews": "📖 Read reviews", "btn_write_review": "✍️ Write a review", "no_reviews": "No reviews yet. Be the first! 😉",
        "reviews_list": "⭐ **Customer Reviews (Page {page}/{total}):**\n\n{reviews_text}",
        "order_completed_ask_review": "🎉 **Your order is completed!**\nThank you for shopping at Pyaterochka Stars!\n\nPlease leave a review about our service. Your opinion is important to us! 👇",
        "btn_anon_review": "🕵️ Anonymous review", "btn_public_review": "👤 Public review", "choose_review_type": "How do you want to leave a review?",
        "error_restarted": "⚠️ A small error occurred. I fixed it and returned you to the menu!",
        "btn_faq": "❓ FAQ", "btn_support_chat": "💬 Contact Support",
        "support_title": "🆘 **Support**\n\nBefore writing to us, please check the FAQ. You might find the answer there!",
        "faq_text": "❓ **Frequently Asked Questions**\n\n**1. How long does delivery take?**\nUsually up to 15 minutes. At night, orders may take longer.\n\n**2. What if I made a mistake with the username?**\nContact support immediately! If the order hasn't been delivered yet, we can cancel or change the recipient.\n\n**3. The bot doesn't accept my receipt. Why?**\nMake sure you send a photo (screenshot), not text or a file. Also, check that the transfer amount matches the order.\n\n**4. How do discounts work?**\nWe have a 5% discount on every 3rd purchase, 1% for channel subscription, and 3% promo codes (valid for 1 purchase).\n\n**5. How to get free stars?**\nInvite friends using the referral link in your profile! You get 0.5 stars per friend. Once you reach 43, they are added to your account.\n\n**6. I paid but the order was cancelled.**\nThis happens in extreme cases. Contact support, we will refund you in full.\n\nIf you don't see an answer, click the button below 👇",
        
        "owner_panel": "👑 **Owner Panel**\n\nChoose an action:",
        "owner_hello": "👑 **Hello, {name}!**\n\n👤 Username: @{username}\n🛡 Status: Owner\n\n☕️ I suggest drinking some soda and crunching on crackers while I calculate the stats!",
        "owner_stats": "📊 Today's turnover: **{turnover} ₽**\n🛍 Orders today: {orders_count}\n👥 Total users in bot: {users_count}",
        "owner_logs": "🧾 **Last 10 purchases:**\n\n{logs}",
        "owner_broadcast": "📢 Enter text for broadcast:",
        "owner_broadcast_ok": "✅ Broadcast started! It will be received by {count} users.",
        "owner_reset_user": "🔄 Reset user stats",
        "owner_reset_prompt": "Enter @username or ID of the user to reset:",
        "owner_reset_done": "✅ Stats for {user} have been reset.",
        "owner_reset_fail": "❌ User not found in database.",
        "owner_reviews_title": "⭐ **Manage Reviews**\nTotal reviews: {count}",
        "btn_clear_reviews": "🗑 Delete all reviews",
        "confirm_clear_reviews": "⚠️ **Are you sure you want to delete all reviews?** This action is irreversible.",
        "btn_yes_clear": "✅ Yes, delete all",
        "btn_no_clear": "❌ Cancel",
        "reviews_cleared": "✅ All reviews have been deleted!",
        "owner_users_title": "👥 **Users (Page {page}/{total}):**\n\n{users_text}",
        "btn_users_list": "👥 Users list",
        "btn_reviews_admin": "⭐ Manage Reviews",
        
        "btn_admins_list": "🛡 Manage Admins",
        "owner_admins_title": "🛡 **Admin List:**\n\n{admins_text}",
        "btn_add_admin": "➕ Add Admin (by ID)",
        "ask_admin_id": "Enter user ID to make them an admin:",
        "admin_added": "✅ User {user} is now an admin!",
        "admin_not_found": "❌ User not found in database (they must start the bot first).",
        
        "admin_panel": "⚙️ **Admin Panel**\n\nChoose an action:",
        "admin_hello": "⚙️ **Hello, admin {name}!**\n\n👤 Username: @{username}\n🛡 Status: Admin\n\n☕️ I suggest drinking some soda and crunching on crackers!",
        "admin_stats": "📊 Today's turnover: **{turnover} ₽**\n🛍 Orders today: {orders_count}",
        "admin_new_orders": "🆕 **New orders (pending):**\n\n{orders_text}",
    }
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
            ("users", "has_sub_discount", "INTEGER DEFAULT 0"),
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

def get_lang(user_id):
    try:
        row = db.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return row[0] if row and row[0] else "ru"
    except: return "ru"

def set_lang(user_id, lang):
    try:
        db.execute("INSERT OR IGNORE INTO users (user_id, lang) VALUES (?, ?)", (user_id, lang))
        db.execute("UPDATE users SET lang = ? WHERE user_id = ?", (lang, user_id))
        db.commit()
    except: pass

def get_user_info(user_id):
    try:
        db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        db.commit()
        row = db.execute("SELECT purchases, has_sub_discount, total_stars, total_spent, promo_discount, ref_count, ref_stars, accepted_rules FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return row if row else (0, 0, 0, 0, 0, 0, 0.0, 0)
    except: return (0, 0, 0, 0, 0, 0, 0.0, 0)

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
            send(referrer_id, TEXTS[get_lang(referrer_id)]["ref_goal_reached"])
        else:
            send(referrer_id, TEXTS[get_lang(referrer_id)]["ref_reward"])
    except: pass

def add_purchase(user_id, stars, rub):
    try:
        db.execute("UPDATE users SET purchases = purchases + 1, total_stars = total_stars + ?, total_spent = total_spent + ? WHERE user_id = ?", (stars, rub, user_id))
        db.execute("UPDATE users SET promo_discount = 0 WHERE user_id = ?", (user_id,))
        db.commit()
        return get_user_info(user_id)[0] % 3 == 0
    except: return False

def get_discount(user_id):
    purchases, has_sub, _, _, promo_disc, _, _, _ = get_user_info(user_id)
    loyalty_active = 5 if (purchases + 1) % 3 == 0 else 0
    sub = 1 if has_sub else 0
    return {"loyalty": loyalty_active, "sub": sub, "promo": promo_disc, "total": loyalty_active + sub + promo_disc}

def is_valid_target(target):
    if target.isdigit(): return True
    if re.match(r"^@[a-zA-Z0-9_]{5,32}$", target): return True
    return False

def check_subscription(user_id):
    try:
        res = tg("getChatMember", {"chat_id": CHANNEL_ID, "user_id": user_id})
        return res.get("status") in ["member", "administrator", "creator"]
    except: return False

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
    try: 
        return tg("sendMessage", params)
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
    lang = get_lang(user_id)
    t = TEXTS[lang]
    last_order = db.execute("SELECT item_type, amount, recipient FROM orders WHERE buyer = ? AND status = 'paid' ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    
    buttons = [
        [{"text": t["btn_catalog"], "callback_data": "catalog_menu"}],
        [{"text": t["btn_custom"], "callback_data": "custom_stars"}],
    ]
    if last_order: buttons.append([{"text": t["btn_repeat"], "callback_data": "repeat_last"}])

    buttons.extend([
        [{"text": t["btn_profile"], "callback_data": "profile"}],
        [{"text": t["btn_reviews"], "callback_data": "reviews_menu"}],
        [{"text": t["btn_rules"], "callback_data": "rules"}],
        [{"text": t["btn_support"], "callback_data": "support_menu"}],
        [{"text": t["btn_lang"], "callback_data": "change_lang"}]
    ])
    return {"inline_keyboard": buttons}

def show_main_menu(chat_id, message_id, user_id, notify_loyalty=False):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    text = t["welcome"]
    if notify_loyalty: text = f"{t['discount_loyalty']}\n\n" + text
    edit(chat_id, message_id, text, main_menu_kb(user_id))

def show_catalog_menu(chat_id, message_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    buttons = [
        [{"text": t["btn_stars_cat"], "callback_data": "catalog_stars"}],
        [{"text": t["btn_prem_cat"], "callback_data": "catalog_prem"}],
        [{"text": t["btn_back_menu"], "callback_data": "main_menu"}]
    ]
    edit(chat_id, message_id, t["cat_choice"], {"inline_keyboard": buttons})

def show_catalog_stars(chat_id, message_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    discount = get_discount(user_id)
    
    buttons = []
    for item in CATALOG_STARS.values():
        final_price = round(item["price"] * (1 - discount["total"] / 100))
        price_text = f"~{item['price']}~ {final_price} ₽" if discount["total"] > 0 else f"{item['price']} ₽"
        name = f"❄️ {item['amount']} ⭐ — {price_text}"
        buttons.append([{"text": name, "callback_data": "buy:" + item["id"]}])
    
    buttons.append([{"text": t["btn_back"], "callback_data": "catalog_menu"}])
    cat_text = t["stars_title"]
    if discount["total"] > 0: cat_text += f"\n\nТвоя скидка: {discount['total']}%"
    edit(chat_id, message_id, cat_text, {"inline_keyboard": buttons})

def show_catalog_premium(chat_id, message_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    discount = get_discount(user_id)
    
    buttons = []
    for item in CATALOG_PREMIUM.values():
        final_price = round(item["price"] * (1 - discount["total"] / 100))
        price_text = f"~{item['price']}~ {final_price} ₽" if discount["total"] > 0 else f"{item['price']} ₽"
        label = "3 мес." if item['amount'] == 3 else "1 год"
        if lang == "en": label = "3 mo." if item['amount'] == 3 else "1 year"
        name = f"💎 Premium {label} — {price_text}"
        buttons.append([{"text": name, "callback_data": "buy:" + item["id"]}])
    
    buttons.append([{"text": t["btn_back"], "callback_data": "catalog_menu"}])
    cat_text = t["prem_title"]
    if discount["total"] > 0: cat_text += f"\n\nТвоя скидка: {discount['total']}%"
    edit(chat_id, message_id, cat_text, {"inline_keyboard": buttons})

def show_profile(chat_id, message_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    purchases, has_sub, stars, rub, promo, refs, ref_stars, _ = get_user_info(user_id)
    
    promo_status = t["promo_active"] if promo > 0 else t["promo_inactive"]
    text = t["profile_text"].format(stars=stars, rub=rub, purchases=purchases, promo_status=promo_status, refs=refs, ref_stars=ref_stars, bot_name=BOT_USERNAME, user_id=user_id)
    keyboard = {"inline_keyboard": [[{"text": t["btn_my_orders"], "callback_data": "my_orders"}], [{"text": "🎟 Ввести промокод", "callback_data": "enter_promo"}], [{"text": t["btn_back_menu"], "callback_data": "main_menu"}]]}
    edit(chat_id, message_id, text, keyboard)

def show_orders(chat_id, message_id, user_id):
    lang = get_lang(user_id)
    t = TEXTS[lang]
    rows = db.execute("SELECT item_type, amount, price, recipient, status FROM orders WHERE buyer = ? ORDER BY id DESC LIMIT 10", (user_id,)).fetchall()
    
    if not rows:
        edit(chat_id, message_id, t["orders_empty"], {"inline_keyboard": [[{"text": t["btn_back"], "callback_data": "profile"}]]})
        return
        
    orders_text = ""
    for r in rows:
        item_type, amount, price, recipient, status = r
        item_name = f"{amount} ⭐" if item_type == "stars" else f"Premium {amount} мес."
        status_text = t["status_paid"] if status == "paid" else (t["status_rejected"] if status == "rejected" else t["status_waiting"])
        orders_text += t["order_item"].format(item_name=item_name, recipient=recipient, price=price, status=status_text)
    
    keyboard = {"inline_keyboard": [[{"text": t["btn_back"], "callback_data": "profile"}]]}
    edit(chat_id, message_id, t["orders_history"].format(orders_text=orders_text), keyboard)

# =========================
# ОБРАБОТКА СООБЩЕНИЙ
# =========================
def handle_message(message):
    chat_id = message["chat"]["id"]
    user_id = message["from"]["id"]
    text = message.get("text", "")
    username = message["from"].get("username", "нет_юзернейма")
    first_name = message["from"].get("first_name", "Без имени")
    state = user_states.get(user_id, {})
    lang = get_lang(user_id)
    t = TEXTS[lang]

    safe_text = html.escape(text)
    safe_username = html.escape(username)
    safe_first_name = html.escape(first_name)

    if message.get("video") or message.get("animation") or message.get("document") or message.get("sticker"):
        send(chat_id, t["only_photo"])
        return

    if state.get("status") == "owner_reset_user" and user_id == OWNER_ID:
        target = text.strip()
        query = "SELECT user_id FROM users WHERE username = ? OR user_id = ?"
        row = db.execute(query, (target.replace("@", ""), target)).fetchone()
        
        if row:
            target_id = row[0]
            db.execute("UPDATE users SET purchases=0, total_stars=0, total_spent=0, promo_discount=0, has_sub_discount=0 WHERE user_id=?", (target_id,))
            db.commit()
            send(chat_id, t["owner_reset_done"].format(user=target))
        else:
            send(chat_id, t["owner_reset_fail"])
            
        user_states.pop(user_id, None)
        keyboard = {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_menu"}]]}
        send(chat_id, "Готово.", keyboard)
        return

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
                send(chat_id, t["admin_added"].format(user=target_id))
            except:
                send(chat_id, "⚠️ Этот пользователь уже админ.")
        else:
            send(chat_id, t["admin_not_found"])
            
        user_states.pop(user_id, None)
        keyboard = {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_admins"}]]}
        send(chat_id, "Готово.", keyboard)
        return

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
        send(chat_id, t["owner_broadcast_ok"].format(count=count))
        user_states.pop(user_id, None)
        return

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

    if state.get("status") == "user_enter_promo":
        attempts = promo_attempts.get(user_id, 0)
        if attempts >= 5:
            send(chat_id, t["promo_limit"])
            user_states.pop(user_id, None)
            return
        promo_attempts[user_id] = attempts + 1

        code = text.strip().upper()
        row = db.execute("SELECT is_used FROM promo_codes WHERE code = ?", (code,)).fetchone()
        
        if not row or row[0] == 1:
            send(chat_id, t["promo_invalid"])
            user_states.pop(user_id, None)
            return
            
        db.execute("UPDATE promo_codes SET is_used = 1 WHERE code = ?", (code,))
        db.execute("UPDATE users SET promo_discount = promo_discount + 3 WHERE user_id = ?", (user_id,))
        db.commit()
        send(chat_id, t["promo_success"])
        user_states.pop(user_id, None)
        return

    if state.get("status") == "waiting_review":
        if len(text) > 100:
            send(chat_id, t["review_too_long"])
            return

        is_anon = state.get("is_anon", 0)
        display_name = "Аноним" if is_anon else f"@{safe_username}"
        
        db.execute("INSERT INTO reviews (user_id, username, text, is_anon) VALUES (?, ?, ?, ?)", (user_id, display_name, safe_text, is_anon))
        db.commit()
        
        review_text = f"⭐ НОВЫЙ ОТЗЫВ ⭐\n\nОт: {display_name} (ID: {user_id})\n\nТекст: {safe_text}"
        send(OWNER_ID, review_text)
        
        send(chat_id, t["review_thanks"])
        user_states.pop(user_id, None)
        res = send(chat_id, t["welcome"], main_menu_kb(user_id))
        if res: msg_ids[user_id] = res["message_id"]
        return

    if text == "/start":
        user_states.pop(user_id, None)
        db.execute("INSERT OR IGNORE INTO users (user_id, lang, username, first_name) VALUES (?, ?, ?, ?)", (user_id, "ru", safe_username, safe_first_name))
        db.execute("UPDATE users SET username = ?, first_name = ? WHERE user_id = ?", (safe_username, safe_first_name, user_id))
        db.commit()
        
        if not check_subscription(user_id):
            kb = {"inline_keyboard": [[{"text": t["btn_subscribe"], "url": CHANNEL_LINK}], [{"text": t["btn_check_sub"], "callback_data": "check_sub"}]]}
            send(chat_id, "⚠️ Для использования бота, пожалуйста, подпишитесь на наш канал:", kb)
            return

        _, _, _, _, _, _, _, accepted = get_user_info(user_id)
        if accepted == 0:
            kb = {"inline_keyboard": [[{"text": t["btn_accept_rules"], "callback_data": "accept_rules"}]]}
            rules_formatted = t["rules_text"].replace("📜 **Правила магазина**", "").strip()
            send(chat_id, t["first_visit_rules"].format(rules=rules_formatted), kb)
        else:
            res = send(chat_id, t["welcome"], main_menu_kb(user_id))
            if res: msg_ids[user_id] = res["message_id"]
        return

    if text == "/admin" and user_id == OWNER_ID:
        user_states.pop(user_id, None)
        text_hello = t["owner_hello"].format(name=safe_first_name, username=safe_username)
        keyboard = {"inline_keyboard": [
            [{"text": "📊 Статистика", "callback_data": "owner_stats"}],
            [{"text": "🧾 Последние покупки", "callback_data": "owner_logs"}],
            [{"text": "➕ Создать промокод", "callback_data": "owner_new_promo"}],
            [{"text": "📢 Сделать рассылку", "callback_data": "owner_broadcast"}],
            [{"text": t["owner_reset_user"], "callback_data": "owner_reset"}],
            [{"text": t["btn_users_list"], "callback_data": "owner_users:1"}],
            [{"text": t["btn_reviews_admin"], "callback_data": "owner_reviews"}],
            [{"text": t["btn_admins_list"], "callback_data": "owner_admins"}],
            [{"text": "⬅️ В меню", "callback_data": "main_menu"}]
        ]}
        send(chat_id, text_hello, keyboard)
        return

    if text == "/admin" and is_admin(user_id):
        user_states.pop(user_id, None)
        text_hello = t["admin_hello"].format(name=safe_first_name, username=safe_username)
        keyboard = {"inline_keyboard": [
            [{"text": "📊 Статистика", "callback_data": "admin_stats"}],
            [{"text": "🆕 Новые заказы", "callback_data": "admin_new_orders"}],
            [{"text": "⬅️ В меню", "callback_data": "main_menu"}]
        ]}
        send(chat_id, text_hello, keyboard)
        return

    if text == "/cancel":
        user_states.pop(user_id, None)
        send(chat_id, "❌ Отменено. Возврат в меню.")
        res = send(chat_id, t["welcome"], main_menu_kb(user_id))
        if res: msg_ids[user_id] = res["message_id"]
        return

    if state.get("status") == "waiting_custom_amount":
        if not text.isdigit() or int(text) < 50:
            send(chat_id, t["invalid_amount"])
            return
        
        amount = int(text)
        state["amount"] = amount
        state["price"] = calc_price(amount)
        state["type"] = "stars"
        state["status"] = "waiting_username"
        user_states[user_id] = state
        
        my_username = f"@{username}" if username != "нет_юзернейма" else None
        kb_buttons = []
        if my_username: kb_buttons.append([{"text": t["btn_send_me"], "callback_data": f"self_user:{my_username}"}])
        kb_buttons.append([{"text": t["btn_send_friend"], "callback_data": "enter_friend"}])
        kb_buttons.append([{"text": t["btn_back"], "callback_data": "catalog_menu"}])
        
        edit(chat_id, msg_ids.get(user_id), t["choose_recipient"], {"inline_keyboard": kb_buttons})
        return

    if state.get("status") == "waiting_username":
        if not is_valid_target(text):
            send(chat_id, t["invalid_user"])
            return
        
        state["recipient"] = text
        state["status"] = "awaiting_payment"
        user_states[user_id] = state
        
        discount = get_discount(user_id)
        base_price = state.get("price") or CATALOG_STARS.get(state["item_id"], CATALOG_PREMIUM.get(state["item_id"]))["price"]
        final_price = round(base_price * (1 - discount["total"] / 100))
        
        if state["type"] == "stars":
            pay_text = t["pay_stars"].format(recipient=text, amount=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
        else:
            pay_text = t["pay_prem"].format(recipient=text, months=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
            
        keyboard = {"inline_keyboard": [[{"text": t["btn_receipt"], "callback_data": "send_receipt"}], [{"text": t["btn_back"], "callback_data": "catalog_menu"}]]}
        
        if user_id in msg_ids: edit(chat_id, msg_ids[user_id], pay_text, keyboard)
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
        discount = get_discount(user_id)
        base_price = state.get("price") or CATALOG_STARS.get(state["item_id"], CATALOG_PREMIUM.get(state["item_id"]))["price"]
        final_price = round(base_price * (1 - discount["total"] / 100))
        
        order_id = uuid.uuid4().hex[:8]
        photo_id = message["photo"][-1]["file_id"]
        
        db.execute("INSERT INTO orders (id, buyer, buyer_username, recipient, item_type, amount, price, status, receipt_photo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (order_id, user_id, username, state["recipient"], state["type"], state["amount"], final_price, "waiting_check", photo_id))
        db.commit()
        
        keyboard = {"inline_keyboard": [[{"text": "✅ Подтвердить оплату", "callback_data": "confirm:" + order_id}], [{"text": "❌ Не удалось подтвердить", "callback_data": "reject:" + order_id}]]}
        item_name = f"{state['amount']} ⭐" if state["type"] == "stars" else f"Premium ({state['amount']} мес.)"
        
        order_text = f"🎄 НОВЫЙ ЗАКАЗ 🎄\n\n🆔 ID: {order_id}\n👤 Покупатель: @{username} (ID: {user_id})\n🎯 Получатель: {state['recipient']}\n🎁 Товар: {item_name}\n💰 Скидка: {discount['total']}%\n💵 К оплате: {final_price} ₽"
        tg("sendMessage", {"chat_id": OWNER_ID, "text": order_text})
        
        send_receipt_to_admin(photo_id, "🧾 Чек на проверку", keyboard)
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

    if data == "check_sub":
        if check_subscription(user_id):
            db.execute("UPDATE users SET has_sub_discount = 1 WHERE user_id = ?", (user_id,))
            db.commit()
            send(chat_id, t["sub_granted"])
            res = send(chat_id, t["welcome"], main_menu_kb(user_id))
            if res: msg_ids[user_id] = res["message_id"]
        else:
            kb = {"inline_keyboard": [[{"text": t["btn_subscribe"], "url": CHANNEL_LINK}], [{"text": t["btn_check_sub"], "callback_data": "check_sub"}]]}
            send(chat_id, "⚠️ Вы всё еще не подписаны на канал!", kb)
        return

    if data == "catalog_menu":
        user_states.pop(user_id, None)
        show_catalog_menu(chat_id, message_id, user_id)
        return

    if data == "catalog_stars":
        user_states.pop(user_id, None)
        show_catalog_stars(chat_id, message_id, user_id)
        return
        
    if data == "catalog_prem":
        user_states.pop(user_id, None)
        show_catalog_premium(chat_id, message_id, user_id)
        return

    if user_id == OWNER_ID:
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
            
            kb = {"inline_keyboard": [
                [{"text": t["btn_add_admin"], "callback_data": "owner_add_admin"}],
                [{"text": "⬅️ В панель", "callback_data": "owner_menu"}]
            ]}
            edit(chat_id, message_id, t["owner_admins_title"].format(admins_text=admins_text), kb)
            return

        if data == "owner_add_admin":
            user_states[user_id] = {"status": "owner_add_admin"}
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_admins"}]]}
            edit(chat_id, message_id, t["ask_admin_id"], keyboard)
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
            if page > 1: nav_buttons.append({"text": t["btn_prev"], "callback_data": f"owner_users:{page-1}"})
            if page < total_pages: nav_buttons.append({"text": t["btn_next"], "callback_data": f"owner_users:{page+1}"})
                
            kb = {"inline_keyboard": [nav_buttons] if nav_buttons else []}
            kb["inline_keyboard"].append([{"text": "⬅️ В панель", "callback_data": "owner_menu"}])
            
            edit(chat_id, message_id, t["owner_users_title"].format(page=page, total=total_pages, users_text=users_text), kb)
            return

        if data == "owner_reviews":
            count = db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
            kb = {"inline_keyboard": [
                [{"text": t["btn_clear_reviews"], "callback_data": "clear_reviews_confirm"}],
                [{"text": "⬅️ В панель", "callback_data": "owner_menu"}]
            ]}
            edit(chat_id, message_id, t["owner_reviews_title"].format(count=count), kb)
            return

        if data == "clear_reviews_confirm":
            kb = {"inline_keyboard": [
                [{"text": t["btn_yes_clear"], "callback_data": "do_clear_reviews"}],
                [{"text": t["btn_no_clear"], "callback_data": "owner_reviews"}]
            ]}
            edit(chat_id, message_id, t["confirm_clear_reviews"], kb)
            return

        if data == "do_clear_reviews":
            db.execute("DELETE FROM reviews")
            db.commit()
            send(chat_id, t["reviews_cleared"])
            keyboard = {"inline_keyboard": [[{"text": "⬅️ В панель", "callback_data": "owner_menu"}]]}
            edit(chat_id, message_id, "Готово.", keyboard)
            return

        if data == "owner_reset":
            user_states[user_id] = {"status": "owner_reset_user"}
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_menu"}]]}
            edit(chat_id, message_id, t["owner_reset_prompt"], keyboard)
            return
            
        if data == "owner_stats":
            today = time.strftime('%Y-%m-%d')
            stats = db.execute("SELECT SUM(price), COUNT(*) FROM orders WHERE status='paid' AND date LIKE ?", (f"{today}%",)).fetchone()
            turnover = stats[0] if stats[0] is not None else 0
            count = stats[1] if stats[1] is not None else 0
            users_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "owner_menu"}]]}
            edit(chat_id, message_id, t["owner_stats"].format(turnover=turnover, orders_count=count, users_count=users_count), keyboard)
            return

        if data == "owner_logs":
            rows = db.execute("SELECT buyer_username, item_type, amount, price FROM orders WHERE status='paid' ORDER BY id DESC LIMIT 10").fetchall()
            logs = ""
            for r in rows:
                item = f"{r[2]} ⭐" if r[1] == "stars" else f"Prem {r[2]}м"
                logs += f"@{r[0]} купил {item} за {r[3]} ₽\n"
            if not logs: logs = "Покупок пока нет."
            
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "owner_menu"}]]}
            edit(chat_id, message_id, t["owner_logs"].format(logs=logs), keyboard)
            return

        if data == "owner_broadcast":
            user_states[user_id] = {"status": "owner_broadcast"}
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_menu"}]]}
            edit(chat_id, message_id, t["owner_broadcast"], keyboard)
            return
            
        if data == "owner_menu":
            user_states.pop(user_id, None)
            text_hello = t["owner_hello"].format(name=query["from"].get("first_name", ""), username=query["from"].get("username", ""))
            keyboard = {"inline_keyboard": [
                [{"text": "📊 Статистика", "callback_data": "owner_stats"}],
                [{"text": "🧾 Последние покупки", "callback_data": "owner_logs"}],
                [{"text": "➕ Создать промокод", "callback_data": "owner_new_promo"}],
                [{"text": "📢 Сделать рассылку", "callback_data": "owner_broadcast"}],
                [{"text": t["owner_reset_user"], "callback_data": "owner_reset"}],
                [{"text": t["btn_users_list"], "callback_data": "owner_users:1"}],
                [{"text": t["btn_reviews_admin"], "callback_data": "owner_reviews"}],
                [{"text": t["btn_admins_list"], "callback_data": "owner_admins"}],
                [{"text": "⬅️ В меню", "callback_data": "main_menu"}]
            ]}
            edit(chat_id, message_id, text_hello, keyboard)
            return

        if data == "owner_new_promo":
            user_states[user_id] = {"status": "owner_create_promo"}
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Отмена", "callback_data": "owner_menu"}]]}
            edit(chat_id, message_id, "Введи текст нового промокода (например, NY2025):", keyboard)
            return

        if data.startswith("confirm:"):
            order_id = data.split(":", 1)[1]
            order = db.execute("SELECT buyer, amount, recipient, item_type, price, status FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not order or order[5] != "waiting_check": return
                
            buyer_id, amount, recipient, item_type, price, _ = order
            db.execute("UPDATE orders SET status='paid' WHERE id=?", (order_id,))
            db.commit()
            
            stars_to_add = amount if item_type == "stars" else 0
            got_loyalty = add_purchase(buyer_id, stars_to_add, price)
            
            clean_username = recipient.replace("@", "")
            if item_type == "stars":
                fragment_link = f"https://fragment.com/stars/buy?recipient=@{clean_username}&quantity={amount}"
                caption_text = f"✅ Чек подтвержден. Заказ {order_id}.\n\n🎁 Покупатель: @{buyer_id}\n🎯 Получатель: {recipient}\n🌟 Количество: {amount} ⭐\n\n👇 **Ссылка для выдачи:**\n{fragment_link}"
                kb = {"inline_keyboard": [
                    [{"text": "🛒 Купить на Fragment", "url": fragment_link}], 
                    [{"text": "⏳ Задержка (уведомить клиента)", "callback_data": f"delay:{buyer_id}"}],
                    [{"text": "✅ Отметить как выданное", "callback_data": f"delivered:{order_id}"}]
                ]}
            else:
                caption_text = f"✅ Чек подтвержден. Заказ {order_id}.\n\n🎁 Покупатель: @{buyer_id}\n🎯 Получатель: {recipient}\n💎 Premium: {amount} мес.\n\n⚠️ Выдай вручную."
                kb = {"inline_keyboard": [
                    [{"text": "⏳ Задержка (уведомить клиента)", "callback_data": f"delay:{buyer_id}"}],
                    [{"text": "✅ Отметить как выданное", "callback_data": f"delivered:{order_id}"}]
                ]}

            try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": caption_text, "reply_markup": kb})
            except: pass
            
            buyer_lang = get_lang(buyer_id)
            buyer_t = TEXTS[buyer_lang]
            item_name = f"{amount} ⭐" if item_type == "stars" else f"Telegram Premium ({amount} мес.)"
            
            try:
                msg = f"🎉 Оплата подтверждена!\nТовар: {item_name}\nПолучатель: {recipient}\n\n⏳ Звезды будут зачислены в ближайшее время (до 5 минут). Спасибо за покупку! 🎄\n\n"
                msg += buyer_t["order_completed_ask_review"]
                kb_buyer = {"inline_keyboard": [[{"text": "✍️ Оставить отзыв", "callback_data": "choose_review_type"}]]}
                send(buyer_id, msg, kb_buyer)
                if got_loyalty: send(buyer_id, buyer_t["discount_loyalty"])
            except: pass
            return

        if data.startswith("delay:"):
            buyer_id = int(data.split(":", 1)[1])
            buyer_lang = get_lang(buyer_id)
            buyer_t = TEXTS[buyer_lang]
            
            try:
                send(buyer_id, buyer_t["delay_msg"])
                answer_callback(query["id"], "Уведомление отправлено клиенту!")
            except: pass
            return

        if data.startswith("delivered:"):
            order_id = data.split(":", 1)[1]
            # Очистка фото чека из БД
            db.execute("UPDATE orders SET receipt_photo = NULL WHERE id = ?", (order_id,))
            db.commit()
            
            try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": f"✅ Заказ {order_id} успешно выдан клиенту!\n🗑 Фото чека удалено из базы."})
            except: pass
            return

        if data.startswith("reject:"):
            order_id = data.split(":", 1)[1]
            order = db.execute("SELECT buyer, status FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not order or order[1] != "waiting_check": return
            
            buyer_id = order[0]
            db.execute("UPDATE orders SET status='rejected' WHERE id=?", (order_id,))
            db.commit()
            try: tg("editMessageCaption", {"chat_id": chat_id, "message_id": message_id, "caption": f"❌ Чек отклонен. Заказ {order_id}."})
            except: pass
            send(buyer_id, TEXTS[get_lang(buyer_id)]["receipt_rejected"])
            return

    if is_admin(user_id):
        if data == "admin_stats":
            today = time.strftime('%Y-%m-%d')
            stats = db.execute("SELECT SUM(price), COUNT(*) FROM orders WHERE status='paid' AND date LIKE ?", (f"{today}%",)).fetchone()
            turnover = stats[0] if stats[0] is not None else 0
            count = stats[1] if stats[1] is not None else 0
            
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "admin_menu"}]]}
            edit(chat_id, message_id, t["admin_stats"].format(turnover=turnover, orders_count=count), keyboard)
            return

        if data == "admin_new_orders":
            rows = db.execute("SELECT id, buyer_username, item_type, amount, price, recipient FROM orders WHERE status='waiting_check' ORDER BY id ASC").fetchall()
            orders_text = ""
            for r in rows:
                item = f"{r[3]} ⭐" if r[2] == "stars" else f"Prem {r[3]}м"
                orders_text += f"🆔 {r[0]}\n👤 @{r[1]}\n🎯 {r[5]}\n🎁 {item} | 💵 {r[4]} ₽\n\n"
            if not orders_text: orders_text = "Новых заказов нет."
            
            keyboard = {"inline_keyboard": [[{"text": "⬅️ Назад", "callback_data": "admin_menu"}]]}
            edit(chat_id, message_id, t["admin_new_orders"].format(orders_text=orders_text), keyboard)
            return

        if data == "admin_menu":
            user_states.pop(user_id, None)
            text_hello = t["admin_hello"].format(name=query["from"].get("first_name", ""), username=query["from"].get("username", ""))
            keyboard = {"inline_keyboard": [
                [{"text": "📊 Статистика", "callback_data": "admin_stats"}],
                [{"text": "🆕 Новые заказы", "callback_data": "admin_new_orders"}],
                [{"text": "⬅️ В меню", "callback_data": "main_menu"}]
            ]}
            edit(chat_id, message_id, text_hello, keyboard)
            return

    if data == "accept_rules":
        db.execute("UPDATE users SET accepted_rules = 1 WHERE user_id = ?", (user_id,))
        db.commit()
        res = send(chat_id, "✅ Спасибо! Теперь вы можете пользоваться ботом.\n\n" + t["welcome"], main_menu_kb(user_id))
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
            
            if state["type"] == "stars":
                pay_text = t["pay_stars"].format(recipient=my_username, amount=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
            else:
                pay_text = t["pay_prem"].format(recipient=my_username, months=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
                
            keyboard = {"inline_keyboard": [[{"text": t["btn_receipt"], "callback_data": "send_receipt"}], [{"text": t["btn_back"], "callback_data": "catalog_menu"}]]}
            edit(chat_id, message_id, pay_text, keyboard)
        return

    if data == "enter_friend":
        if state.get("status") == "waiting_username":
            keyboard = {"inline_keyboard": [[{"text": t["btn_back"], "callback_data": "catalog_menu"}]]}
            edit(chat_id, message_id, t["ask_friend_username"], keyboard)
        return

    if data == "support_menu":
        keyboard = {"inline_keyboard": [[{"text": t["btn_faq"], "callback_data": "faq"}], [{"text": t["btn_support_chat"], "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}], [{"text": t["btn_back_menu"], "callback_data": "main_menu"}]]}
        edit(chat_id, message_id, t["support_title"], keyboard)
        return

    if data == "faq":
        keyboard = {"inline_keyboard": [[{"text": t["btn_support_chat"], "url": f"https://t.me/{SUPPORT_USERNAME.replace('@', '')}"}], [{"text": t["btn_back"], "callback_data": "support_menu"}]]}
        edit(chat_id, message_id, t["faq_text"], keyboard)
        return

    if data == "check_ref_sub":
        pay_referral_bonus(user_id)
        send(chat_id, "✅ Спасибо! Бонус твоему другу начислен.")
        res = send(chat_id, t["welcome"], main_menu_kb(user_id))
        if res: msg_ids[user_id] = res["message_id"]
        return

    if data == "main_menu":
        user_states.pop(user_id, None)
        show_main_menu(chat_id, message_id, user_id)
        return

    if data == "rules":
        keyboard = {"inline_keyboard": [[{"text": t["btn_back_menu"], "callback_data": "main_menu"}]]}
        edit(chat_id, message_id, t["rules_text"], keyboard)
        return

    if data == "reviews_menu":
        kb = {"inline_keyboard": [[{"text": t["btn_read_reviews"], "callback_data": "read_reviews:1"}], [{"text": t["btn_write_review"], "callback_data": "choose_review_type"}], [{"text": t["btn_back_menu"], "callback_data": "main_menu"}]]}
        edit(chat_id, message_id, t["reviews_menu_title"], kb)
        return

    if data.startswith("read_reviews"):
        page = int(data.split(":")[1]) if ":" in data else 1
        limit = 5
        offset = (page - 1) * limit
        
        total_reviews = db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        total_pages = (total_reviews + limit - 1) // limit if total_reviews > 0 else 1
        
        rows = db.execute("SELECT username, text, date FROM reviews ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        
        if not rows:
            text = t["no_reviews"]
        else:
            text = ""
            for r in rows:
                text += f"👤 {r[0]} ({r[2][:10]}):\n{r[1]}\n\n---\n"
            text = t["reviews_list"].format(page=page, total=total_pages, reviews_text=text)
            
        nav_buttons = []
        if page > 1: nav_buttons.append({"text": t["btn_prev"], "callback_data": f"read_reviews:{page-1}"})
        if page < total_pages: nav_buttons.append({"text": t["btn_next"], "callback_data": f"read_reviews:{page+1}"})
            
        kb = {"inline_keyboard": [nav_buttons] if nav_buttons else []}
        kb["inline_keyboard"].append([{"text": t["btn_write_review"], "callback_data": "choose_review_type"}])
        kb["inline_keyboard"].append([{"text": t["btn_back"], "callback_data": "reviews_menu"}])
        
        edit(chat_id, message_id, text, kb)
        return

    if data == "choose_review_type":
        if not has_purchases(user_id):
            send(chat_id, t["review_only_after_purchase"])
            return
        if has_left_review(user_id):
            send(chat_id, t["review_only_after_purchase"])
            return
            
        keyboard = {"inline_keyboard": [[{"text": t["btn_public_review"], "callback_data": "write_public"}], [{"text": t["btn_anon_review"], "callback_data": "write_anon"}], [{"text": t["btn_back"], "callback_data": "reviews_menu"}]]}
        edit(chat_id, message_id, t["choose_review_type"], keyboard)
        return

    if data in ("write_public", "write_anon"):
        user_states[user_id] = {"status": "waiting_review", "is_anon": 1 if data == "write_anon" else 0}
        keyboard = {"inline_keyboard": [[{"text": t["btn_back"], "callback_data": "reviews_menu"}]]}
        edit(chat_id, message_id, t["ask_review"], keyboard)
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
        keyboard = {"inline_keyboard": [[{"text": t["btn_back"], "callback_data": "profile"}]]}
        edit(chat_id, message_id, t["ask_promo"], keyboard)
        return

    if data == "custom_stars":
        user_states[user_id] = {"status": "waiting_custom_amount", "receipt_sent": False}
        keyboard = {"inline_keyboard": [[{"text": t["btn_back_menu"], "callback_data": "main_menu"}]]}
        edit(chat_id, message_id, t["ask_custom_amount"], keyboard)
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
        
        if state["type"] == "stars": pay_text = t["pay_stars"].format(recipient=recipient, amount=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
        else: pay_text = t["pay_prem"].format(recipient=recipient, months=state["amount"], discount=discount["total"], final_price=final_price, bank=BANK_NAME, name=RECIPIENT_NAME, card=CARD_NUMBER)
            
        keyboard = {"inline_keyboard": [[{"text": t["btn_receipt"], "callback_data": "send_receipt"}], [{"text": t["btn_back"], "callback_data": "catalog_menu"}]]}
        
        if user_id in msg_ids: edit(chat_id, msg_ids[user_id], f"🔁 Повторяем заказ!\n\n" + pay_text, keyboard)
        else:
            res = send(chat_id, f"🔁 Повторяем заказ!\n\n" + pay_text, keyboard)
            if res: msg_ids[user_id] = res["message_id"]
        return

    if data == "change_lang":
        keyboard = {"inline_keyboard": [[{"text": "🇷🇺 Русский", "callback_data": "set_lang_ru"}], [{"text": "🇬🇧 English", "callback_data": "set_lang_en"}], [{"text": t["btn_back_menu"], "callback_data": "main_menu"}]]}
        edit(chat_id, message_id, t["choose_lang"], keyboard)
        return

    if data.startswith("set_lang_"):
        set_lang(user_id, data.split("_")[-1])
        show_main_menu(chat_id, message_id, user_id)
        return

    if data.startswith("buy:"):
        item_id = data.split(":", 1)[1]
        item = CATALOG_STARS.get(item_id) or CATALOG_PREMIUM.get(item_id)
        if not item: return

        user_states[user_id] = {"status": "waiting_username", "item_id": item_id, "type": "stars" if item_id in CATALOG_STARS else "premium", "amount": item["amount"], "price": item["price"], "receipt_sent": False}
        
        my_username = f"@{query['from'].get('username')}" if query['from'].get('username') else None
        kb_buttons = []
        if my_username: kb_buttons.append([{"text": t["btn_send_me"], "callback_data": f"self_user:{my_username}"}])
        kb_buttons.append([{"text": t["btn_send_friend"], "callback_data": "enter_friend"}])
        kb_buttons.append([{"text": t["btn_back"], "callback_data": "catalog_menu"}])
        
        edit(chat_id, message_id, t["choose_recipient"], {"inline_keyboard": kb_buttons})
        return

    if data == "send_receipt":
        if state.get("status") != "awaiting_payment": return
        state["status"] = "waiting_receipt"
        user_states[user_id] = state
        send(chat_id, t["send_receipt"])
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
                        try: send(user_id, TEXTS["ru"]["error_restarted"])
                        except: pass
                    
                    try:
                        error_trace = traceback.format_exc()
                        send(OWNER_ID, f"⚠️ **ОШИБКА В БОТЕ**\n\n{error_trace[-1000:]}")
                    except: pass

        except KeyboardInterrupt:
            break
        except Exception as error:
            print("Глобальная ошибка:", error)
            time.sleep(3)

if __name__ == "__main__":
    main()
