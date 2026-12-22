from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram import Bot

from src.core.config import settings

def build_approval_keyboard(incident_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"approve:{incident_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{incident_id}"),
        ]
    ])
async def send_approval_request(incident_id: int, report_text: str) -> None:
    bot = Bot(token=settings.telegram_bot_token)
    try:
        await bot.send_message(chat_id=settings.telegram_chat_id, text=report_text[:3500], reply_markup=build_approval_keyboard(incident_id))
    finally:
        await bot.session.close()
