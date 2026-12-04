import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import load_config
from app.db import init_db, create_order, get_orders, set_status
from app.states import OrderFlow

cfg = load_config()
bot = Bot(cfg.bot_token)
dp = Dispatcher(storage=MemoryStorage())

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Заказать звёзды", callback_data="new_order")],
        [InlineKeyboardButton(text="📦 Мои инструкции", callback_data="how_it_works")],
        [InlineKeyboardButton(text="🆘 Поддержка", url=f"https://t.me/{cfg.support_username}")]
    ])

def admin_kb(order_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done:{order_id}"),
         InlineKeyboardButton(text="❌ Отменить", callback_data=f"cancel:{order_id}")]
    ])

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "⭐ <b>Stars Shop — оформление заказа</b>\n\n"
        "Вы можете оставить заявку на получение Telegram Stars. "
        "После оформления администратор проверит заказ и свяжется с вами.\n\n"
        "<b>Важно:</b> бот не принимает оплату и не переводит звёзды автоматически. "
        "Передавайте оплату только после согласования условий с администратором.",
        reply_markup=main_menu(), parse_mode="HTML"
    )

@dp.callback_query(F.data == "how_it_works")
async def how_it_works(call: CallbackQuery):
    await call.message.answer(
        "1. Оставьте заявку и укажите @username получателя.\n"
        "2. Администратор подтвердит возможность исполнения.\n"
        "3. Передача подарка/звёзд выполняется штатными средствами Telegram.\n\n"
        "Не отправляйте пароль, код входа или QR-код от аккаунта."
    )
    await call.answer()

@dp.callback_query(F.data == "new_order")
async def new_order(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderFlow.recipient)
    await call.message.answer("Укажите @username получателя (например, @example):")
    await call.answer()

@dp.message(OrderFlow.recipient)
async def recipient(message: Message, state: FSMContext):
    value = (message.text or "").strip()
    if not value.startswith("@") or len(value) < 3 or " " in value:
        await message.answer("Нужен username в формате @example. Попробуйте ещё раз:")
        return
    await state.update_data(recipient=value)
    await state.set_state(OrderFlow.quantity)
    await message.answer("Сколько звёзд хотите заказать? Введите число от 50 до 10000:")

@dp.message(OrderFlow.quantity)
async def quantity(message: Message, state: FSMContext):
    try:
        qty = int((message.text or "").strip())
    except ValueError:
        qty = 0
    if qty < 50 or qty > 10000:
        await message.answer("Введите целое число от 50 до 10000:")
        return
    await state.update_data(quantity=qty)
    await state.set_state(OrderFlow.note)
    await message.answer("Комментарий к заказу (или отправьте «-»):")

@dp.message(OrderFlow.note)
async def note(message: Message, state: FSMContext):
    data = await state.get_data()
    comment = (message.text or "").strip()
    if comment == "-":
        comment = ""
    order_id = await create_order(
        message.from_user.id,
        message.from_user.username,
        data["recipient"],
        data["quantity"],
        comment or None
    )
    await state.clear()
    await message.answer(
        f"✅ Заявка №{order_id} создана.\n"
        f"Получатель: {data['recipient']}\n"
        f"Количество: {data['quantity']} ⭐\n"
        "Статус: ожидает проверки администратора."
    )
    admin_text = (
        f"🆕 <b>Заявка №{order_id}</b>\n"
        f"Покупатель: <code>{message.from_user.id}</code> "
        f"(@{message.from_user.username or 'без username'})\n"
        f"Получатель: {data['recipient']}\n"
        f"Количество: {data['quantity']} ⭐\n"
        f"Комментарий: {comment or '—'}"
    )
    for admin_id in cfg.admin_ids:
        try:
            await bot.send_message(admin_id, admin_text, parse_mode="HTML",
                                   reply_markup=admin_kb(order_id))
        except Exception:
            pass

@dp.message(Command("orders"))
async def orders(message: Message):
    if message.from_user.id not in cfg.admin_ids:
        return
    rows = await get_orders(limit=20)
    if not rows:
        await message.answer("Заказов пока нет.")
        return
    for o in rows:
        txt = (f"№{o['id']} | {o['quantity']} ⭐ | {o['recipient']}\n"
               f"Покупатель: {o['user_id']} | Статус: {o['status']}\n"
               f"Создан: {o['created_at']}")
        await message.answer(txt, reply_markup=admin_kb(o["id"]))

@dp.callback_query(F.data.startswith(("done:", "cancel:")))
async def order_action(call: CallbackQuery):
    if call.from_user.id not in cfg.admin_ids:
        await call.answer("Нет доступа", show_alert=True)
        return
    action, raw_id = call.data.split(":")
    order_id = int(raw_id)
    status = "completed" if action == "done" else "cancelled"
    ok = await set_status(order_id, status)
    if not ok:
        await call.answer("Заказ не найден", show_alert=True)
        return
    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer(f"Заказ №{order_id}: статус изменён на {status}.")
    rows = await get_orders(limit=1000)
    order = next((x for x in rows if x["id"] == order_id), None)
    if order:
        try:
            label = "выполнен" if status == "completed" else "отменён"
            await bot.send_message(order["user_id"], f"Статус вашей заявки №{order_id}: {label}.")
        except Exception:
            pass
    await call.answer("Готово")

async def main():
    await init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
