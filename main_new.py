import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from handlers.admin import router as admin_router
from handlers.booking import router as booking_router
from database.database import db
from utils.logging_config import setup_logging
from utils.monitoring import get_metrics_collector, get_health_checker
from config.settings import settings

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Get monitoring components
metrics_collector = get_metrics_collector()
health_checker = get_health_checker()


async def main():
    """Main application entry point."""
    logger.info("🚀 Запуск бота...")

    # Initialize database
    await db.init_db()
    logger.info("📊 База данных инициализирована")

    # Create bot and dispatcher
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()

    # Setup scheduler
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.start()
    logger.info("⏰ Планировщик запущен")

    # Include routers
    dp.include_router(admin_router)
    dp.include_router(booking_router)
    logger.info("🔄 Роутеры подключены")

    # Health check task
    async def health_check_task():
        """Periodic health check."""
        while True:
            try:
                health_status = await health_checker.check_health()
                if health_status["status"] != "healthy":
                    logger.warning(f"Health check failed: {health_status}")
            except Exception as e:
                logger.error(f"Health check error: {e}")
            await asyncio.sleep(300)  # Check every 5 minutes

    # Start health check task
    asyncio.create_task(health_check_task())

    logger.info("🤖 Бот начал polling")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Bot polling error: {e}", exc_info=True)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Бот остановлен вручную")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)



