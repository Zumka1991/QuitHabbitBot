from aiogram.fsm.state import State, StatesGroup

class FriendSearch(StatesGroup):
    enter_username = State()

class ChatState(StatesGroup):
    typing_message = State()
