from aiogram import Router, types, F
from aiogram.enums import ParseMode
import aiosqlite
from config import DATABASE_PATH
from database import get_habits, get_user, get_user_habit, start_quit, reset_habit, calculate_streak, check_and_grant_achievements
from keyboards import habits_menu, habit_actions, back_button

router = Router()

@router.callback_query(F.data == "menu_habits")
async def menu_habits(callback: types.CallbackQuery):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        habits = await get_habits(db)
    await callback.message.edit_text(
        "<b>Выбери привычку, от которой хочешь отказаться 👇</b>",
        reply_markup=habits_menu(habits),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("habit_"))
async def habit_detail(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    habit_id = int(parts[1])
    habit_name = parts[2]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        uh = await get_user_habit(db, user[0], habit_id)
    has_active = uh is not None and uh[3] == 'active'
    streak_text = ""
    if has_active:
        days, hours, minutes, seconds = await calculate_streak(uh[1])
        streak_text = f"\n\n✅ <b>Ты уже отказался!</b>\n🔥 Без привычки: <b>{days}</b>д <b>{hours}</b>ч <b>{minutes}</b>м <b>{seconds}</b>с"
    elif uh is not None:
        streak_text = "\n\n⚠️ Ранее был срыв. <i>Не сдавайся, попробуй снова!</i>"
    await callback.message.edit_text(
        f"<b>Категория:</b> {habit_name.capitalize()}{streak_text}",
        reply_markup=habit_actions(habit_id, habit_name, has_active),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("quit_"))
async def quit_habit(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    habit_id = int(parts[1])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        await start_quit(db, user[0], habit_id)
    await callback.message.edit_text(
        "🎉 <b>Отлично!</b> Ты сделал первый шаг к свободе!\n\n"
        "Я буду отслеживать твой прогресс. <i>Удачи!</i> 💪",
        reply_markup=back_button("menu_habits"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("reset_"))
async def reset_habit_handler(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    habit_id = int(parts[1])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        await reset_habit(db, user[0], habit_id)
    await callback.message.edit_text(
        "😔 Бывает. Главное — не останавливаться.\n"
        "Ты можешь начать заново, когда будешь готов.",
        reply_markup=back_button("menu_habits"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("progress_"))
async def progress_habit(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    habit_id = int(parts[1])
    habit_name = parts[2]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        uh = await get_user_habit(db, user[0], habit_id)
    if not uh or uh[1] is None:
        text = "Пока нет данных. <b>Начни отказ прямо сейчас!</b>"
    else:
        days, hours, minutes, seconds = await calculate_streak(uh[1])
        status = "Активно ✅" if uh[3] == 'active' else "Срыв ⚠️"
        text = (
            f"📊 <b>Прогресс:</b> {habit_name.capitalize()}\n"
            f"<b>Статус:</b> {status}\n"
            f"🔥 <b>Без привычки:</b> {days}д {hours}ч {minutes}м {seconds}с\n"
            f"<b>Дата начала:</b> {uh[1][:10]}"
        )
        # Check achievements
        if uh[3] == 'active':
            async with aiosqlite.connect(DATABASE_PATH) as db:
                new_achs = await check_and_grant_achievements(db, user[0], habit_id, days)
            if new_achs:
                ach_lines = "\n".join([f"{a[3]} <b>{a[2]}</b>" for a in new_achs])
                text += f"\n\n🎉 <b>Новые достижения:</b>\n{ach_lines}"
    await callback.message.edit_text(text, reply_markup=back_button("menu_habits"), parse_mode=ParseMode.HTML)
    await callback.answer()
