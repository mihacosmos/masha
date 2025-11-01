import uuid
import datetime as dt
import logging
from typing import Optional
from aiogram import Router, F, types
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from utils.keyboards import create_contact_keyboard, create_email_keyboard
from utils.errors import handle_telegram_errors, safe_send_message
from utils.validators import validate_phone, validate_email, validate_name
from database.database import db
from database.models import Booking, BookingStatus
from config.settings import settings

router = Router()
logger = logging.getLogger(__name__)


class BookingFSM(StatesGroup):
    waiting_for_contact = State()
    waiting_for_phone = State()
    waiting_for_name = State()
    waiting_for_email = State()


async def can_book(date_str: str) -> bool:
    """Check if booking is possible for given date."""
    count = await db.get_bookings_count_by_date(date_str)
    return count < settings.booking_limit_per_day


def create_booking(user: types.User, date_str: str, time_str: str, context_key: str = "meet") -> Booking:
    """Create new booking object."""
    booking_id = str(uuid.uuid4())
    y, m, d = map(int, date_str.split("-"))
    hh, mm = map(int, time_str.split(":"))
    meeting_dt = dt.datetime(y, m, d, hh, mm)

    return Booking(
        id=booking_id,
        user_id=user.id,
        username=user.username,
        date=date_str,
        time=time_str,
        datetime=meeting_dt,
        context=context_key,
        status=BookingStatus.PENDING
    )


@router.message(F.text.startswith("/start booking_"))
@handle_telegram_errors
async def start_booking(message: types.Message, state: FSMContext):
    """Handle booking deep link."""
    # Parse deep link: "/start booking_2025-12-27_12:00"
    payload = message.text.replace("/start ", "")
    if not payload.startswith("booking_"):
        await message.answer("❌ Ошибка ссылки. Попробуйте снова выбрать дату и время.")
        return

    parts = payload.replace("booking_", "").split("_")
    if len(parts) < 2:
        await message.answer("❌ Ошибка ссылки. Попробуйте снова выбрать дату и время.")
        return

    date, time = parts[0], parts[1]

    # Check if booking is possible
    if not await can_book(date):
        await message.answer("❌ К сожалению, на эту дату больше нет свободных мест.")
        return

    # Create booking
    booking = create_booking(message.from_user, date, time)
    await db.create_booking(booking)
    await state.update_data(booking_id=booking.id)

    await message.answer(
        f"Вы выбрали встречу {date} в {time}\n\nУкажите ваш номер телефона:",
        reply_markup=create_contact_keyboard()
    )
    await state.set_state(BookingFSM.waiting_for_contact)


@router.message(BookingFSM.waiting_for_contact, F.contact)
@handle_telegram_errors
async def got_contact(message: types.Message, state: FSMContext):
    """Handle contact sharing."""
    data = await state.get_data()
    booking = await db.get_booking(data["booking_id"])
    
    if not booking:
        await message.answer("❌ Ошибка: бронирование не найдено.")
        await state.clear()
        return
    
    booking.phone = message.contact.phone_number
    await db.update_booking(booking)

    await message.answer("✍️ Теперь введите ваше имя:")
    await state.set_state(BookingFSM.waiting_for_name)


@router.callback_query(F.data == "other_phone")
@handle_telegram_errors
async def ask_phone(callback: types.CallbackQuery, state: FSMContext):
    """Ask for phone number manually."""
    await callback.message.answer("✍️ Введите ваш номер телефона:")
    await state.set_state(BookingFSM.waiting_for_phone)
    await callback.answer()


@router.message(BookingFSM.waiting_for_phone)
@handle_telegram_errors
async def got_phone(message: types.Message, state: FSMContext):
    """Handle manual phone input."""
    if not validate_phone(message.text):
        await message.answer("❌ Неверный формат номера телефона. Попробуйте еще раз.")
        return
    
    data = await state.get_data()
    booking = await db.get_booking(data["booking_id"])
    
    if not booking:
        await message.answer("❌ Ошибка: бронирование не найдено.")
        await state.clear()
        return
    
    booking.phone = message.text.strip()
    await db.update_booking(booking)

    await message.answer("✍️ Теперь введите ваше имя:")
    await state.set_state(BookingFSM.waiting_for_name)


@router.message(BookingFSM.waiting_for_name)
@handle_telegram_errors
async def got_name(message: types.Message, state: FSMContext):
    """Handle name input."""
    if not validate_name(message.text):
        await message.answer("❌ Неверный формат имени. Используйте только буквы, пробелы, дефисы и апострофы.")
        return
    
    data = await state.get_data()
    booking = await db.get_booking(data["booking_id"])
    
    if not booking:
        await message.answer("❌ Ошибка: бронирование не найдено.")
        await state.clear()
        return
    
    booking.name = message.text.strip()
    await db.update_booking(booking)

    await message.answer(
        "✅ Ваша заявка отправлена, ожидайте подтверждения бронирования.\n\nХотите указать email?",
        reply_markup=create_email_keyboard()
    )


@router.callback_query(F.data == "add_email")
@handle_telegram_errors
async def ask_email(callback: types.CallbackQuery, state: FSMContext):
    """Ask for email."""
    await callback.message.answer("✍️ Введите ваш email:")
    await state.set_state(BookingFSM.waiting_for_email)
    await callback.answer()


@router.message(BookingFSM.waiting_for_email)
@handle_telegram_errors
async def got_email(message: types.Message, state: FSMContext):
    """Handle email input."""
    if not validate_email(message.text):
        await message.answer("❌ Неверный формат email. Попробуйте еще раз.")
        return
    
    data = await state.get_data()
    booking = await db.get_booking(data["booking_id"])
    
    if not booking:
        await message.answer("❌ Ошибка: бронирование не найдено.")
        await state.clear()
        return
    
    booking.email = message.text.strip()
    await db.update_booking(booking)

    await message.answer("✅ Email сохранён. Регистрация завершена!")
    await state.clear()

    # Notify admin
    await notify_admin_booking(booking)


@router.callback_query(F.data == "finish_booking")
@handle_telegram_errors
async def finish_booking(callback: types.CallbackQuery, state: FSMContext):
    """Finish booking without email."""
    data = await state.get_data()
    booking = await db.get_booking(data["booking_id"])
    
    if not booking:
        await callback.message.answer("❌ Ошибка: бронирование не найдено.")
        await state.clear()
        return

    await callback.message.answer("✅ Регистрация завершена без email.")
    await state.clear()

    # Notify admin
    await notify_admin_booking(booking)
    await callback.answer()


async def notify_admin_booking(booking: Booking):
    """Notify admin about new booking."""
    if not settings.admin_ids_list:
        return
    
    admin_id = settings.admin_ids_list[0]  # Notify first admin
    
    message_text = (
        f"🆕 Новая заявка на встречу\n\n"
        f"📅 Дата/время: {booking.date} {booking.time}\n"
        f"👤 Клиент: @{booking.username or '—'}\n"
        f"📱 Телефон: {booking.phone}\n"
        f"👋 Имя: {booking.name}\n"
        f"📧 Email: {booking.email or '—'}\n"
        f"🆔 ID бронирования: {booking.id}"
    )
    
    safe_send_message(router.bot, admin_id, message_text)
