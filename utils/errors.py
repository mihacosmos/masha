import logging
from functools import wraps
from typing import Callable, Any
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.types import CallbackQuery, Message

logger = logging.getLogger(__name__)


class BotError(Exception):
    """Base bot error."""
    pass


class ValidationError(BotError):
    """Validation error."""
    pass


class DatabaseError(BotError):
    """Database error."""
    pass


class BookingError(BotError):
    """Booking error."""
    pass


def handle_telegram_errors(func: Callable) -> Callable:
    """Decorator to handle Telegram API errors."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except TelegramBadRequest as e:
            logger.error(f"Telegram API error in {func.__name__}: {e}")
            # Try to send error message to user if possible
            for arg in args:
                if isinstance(arg, (Message, CallbackQuery)):
                    try:
                        if isinstance(arg, Message):
                            await arg.answer("❌ Произошла ошибка. Попробуйте позже.")
                        else:
                            await arg.message.answer("❌ Произошла ошибка. Попробуйте позже.")
                    except:
                        pass
                    break
        except TelegramNetworkError as e:
            logger.error(f"Telegram network error in {func.__name__}: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}", exc_info=True)
    return wrapper


def handle_database_errors(func: Callable) -> Callable:
    """Decorator to handle database errors."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Database error in {func.__name__}: {e}", exc_info=True)
            raise DatabaseError(f"Database operation failed: {e}")
    return wrapper


def validate_admin_access(func: Callable) -> Callable:
    """Decorator to validate admin access."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        from config.settings import settings
        
        # Find message or callback query in args
        message_or_callback = None
        for arg in args:
            if isinstance(arg, (Message, CallbackQuery)):
                message_or_callback = arg
                break
        
        if message_or_callback:
            user_id = message_or_callback.from_user.id
            if user_id not in settings.admin_ids_list:
                if isinstance(message_or_callback, Message):
                    await message_or_callback.answer("⛔ Доступ запрещён")
                else:
                    await message_or_callback.message.answer("⛔ Доступ запрещён")
                return
        
        return await func(*args, **kwargs)
    return wrapper


def safe_send_message(bot, chat_id: int, text: str, **kwargs) -> bool:
    """Safely send message with error handling."""
    try:
        asyncio.create_task(bot.send_message(chat_id, text, **kwargs))
        return True
    except Exception as e:
        logger.error(f"Failed to send message to {chat_id}: {e}")
        return False


def safe_edit_message(message, text: str, **kwargs) -> bool:
    """Safely edit message with error handling."""
    try:
        asyncio.create_task(message.edit_text(text, **kwargs))
        return True
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            logger.error(f"Failed to edit message: {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to edit message: {e}")
        return False
