import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from handlers import routers
from database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized.")

    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        logger.error("BOT_TOKEN is not set! Check your .env file.")
        return

    logger.info(f"Starting bot with token: {BOT_TOKEN[:15]}...")
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    for router in routers:
        dp.include_router(router)
        logger.info(f"Router included: {router.name}")

    logger.info("Deleting webhook (if any) and dropping pending updates...")
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Webhook deleted. Starting polling...")

    try:
        await dp.start_polling(bot)
    finally:
        logger.info("Shutting down...")
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
