from aiogram import Router, types, F
from aiogram.enums import ParseMode
import aiosqlite
from config import DATABASE_PATH
from database import get_user, get_user_habits_all, calculate_streak
from keyboards import my_quits_menu, my_quit_actions, back_button

router = Router()

@router.callback_query(F.data == "menu_my_quits")
async def menu_my_quits(callback: types.CallbackQuery):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        quits = await get_user_habits_all(db, user[0])
    if not quits:
        await callback.message.edit_text(
            "<b>📋 Мои отказы</b>\n\n"
            "Пока нет ни одного отказа.\n"
            "Перейди в <b>🎯 Привычки</b> и начни свой путь! 💪",
            reply_markup=back_button("main_menu"),
            parse_mode=ParseMode.HTML
        )
        await callback.answer()
        return
    active_count = sum(1 for q in quits if q[3] == 'active')
    text = f"<b>📋 Мои отказы</b>\n\n<b>Активных:</b> {active_count}\n\nВыбери отказ для управления 👇"
    await callback.message.edit_text(
        text,
        reply_markup=my_quits_menu(quits),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("myquit_"))
async def my_quit_detail(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    habit_id = int(parts[1])
    habit_name = parts[2]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        quits = await get_user_habits_all(db, user[0])
        quit_data = next((q for q in quits if q[4] == habit_id), None)
    if not quit_data:
        await callback.answer("Отказ не найден", show_alert=True)
        return
    status = quit_data[3]
    quit_date = quit_data[2]
    days, hours, minutes, seconds = await calculate_streak(quit_date) if quit_date else (0, 0, 0, 0)
    status_text = "<b>🔥 Активно</b>" if status == 'active' else "<b>❌ Срыв</b>"
    time_text = f"<b>{days}</b> дн <b>{hours}</b> ч <b>{minutes}</b> мин <b>{seconds}</b> сек"
    text = (
        f"<b>{quit_data[1]}</b>\n\n"
        f"Статус: {status_text}\n"
        f"Без привычки: {time_text}\n"
        f"Дата начала: {quit_date[:10] if quit_date else '—'}\n\n"
        f"Что хочешь сделать?"
    )
    await callback.message.edit_text(
        text,
        reply_markup=my_quit_actions(habit_id, habit_name, status),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()
