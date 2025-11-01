from typing import List, Dict, Optional
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def create_inline_keyboard(buttons: List[List[Dict[str, str]]]) -> InlineKeyboardMarkup:
    """Create inline keyboard from button configuration."""
    keyboard = []
    
    for row in buttons:
        keyboard_row = []
        for button in row:
            if 'url' in button:
                keyboard_row.append(
                    InlineKeyboardButton(text=button['text'], url=button['url'])
                )
            elif 'callback_data' in button:
                keyboard_row.append(
                    InlineKeyboardButton(text=button['text'], callback_data=button['callback_data'])
                )
            elif 'request_contact' in button and button['request_contact']:
                keyboard_row.append(
                    InlineKeyboardButton(text=button['text'], request_contact=True)
                )
        if keyboard_row:
            keyboard.append(keyboard_row)
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def create_button_count_keyboard() -> InlineKeyboardMarkup:
    """Create keyboard for selecting number of buttons."""
    buttons = [
        [{"text": str(i), "callback_data": f"btn_count:{i}"} for i in range(1, 5)],
        [{"text": str(i), "callback_data": f"btn_count:{i}"} for i in range(5, 9)]
    ]
    return create_inline_keyboard(buttons)


def create_start_keyboard(btn_name: str) -> InlineKeyboardMarkup:
    """Create start keyboard with single button."""
    buttons = [[{"text": btn_name, "callback_data": "open_menu"}]]
    return create_inline_keyboard(buttons)


def create_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Create main menu keyboard."""
    buttons = [
        [{"text": "🗓 Записаться на встречу", "callback_data": "opt_meeting"}],
        [{"text": "📖 Купить журнал", "callback_data": "opt_magazine"}],
        [{"text": "🎯 Авторские сессии", "callback_data": "opt_sessions"}],
        [{"text": "🚀 Наставничество", "callback_data": "opt_mentorship"}],
        [{"text": "⬅️ Назад", "callback_data": "open_menu"}]
    ]
    return create_inline_keyboard(buttons)


def create_calendar_keyboard() -> InlineKeyboardMarkup:
    """Create calendar keyboard with available dates."""
    buttons = [
        [{"text": "2025-12-26", "callback_data": "date_2025-12-26"}],
        [{"text": "2025-12-27", "callback_data": "date_2025-12-27"}],
        [{"text": "2025-12-28", "callback_data": "date_2025-12-28"}]
    ]
    return create_inline_keyboard(buttons)


def create_time_keyboard(date: str) -> InlineKeyboardMarkup:
    """Create time selection keyboard for specific date."""
    buttons = [
        [{"text": "10:00", "callback_data": f"time_{date}_10:00"}],
        [{"text": "12:00", "callback_data": f"time_{date}_12:00"}],
        [{"text": "15:00", "callback_data": f"time_{date}_15:00"}],
        [{"text": "18:00", "callback_data": f"time_{date}_18:00"}]
    ]
    return create_inline_keyboard(buttons)


def create_contact_keyboard() -> InlineKeyboardMarkup:
    """Create keyboard for contact sharing."""
    buttons = [
        [{"text": "📱 Поделиться контактом", "request_contact": True}],
        [{"text": "✍️ Указать другой номер", "callback_data": "other_phone"}]
    ]
    return create_inline_keyboard(buttons)


def create_email_keyboard() -> InlineKeyboardMarkup:
    """Create keyboard for email option."""
    buttons = [
        [{"text": "📧 Указать email (по желанию)", "callback_data": "add_email"}],
        [{"text": "✅ Завершить регистрацию", "callback_data": "finish_booking"}]
    ]
    return create_inline_keyboard(buttons)


def create_back_keyboard() -> InlineKeyboardMarkup:
    """Create keyboard with back button."""
    buttons = [[{"text": "⬅️ Назад", "callback_data": "open_menu"}]]
    return create_inline_keyboard(buttons)


def create_continue_keyboard(deep_link: str) -> InlineKeyboardMarkup:
    """Create keyboard with continue button."""
    buttons = [[{"text": "➡️ Продолжить", "url": deep_link}]]
    return create_inline_keyboard(buttons)



