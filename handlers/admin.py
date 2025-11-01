import uuid
import logging
from aiogram import Router, F, types
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramBadRequest

from utils.keyboards import (
    create_button_count_keyboard, create_start_keyboard, create_main_menu_keyboard,
    create_calendar_keyboard, create_time_keyboard, create_back_keyboard,
    create_continue_keyboard
)
from utils.errors import handle_telegram_errors, validate_admin_access, safe_edit_message
from utils.validators import validate_post_text, validate_button_text, validate_url
from database.database import db
from database.models import Post
from config.settings import settings

router = Router()
logger = logging.getLogger(__name__)


def is_admin(user_id: int) -> bool:
    """Check if user is admin."""
    return user_id in settings.admin_ids_list


# ============================================================
# FSM для конструктора постов (/post)
# ============================================================

class PostConstructor(StatesGroup):
    waiting_for_text = State()
    waiting_for_buttons_count = State()
    waiting_for_button_name = State()
    waiting_for_button_url = State()


@router.message(F.text == "/post")
@handle_telegram_errors
@validate_admin_access
async def start_post_constructor(message: types.Message, state: FSMContext):
    """Start post constructor."""
    await message.answer("✍️ Введите текст поста")
    await state.set_state(PostConstructor.waiting_for_text)


@router.message(PostConstructor.waiting_for_text)
@handle_telegram_errors
async def get_post_text(message: types.Message, state: FSMContext):
    """Get post text and validate it."""
    if not validate_post_text(message.text):
        await message.answer("❌ Текст поста слишком длинный. Максимум 4096 символов.")
        return
    
    await state.update_data(post_text=message.text)
    await message.answer("🔢 Сколько кнопок вы хотите под постом?", 
                        reply_markup=create_button_count_keyboard())
    await state.set_state(PostConstructor.waiting_for_buttons_count)


@router.callback_query(PostConstructor.waiting_for_buttons_count, F.data.startswith("btn_count:"))
@handle_telegram_errors
async def set_buttons_count(callback: types.CallbackQuery, state: FSMContext):
    """Set number of buttons for post."""
    count = int(callback.data.split(":")[1])
    await state.update_data(buttons_count=count, buttons=[])
    await callback.message.answer(f"Будет {count} кнопок.\n\nВведите название первой кнопки:")
    await state.update_data(current_button=1)
    await state.set_state(PostConstructor.waiting_for_button_name)
    await callback.answer()


@router.message(PostConstructor.waiting_for_button_name)
@handle_telegram_errors
async def get_button_name(message: types.Message, state: FSMContext):
    """Get button name and validate it."""
    if not validate_button_text(message.text):
        await message.answer("❌ Название кнопки слишком длинное. Максимум 64 символа.")
        return
    
    await state.update_data(current_name=message.text)
    await message.answer(f"🔗 Теперь введите ссылку для кнопки «{message.text}»")
    await state.set_state(PostConstructor.waiting_for_button_url)


@router.message(PostConstructor.waiting_for_button_url)
@handle_telegram_errors
async def get_button_url(message: types.Message, state: FSMContext):
    """Get button URL and validate it."""
    if not validate_url(message.text):
        await message.answer("❌ Неверный формат ссылки. Используйте http:// или https://")
        return
    
    data = await state.get_data()
    current = data["current_button"]
    name = data["current_name"]
    url = message.text

    buttons = data["buttons"]
    buttons.append({"text": name, "url": url})
    await state.update_data(buttons=buttons)

    if current < data["buttons_count"]:
        await state.update_data(current_button=current + 1)
        await message.answer(f"✅ Кнопка «{name}» добавлена.\n\nВведите название кнопки №{current+1}:")
        await state.set_state(PostConstructor.waiting_for_button_name)
    else:
        # Create post object
        post = Post(
            id=str(uuid.uuid4()),
            text=data["post_text"],
            buttons=buttons
        )
        
        # Save to database
        await db.create_post(post)
        
        # Create keyboard
        from utils.keyboards import create_inline_keyboard
        kb = create_inline_keyboard([[{"text": b["text"], "url": b["url"]}] for b in buttons])
        
        await message.answer("✅ Все кнопки собраны! Вот как будет выглядеть пост:")
        await message.answer(data["post_text"], reply_markup=kb)

        # Send to channel
        await message.bot.send_message(settings.channel_id, data["post_text"], reply_markup=kb)
        await message.answer("📢 Пост опубликован в канал!")
        await state.clear()


