from aiogram import Router, types, F
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
import aiosqlite
from config import DATABASE_PATH
from database import init_db, register_user, get_user
from keyboards import main_menu, reply_main_menu

router = Router()

@router.message(CommandStart())
async def cmd_start(message: types.Message):
    await init_db()
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await register_user(db, message.from_user.id, message.from_user.username, message.from_user.first_name)
        user = await get_user(db, message.from_user.id)
    await message.answer(
        f"<b>Привет, {message.from_user.first_name}! 👋</b>\n\n"
        "Это бот для борьбы с <i>вредными привычками</i>.\n"
        "Выбери категорию, откажись от привычки, следи за прогрессом, "
        "соревнуйся с друзьями и поддерживай друг друга! 💪",
        reply_markup=reply_main_menu(),
        parse_mode=ParseMode.HTML
    )
    await message.answer(
        "<b>Главное меню:</b>",
        reply_markup=main_menu(),
        parse_mode=ParseMode.HTML
    )

@router.callback_query(F.data == "main_menu")
async def main_menu_callback(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "<b>Главное меню:</b>\nВыбери раздел 👇",
        reply_markup=main_menu(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data == "menu_profile")
async def show_profile(callback: types.CallbackQuery):
    user = callback.from_user
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM user_habits WHERE user_id = (SELECT id FROM users WHERE telegram_id = ?) AND status = 'active'",
            (user.id,)
        ) as cursor:
            active = (await cursor.fetchone())[0]
        from database import get_user_achievements
        achievements = await get_user_achievements(db, (await get_user(db, user.id))[0])
    ach_text = ""
    if achievements:
        ach_text = "\n\n<b>🏅 Достижения:</b>\n" + "\n".join([f"{a[3]} {a[1]} ({a[6]})" for a in achievements])
    text = (
        f"<b>👤 Профиль</b>\n\n"
        f"<b>Имя:</b> {user.first_name}\n"
        f"<b>Username:</b> @{user.username or 'нет'}\n"
        f"<b>Активных отказов:</b> {active}\n"
        f"<b>Достижений:</b> {len(achievements)}{ach_text}\n\n"
        "<i>Не сдавайся! Каждый день — это победа 🎖</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="main_menu"))
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode=ParseMode.HTML)
    await callback.answer()


@router.message(F.text == "🎯 Привычки")
async def reply_habits(message: types.Message):
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from database import get_habits
    import aiosqlite
    from config import DATABASE_PATH
    async with aiosqlite.connect(DATABASE_PATH) as db:
        habits = await get_habits(db)
    await message.answer(
        "<b>Выбери привычку, от которой хочешь отказаться 👇</b>",
        reply_markup=InlineKeyboardBuilder().as_markup(),
        parse_mode=ParseMode.HTML
    )
    from keyboards import habits_menu
    await message.answer("Привычки:", reply_markup=habits_menu(habits))


@router.message(F.text == "🏆 Рейтинг")
async def reply_rating(message: types.Message):
    from keyboards import rating_menu
    await message.answer(
        "<b>Рейтинги 🏆</b>\nВыбери тип рейтинга 👇",
        reply_markup=rating_menu(),
        parse_mode=ParseMode.HTML
    )


@router.message(F.text == "👥 Друзья")
async def reply_friends(message: types.Message):
    from keyboards import friends_menu
    await message.answer(
        "<b>Друзья 👥</b>\nОбщайся, поддерживай и мотивируй друг друга!",
        reply_markup=friends_menu(),
        parse_mode=ParseMode.HTML
    )


@router.message(F.text == "🆘 SOS")
async def reply_sos(message: types.Message):
    from motivation import get_sos_message
    from keyboards import sos_menu
    await message.answer(
        get_sos_message(),
        reply_markup=sos_menu(),
        parse_mode=ParseMode.HTML
    )


@router.message(F.text == "📋 Мои отказы")
async def reply_my_quits(message: types.Message):
    from database import get_user_habits_all
    import aiosqlite
    from config import DATABASE_PATH
    from keyboards import my_quits_menu, back_button
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, message.from_user.id)
        quits = await get_user_habits_all(db, user[0])
    if not quits:
        await message.answer(
            "<b>📋 Мои отказы</b>\n\n"
            "Пока нет ни одного отказа.\n"
            "Перейди в <b>🎯 Привычки</b> и начни свой путь! 💪",
            reply_markup=back_button("main_menu"),
            parse_mode=ParseMode.HTML
        )
        return
    active_count = sum(1 for q in quits if q[3] == 'active')
    text = f"<b>📋 Мои отказы</b>\n\n<b>Активных:</b> {active_count}\n\nВыбери отказ для управления 👇"
    await message.answer(text, reply_markup=my_quits_menu(quits), parse_mode=ParseMode.HTML)


@router.message(F.text == "👤 Профиль")
async def reply_profile(message: types.Message):
    user = message.from_user
    import aiosqlite
    from config import DATABASE_PATH
    from database import get_user, get_user_achievements
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db_user = await get_user(db, user.id)
        async with db.execute(
            "SELECT COUNT(*) FROM user_habits WHERE user_id = ? AND status = 'active'",
            (db_user[0],)
        ) as cursor:
            active = (await cursor.fetchone())[0]
        achievements = await get_user_achievements(db, db_user[0])
    ach_text = ""
    if achievements:
        ach_text = "\n\n<b>🏅 Достижения:</b>\n" + "\n".join([f"{a[3]} {a[1]} ({a[6]})" for a in achievements])
    text = (
        f"<b>👤 Профиль</b>\n\n"
        f"<b>Имя:</b> {user.first_name}\n"
        f"<b>Username:</b> @{user.username or 'нет'}\n"
        f"<b>Активных отказов:</b> {active}\n"
        f"<b>Достижений:</b> {len(achievements)}{ach_text}\n\n"
        "<i>Не сдавайся! Каждый день — это победа 🎖</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="main_menu"))
    await message.answer(text, reply_markup=builder.as_markup(), parse_mode=ParseMode.HTML)
