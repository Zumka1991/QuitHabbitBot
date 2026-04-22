from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Мои отказы 📋", callback_data="menu_my_quits"),
        InlineKeyboardButton(text="Мои привычки 🎯", callback_data="menu_habits")
    )
    builder.row(
        InlineKeyboardButton(text="Рейтинг 🏆", callback_data="menu_rating"),
        InlineKeyboardButton(text="Друзья 👥", callback_data="menu_friends")
    )
    builder.row(
        InlineKeyboardButton(text="Профиль 👤", callback_data="menu_profile")
    )
    return builder.as_markup()


def habits_menu(habits: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for habit in habits:
        builder.row(InlineKeyboardButton(text=habit[2], callback_data=f"habit_{habit[0]}_{habit[1]}"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="main_menu"))
    return builder.as_markup()


def habit_actions(habit_id: int, habit_name: str, has_active: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if has_active:
        builder.row(InlineKeyboardButton(text="❌ Сорвался", callback_data=f"reset_{habit_id}_{habit_name}"))
    else:
        builder.row(InlineKeyboardButton(text="✅ Отказаться!", callback_data=f"quit_{habit_id}_{habit_name}"))
    builder.row(InlineKeyboardButton(text="📊 Прогресс", callback_data=f"progress_{habit_id}_{habit_name}"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="menu_habits"))
    return builder.as_markup()


def rating_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Общий рейтинг", callback_data="rating_general"))
    builder.row(InlineKeyboardButton(text="По категориям", callback_data="rating_by_habit"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="main_menu"))
    return builder.as_markup()


def rating_habits(habits: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for habit in habits:
        builder.row(InlineKeyboardButton(text=habit[2], callback_data=f"rating_habit_{habit[0]}_0"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="menu_rating"))
    return builder.as_markup()


def rating_pagination(habit_id, offset: int, total: int, per_page: int = 5) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    page = offset // per_page + 1
    total_pages = (total + per_page - 1) // per_page if total > 0 else 1
    buttons = []
    if offset > 0:
        if habit_id == "all":
            buttons.append(InlineKeyboardButton(text="◀ Назад", callback_data=f"rating_page_all_{max(0, offset - per_page)}"))
        else:
            buttons.append(InlineKeyboardButton(text="◀ Назад", callback_data=f"rating_page_habit_{habit_id}_{max(0, offset - per_page)}"))
    buttons.append(InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data="noop"))
    if offset + per_page < total:
        if habit_id == "all":
            buttons.append(InlineKeyboardButton(text="Вперед ▶", callback_data=f"rating_page_all_{offset + per_page}"))
        else:
            buttons.append(InlineKeyboardButton(text="Вперед ▶", callback_data=f"rating_page_habit_{habit_id}_{offset + per_page}"))
    if buttons:
        builder.row(*buttons)
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="menu_rating"))
    return builder.as_markup()


def friends_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Мои друзья", callback_data="friends_list"))
    builder.row(InlineKeyboardButton(text="Заявки в друзья", callback_data="friends_requests"))
    builder.row(InlineKeyboardButton(text="🔍 Найти друга", callback_data="friends_search"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="main_menu"))
    return builder.as_markup()


def back_button(callback: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="« Назад", callback_data=callback))
    return builder.as_markup()


def friend_actions(friend_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💪 Поддержать", callback_data=f"support_{friend_id}"))
    builder.row(InlineKeyboardButton(text="💬 Написать", callback_data=f"chat_{friend_id}"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="friends_list"))
    return builder.as_markup()


def request_actions(request_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Принять", callback_data=f"accept_{request_id}"),
        InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{request_id}")
    )
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="menu_friends"))
    return builder.as_markup()


def reply_main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🆘 SOS")],
            [KeyboardButton(text="📋 Мои отказы"), KeyboardButton(text="🎯 Привычки")],
            [KeyboardButton(text="🏆 Рейтинг"), KeyboardButton(text="👥 Друзья")],
            [KeyboardButton(text="👤 Профиль")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Выбери раздел..."
    )


def sos_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🆘 Другая мотивация", callback_data="sos_again"))
    builder.row(InlineKeyboardButton(text="👥 Позвать друга", callback_data="menu_friends"))
    builder.row(InlineKeyboardButton(text="« Главное меню", callback_data="main_menu"))
    return builder.as_markup()


def support_friend_menu(friend_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💪 Поддержать", callback_data=f"support_{friend_id}"))
    builder.row(InlineKeyboardButton(text="💬 Написать", callback_data=f"chat_{friend_id}"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="friends_list"))
    return builder.as_markup()


def support_message_menu(friend_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for i in range(1, 5):
        builder.row(InlineKeyboardButton(text=f"Поддержка {i}", callback_data=f"send_support_{friend_id}_{i}"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data=f"friend_profile_{friend_id}"))
    return builder.as_markup()


def my_quits_menu(user_habits: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for uh in user_habits:
        habit_name = uh[1]
        status = uh[3]
        icon = "🔥" if status == 'active' else "❌"
        builder.row(InlineKeyboardButton(
            text=f"{icon} {habit_name}",
            callback_data=f"myquit_{uh[4]}_{uh[5]}"
        ))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="main_menu"))
    return builder.as_markup()


def my_quit_actions(habit_id: int, habit_name: str, status: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if status == 'active':
        builder.row(InlineKeyboardButton(text="❌ Сорвался", callback_data=f"reset_{habit_id}_{habit_name}"))
    else:
        builder.row(InlineKeyboardButton(text="🔄 Начать заново", callback_data=f"quit_{habit_id}_{habit_name}"))
    builder.row(InlineKeyboardButton(text="📊 Прогресс", callback_data=f"progress_{habit_id}_{habit_name}"))
    builder.row(InlineKeyboardButton(text="« К списку", callback_data="menu_my_quits"))
    return builder.as_markup()
