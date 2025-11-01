import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from sales_bot import router as sales_router, set_scheduler
from admin_panel import router as admin_router

BOT_TOKEN = "6233889657:AAFEEnd_4-n0hGLFRT3dguDTVNydPTXB988"
ADMIN_CHAT_ID = 852639060

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

async def main():
    logger.info("🚀 Запуск бота...")

    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()

    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.start()
    logger.info("⏰ Планировщик запущен")

    set_scheduler(scheduler, admin_chat_id=ADMIN_CHAT_ID)

    # Подключаем роутеры (сначала админка, потом продажи)
    dp.include_router(admin_router)
    dp.include_router(sales_router)

    logger.info("🤖 Бот начал polling")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Бот остановлен вручную")
