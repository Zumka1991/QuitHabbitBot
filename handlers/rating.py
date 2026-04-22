from aiogram import Router, types, F
from aiogram.enums import ParseMode
import aiosqlite
from config import DATABASE_PATH
from database import get_habits, get_rating, calculate_streak
from keyboards import rating_menu, rating_habits, rating_pagination

router = Router()

PER_PAGE = 5

@router.callback_query(F.data == "menu_rating")
async def menu_rating(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "<b>Рейтинги 🏆</b>\nВыбери тип рейтинга 👇",
        reply_markup=rating_menu(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data == "rating_by_habit")
async def rating_by_habit(callback: types.CallbackQuery):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        habits = await get_habits(db)
    await callback.message.edit_text(
        "<b>Выбери категорию для рейтинга 👇</b>",
        reply_markup=rating_habits(habits),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("rating_page_"))
async def rating_page_handler(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    # rating_page_all_{offset} или rating_page_habit_{habit_id}_{offset}
    if parts[2] == "all":
        offset = int(parts[3])
        await show_general_rating_page(callback, offset)
    else:
        habit_id = int(parts[3])
        offset = int(parts[4])
        await show_habit_rating_page(callback, habit_id, offset)

@router.callback_query(F.data.startswith("rating_habit_"))
async def show_habit_rating(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    habit_id = int(parts[2])
    offset = int(parts[3]) if len(parts) > 3 else 0
    await show_habit_rating_page(callback, habit_id, offset)

async def show_habit_rating_page(callback: types.CallbackQuery, habit_id: int, offset: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        habits = await get_habits(db)
        habit_name = next((h[2] for h in habits if h[0] == habit_id), "Категория")
        rows, total = await get_rating(db, habit_id=habit_id, limit=PER_PAGE, offset=offset)
    if not rows:
        text = "Пока никто не участвует в этой категории. <b>Будь первым! 🚀</b>"
    else:
        lines = [f"🏆 <b>Рейтинг: {habit_name}</b>\n"]
        start_pos = offset + 1
        for i, row in enumerate(rows, start_pos):
            name = row[1] or row[0] or "Аноним"
            days, hours, minutes, seconds = await calculate_streak(row[2])
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"{i}.")
            lines.append(f"{medal} <b>{name}</b> — {days}д {hours}ч {minutes}м")
        text = "\n".join(lines)
    await callback.message.edit_text(
        text,
        reply_markup=rating_pagination(habit_id, offset, total, PER_PAGE),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data == "rating_general")
async def show_general_rating(callback: types.CallbackQuery):
    await show_general_rating_page(callback, 0)

async def show_general_rating_page(callback: types.CallbackQuery, offset: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        rows, total = await get_rating(db, habit_id=None, limit=PER_PAGE, offset=offset)
    if not rows:
        text = "Пока никто не участвует. <b>Будь первым! 🚀</b>"
    else:
        lines = ["🏆 <b>Общий рейтинг</b>\n"]
        start_pos = offset + 1
        for i, row in enumerate(rows, start_pos):
            name = row[1] or row[0] or "Аноним"
            count = row[2]
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"{i}.")
            lines.append(f"{medal} <b>{name}</b> — {count} активных отказов")
        text = "\n".join(lines)
    await callback.message.edit_text(
        text,
        reply_markup=rating_pagination("all", offset, total, PER_PAGE),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()
