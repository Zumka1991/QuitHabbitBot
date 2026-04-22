from aiogram import Router, types, F
from aiogram.enums import ParseMode
from motivation import get_sos_message
from keyboards import sos_menu, main_menu

router = Router()

@router.message(F.text == "🆘 SOS")
async def cmd_sos(message: types.Message):
    await message.answer(
        get_sos_message(),
        reply_markup=sos_menu(),
        parse_mode=ParseMode.HTML
    )

@router.callback_query(F.data == "sos_again")
async def sos_again(callback: types.CallbackQuery):
    await callback.message.edit_text(
        get_sos_message(),
        reply_markup=sos_menu(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()
