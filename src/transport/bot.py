import asyncio

from aiogram.types import CallbackQuery
from aiogram import Bot,F, Dispatcher


from src.core.config import settings
from src.core.database import async_session
from src.services.incident import IncidentService

dp = Dispatcher()

@dp.callback_query(F.data.startswith(("approve:", "reject:")))
async def handle_approval(callback: CallbackQuery) -> None:
    if not callback.data: return

    action, incident_id_str = callback.data.split(":")
    async with async_session() as session:
        service= IncidentService(session)
        await service.resolve_incident(int(incident_id_str), action == "approve")
        await callback.answer("Решение сохранено!")
        if callback.message: 
            await callback.message.edit_reply_markup(reply_markup=None)


async def main() -> None:
    bot = Bot(token=settings.telegram_bot_token)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())