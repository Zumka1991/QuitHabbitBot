from aiogram import Router, types, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
import aiosqlite
from config import DATABASE_PATH
from database import (
    get_user, find_user_by_username, send_friend_request,
    get_friend_requests, get_friends, accept_friend_request, reject_friend_request,
    save_message, get_messages
)
from keyboards import friends_menu, back_button, friend_actions, request_actions, support_message_menu
from states import FriendSearch, ChatState
from motivation import SUPPORT_MESSAGES

router = Router()

@router.callback_query(F.data == "menu_friends")
async def menu_friends(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "<b>Друзья 👥</b>\nОбщайся, поддерживай и мотивируй друг друга!",
        reply_markup=friends_menu(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data == "friends_search")
async def friends_search(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "🔍 <b>Введи username друга</b> (например, @username или просто username):",
        reply_markup=back_button("menu_friends"),
        parse_mode=ParseMode.HTML
    )
    await state.set_state(FriendSearch.enter_username)
    await callback.answer()

@router.message(FriendSearch.enter_username)
async def process_friend_search(message: types.Message, state: FSMContext):
    username = message.text.strip().lstrip("@")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        target = await find_user_by_username(db, username)
        me = await get_user(db, message.from_user.id)
    if not target:
        await message.answer(
            "Пользователь не найден 😕\nУбедись, что он зарегистрирован в боте.",
            reply_markup=back_button("menu_friends"),
            parse_mode=ParseMode.HTML
        )
        await state.clear()
        return
    if target[0] == me[0]:
        await message.answer(
            "Нельзя добавить самого себя 😄",
            reply_markup=back_button("menu_friends"),
            parse_mode=ParseMode.HTML
        )
        await state.clear()
        return
    async with aiosqlite.connect(DATABASE_PATH) as db:
        success = await send_friend_request(db, me[0], target[0])
    if success:
        await message.answer(
            f"✅ Заявка пользователю <b>@{target[2] or target[3]}</b> отправлена!",
            reply_markup=back_button("menu_friends"),
            parse_mode=ParseMode.HTML
        )
    else:
        await message.answer(
            "Заявка уже была отправлена ранее или вы уже друзья.",
            reply_markup=back_button("menu_friends"),
            parse_mode=ParseMode.HTML
        )
    await state.clear()

@router.callback_query(F.data == "friends_requests")
async def friends_requests(callback: types.CallbackQuery):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        requests = await get_friend_requests(db, user[0])
    if not requests:
        await callback.message.edit_text(
            "У тебя нет новых заявок в друзья.",
            reply_markup=back_button("menu_friends"),
            parse_mode=ParseMode.HTML
        )
        await callback.answer()
        return
    req = requests[0]
    text = (
        f"<b>Заявка от:</b> {req[2] or req[1]}\n"
        f"@{req[1] or 'без username'}"
    )
    await callback.message.edit_text(text, reply_markup=request_actions(req[0]), parse_mode=ParseMode.HTML)
    await callback.answer()

@router.callback_query(F.data.startswith("accept_"))
async def accept_request(callback: types.CallbackQuery):
    req_id = int(callback.data.split("_")[1])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await accept_friend_request(db, req_id)
    await callback.message.edit_text(
        "✅ <b>Заявка принята!</b> Теперь вы друзья.",
        reply_markup=back_button("menu_friends"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("reject_"))
async def reject_request(callback: types.CallbackQuery):
    req_id = int(callback.data.split("_")[1])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await reject_friend_request(db, req_id)
    await callback.message.edit_text(
        "❌ Заявка отклонена.",
        reply_markup=back_button("menu_friends"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data == "friends_list")
async def friends_list(callback: types.CallbackQuery):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        user = await get_user(db, callback.from_user.id)
        friends = await get_friends(db, user[0])
    if not friends:
        await callback.message.edit_text(
            "У тебя пока нет друзей. Найди их через поиск! 🔍",
            reply_markup=back_button("menu_friends"),
            parse_mode=ParseMode.HTML
        )
        await callback.answer()
        return
    builder = InlineKeyboardBuilder()
    for f in friends:
        name = f"{f[2] or f[1]} (@{f[1]})" if f[1] else (f[2] or "Аноним")
        builder.row(InlineKeyboardButton(text=name, callback_data=f"friend_profile_{f[0]}"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="menu_friends"))
    await callback.message.edit_text(
        "<b>Твои друзья 👇</b> Выбери, чтобы написать",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("friend_profile_"))
async def friend_profile(callback: types.CallbackQuery):
    friend_id = int(callback.data.split("_")[2])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            "SELECT id, username, first_name FROM users WHERE id = ?", (friend_id,)
        ) as cursor:
            friend = await cursor.fetchone()
    if not friend:
        await callback.answer("Друг не найден", show_alert=True)
        return
    name = friend[2] or friend[1] or "Аноним"
    await callback.message.edit_text(
        f"👤 <b>{name}</b>\n@{friend[1] or 'без username'}\n\nЧто хочешь сделать?",
        reply_markup=friend_actions(friend[0]),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("support_"))
async def support_friend(callback: types.CallbackQuery):
    friend_id = int(callback.data.split("_")[1])
    await callback.message.edit_text(
        "<b>💪 Выбери сообщение поддержки:</b>",
        reply_markup=support_message_menu(friend_id),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("send_support_"))
async def send_support(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    friend_id = int(parts[2])
    msg_index = int(parts[3]) - 1
    support_text = SUPPORT_MESSAGES[msg_index % len(SUPPORT_MESSAGES)]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        me = await get_user(db, callback.from_user.id)
        await save_message(db, me[0], friend_id, support_text)
        async with db.execute(
            "SELECT telegram_id, first_name FROM users WHERE id = ?", (friend_id,)
        ) as cursor:
            friend = await cursor.fetchone()
    if friend:
        try:
            await callback.bot.send_message(
                friend[0],
                f"💪 <b>Поддержка от {callback.from_user.first_name}:</b>\n{support_text}",
                parse_mode=ParseMode.HTML
            )
        except Exception:
            pass
    await callback.message.edit_text(
        "✅ <b>Поддержка отправлена!</b> Ты крутой друг! 🤝",
        reply_markup=back_button("friends_list"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@router.callback_query(F.data.startswith("chat_"))
async def start_chat(callback: types.CallbackQuery, state: FSMContext):
    friend_id = int(callback.data.split("_")[1])
    async with aiosqlite.connect(DATABASE_PATH) as db:
        me = await get_user(db, callback.from_user.id)
        messages = await get_messages(db, me[0], friend_id)
        async with db.execute(
            "SELECT first_name, username FROM users WHERE id = ?", (friend_id,)
        ) as cursor:
            friend = await cursor.fetchone()
    name = friend[0] or friend[1] or "Друг"
    chat_text = f"💬 <b>Чат с {name}</b>\n"
    if messages:
        chat_text += "\n".join(
            [f"<b>{'Я' if m[0] == me[0] else name}:</b> {m[1]}" for m in messages]
        )
    else:
        chat_text += "\nНапиши первое сообщение 👇"
    await callback.message.edit_text(
        chat_text,
        reply_markup=back_button("friends_list"),
        parse_mode=ParseMode.HTML
    )
    await state.update_data(friend_id=friend_id, friend_name=name)
    await state.set_state(ChatState.typing_message)
    await callback.answer()

@router.message(ChatState.typing_message)
async def process_chat_message(message: types.Message, state: FSMContext):
    data = await state.get_data()
    friend_id = data.get("friend_id")
    friend_name = data.get("friend_name")
    if not friend_id:
        await message.answer("Ошибка. Попробуй начать чат заново.")
        await state.clear()
        return
    text = message.text.strip()
    async with aiosqlite.connect(DATABASE_PATH) as db:
        me = await get_user(db, message.from_user.id)
        await save_message(db, me[0], friend_id, text)
        messages = await get_messages(db, me[0], friend_id)
    chat_text = f"💬 <b>Чат с {friend_name}</b>\n"
    chat_text += "\n".join(
        [f"<b>{'Я' if m[0] == me[0] else friend_name}:</b> {m[1]}" for m in messages]
    )
    await message.answer(
        chat_text,
        reply_markup=back_button("friends_list"),
        parse_mode=ParseMode.HTML
    )
    # Notify friend
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            "SELECT telegram_id FROM users WHERE id = ?", (friend_id,)
        ) as cursor:
            row = await cursor.fetchone()
    if row:
        try:
            await message.bot.send_message(
                row[0],
                f"💬 <b>Новое сообщение от {message.from_user.first_name}:</b>\n{text}\n\n"
                "Напиши ответ через раздел <b>Друзья 👥</b>",
                parse_mode=ParseMode.HTML
            )
        except Exception:
            pass