# ============================================================
# FSM для закрепа с меню (/new)
# ============================================================

class NewPost(StatesGroup):
    waiting_for_text = State()
    waiting_for_button_name = State()


@router.message(F.text == "/new")
@handle_telegram_errors
@validate_admin_access
async def cmd_new(message: types.Message, state: FSMContext):
    """Start new pinned post creation."""
    await message.answer("✍️ Введите текст поста для закрепа")
    await state.set_state(NewPost.waiting_for_text)


@router.message(NewPost.waiting_for_text)
@handle_telegram_errors
async def get_newpost_text(message: types.Message, state: FSMContext):
    """Get pinned post text and validate it."""
    if not validate_post_text(message.text):
        await message.answer("❌ Текст поста слишком длинный. Максимум 4096 символов.")
        return
    
    await state.update_data(post_text=message.text)
    await message.answer("🔘 Введите название кнопки для закрепа")
    await state.set_state(NewPost.waiting_for_button_name)


@router.message(NewPost.waiting_for_button_name)
@handle_telegram_errors
async def get_newpost_button(message: types.Message, state: FSMContext):
    """Get button name and create pinned post."""
    if not validate_button_text(message.text):
        await message.answer("❌ Название кнопки слишком длинное. Максимум 64 символа.")
        return
    
    data = await state.get_data()
    post_text = data["post_text"]
    btn_name = message.text

    # Create post object
    post = Post(
        id=str(uuid.uuid4()),
        text=post_text,
        buttons=[{"text": btn_name, "callback_data": "open_menu"}],
        is_pinned=True
    )
    
    # Save to database
    await db.create_post(post)

    # Send to channel
    msg = await message.bot.send_message(
        chat_id=settings.channel_id,
        text=post_text,
        reply_markup=create_start_keyboard(btn_name)
    )
    
    try:
        await message.bot.pin_chat_message(settings.channel_id, msg.message_id, disable_notification=True)
    except TelegramBadRequest:
        logger.warning("Failed to pin message")

    await message.answer("✅ Пост опубликован и закреплён в канале")
    await state.clear()


# ============================================================
# Обработка меню и календаря
# ============================================================

@router.callback_query(F.data == "open_menu")
@handle_telegram_errors
async def show_menu(callback: types.CallbackQuery):
    """Show main menu."""
    safe_edit_message(
        callback.message,
        "Выберите действие 👇",
        reply_markup=create_main_menu_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("date_"))
@handle_telegram_errors
async def choose_date(callback: types.CallbackQuery, state: FSMContext):
    """Handle date selection."""
    date = callback.data.split("_")[1]
    await state.update_data(date=date)
    await state.set_state("waiting_for_time")
    
    safe_edit_message(
        callback.message,
        f"📅 Дата выбрана: {date}\n\nВыберите время:",
        reply_markup=create_time_keyboard(date)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("time_"))
@handle_telegram_errors
async def choose_time(callback: types.CallbackQuery, state: FSMContext):
    """Handle time selection."""
    _, date, time = callback.data.split("_")
    await state.update_data(date=date, time=time)

    deep_link = f"https://t.me/PRO_TUR_BOT?start=booking_{date}_{time}"

    safe_edit_message(
        callback.message,
        f"✅ Вы выбрали {date} в {time}\n\n"
        f"Нажмите «Продолжить», чтобы завершить бронирование",
        reply_markup=create_continue_keyboard(deep_link)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("opt_"))
@handle_telegram_errors
async def handle_option(callback: types.CallbackQuery, state: FSMContext):
    """Handle menu option selection."""
    choice = callback.data

    if choice == "opt_meeting":
        # Start calendar
        await state.set_state("waiting_for_date")
        safe_edit_message(
            callback.message,
            "📅 Выберите дату:",
            reply_markup=create_calendar_keyboard()
        )
        await callback.answer()
        return

    # Handle other options
    if choice == "opt_magazine":
        text = "📖 Купить журнал можно здесь: https://example.com/magazine"
    elif choice == "opt_sessions":
        text = "🎯 Авторские сессии — подробности у Маши."
    elif choice == "opt_mentorship":
        text = "🚀 Наставничество — оставьте заявку в боте."
    else:
        text = "❓ Неизвестный выбор."

    safe_edit_message(
        callback.message,
        text,
        reply_markup=create_back_keyboard()
    )
    await callback.answer()
