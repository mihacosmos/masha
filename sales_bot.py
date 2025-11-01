import uuid
import datetime as dt
import logging
from typing import Dict, List, Optional

from aiogram import Router, F, types
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

router = Router()
logger = logging.getLogger(__name__)

# ===== Конфиг =====
BOOKING_LIMIT_PER_DAY = 2
TIME_SLOTS = ["10:00", "12:00", "15:00", "18:00"]

ADMIN_CHAT_ID: Optional[int] = None
SCHEDULER = None

def set_scheduler(scheduler, admin_chat_id: int):
    global SCHEDULER, ADMIN_CHAT_ID
    SCHEDULER = scheduler
    ADMIN_CHAT_ID = admin_chat_id

# ===== Хранилище в памяти =====
BOOKINGS: Dict[str, List[Dict]] = {}
BOOKINGS_INDEX: Dict[str, Dict] = {}

# ===== FSM =====
class BookingFSM(StatesGroup):
    waiting_for_contact = State()
    waiting_for_phone = State()
    waiting_for_name = State()
    waiting_for_email = State()

# ===== Утилиты =====
def can_book(date_str: str) -> bool:
    return len(BOOKINGS.get(date_str, [])) < BOOKING_LIMIT_PER_DAY

def create_booking(user: types.User, date_str: str, time_str: str, context_key: str = "meet") -> Dict:
    booking_id = str(uuid.uuid4())
    y, m, d = map(int, date_str.split("-"))
    hh, mm = map(int, time_str.split(":"))
    meeting_dt = dt.datetime(y, m, d, hh, mm)

    booking = {
        "id": booking_id,
        "user_id": user.id,
        "username": user.username,
        "date": date_str,
        "time": time_str,
        "datetime": meeting_dt,
        "context": context_key,
        "status": "pending",
        "phone": None,
        "email": None,
        "name": None,
    }
    BOOKINGS.setdefault(date_str, []).append(booking)
    BOOKINGS_INDEX[booking_id] = booking
    return booking

# ===== Подхват deep-link =====
@router.message(F.text.startswith("/start booking_"))
async def start_booking(message: types.Message, state: FSMContext):
    # Telegram присылает "/start booking_2025-12-27_12:00"
    payload = message.text.replace("/start ", "")  # убираем "/start "
    if not payload.startswith("booking_"):
        await message.answer("Ошибка ссылки. Попробуйте снова выбрать дату и время.")
        return

    parts = payload.replace("booking_", "").split("_")
    if len(parts) < 2:
        await message.answer("Ошибка ссылки. Попробуйте снова выбрать дату и время.")
        return

    date, time = parts[0], parts[1]

    # создаём бронь
    booking = create_booking(message.from_user, date, time)
    await state.update_data(booking_id=booking["id"])

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Поделиться контактом", request_contact=True)],
        [InlineKeyboardButton(text="✍️ Указать другой номер", callback_data="other_phone")]
    ])

    await message.answer(
        f"Вы выбрали встречу {date} в {time}\n\nУкажите ваш номер телефона:",
        reply_markup=kb
    )
    await state.set_state(BookingFSM.waiting_for_contact)

# ===== Контакт =====
@router.message(BookingFSM.waiting_for_contact, F.contact)
async def got_contact(message: types.Message, state: FSMContext):
    data = await state.get_data()
    booking = BOOKINGS_INDEX[data["booking_id"]]
    booking["phone"] = message.contact.phone_number

    await message.answer("✍️ Теперь введите ваше имя:")
    await state.set_state(BookingFSM.waiting_for_name)

# ===== Другой номер =====
@router.callback_query(F.data == "other_phone")
async def ask_phone(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✍️ Введите ваш номер телефона:")
    await state.set_state(BookingFSM.waiting_for_phone)
    await callback.answer()

@router.message(BookingFSM.waiting_for_phone)
async def got_phone(message: types.Message, state: FSMContext):
    data = await state.get_data()
    booking = BOOKINGS_INDEX[data["booking_id"]]
    booking["phone"] = message.text.strip()

    await message.answer("✍️ Теперь введите ваше имя:")
    await state.set_state(BookingFSM.waiting_for_name)

# ===== Имя =====
@router.message(BookingFSM.waiting_for_name)
async def got_name(message: types.Message, state: FSMContext):
    data = await state.get_data()
    booking = BOOKINGS_INDEX[data["booking_id"]]
    booking["name"] = message.text.strip()

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📧 Указать email (по желанию)", callback_data="add_email")],
        [InlineKeyboardButton(text="✅ Завершить регистрацию", callback_data="finish_booking")]
    ])

    await message.answer(
        "✅ Ваша заявка отправлена, ожидайте подтверждения бронирования.\n\nХотите указать email?",
        reply_markup=kb
    )

# ===== Email =====
@router.callback_query(F.data == "add_email")
async def ask_email(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✍️ Введите ваш email:")
    await state.set_state(BookingFSM.waiting_for_email)
    await callback.answer()

@router.message(BookingFSM.waiting_for_email)
async def got_email(message: types.Message, state: FSMContext):
    data = await state.get_data()
    booking = BOOKINGS_INDEX[data["booking_id"]]
    booking["email"] = message.text.strip()

    await message.answer("✅ Email сохранён. Регистрация завершена!")
    await state.clear()

    if ADMIN_CHAT_ID:
        await router.bot.send_message(
            ADMIN_CHAT_ID,
            f"🆕 Заявка: {booking['context']}\nДата/время: {booking['date']} {booking['time']}\n"
            f"Клиент: @{booking['username'] or '—'}\nТел: {booking['phone']}\nИмя: {booking['name']}\n"
            f"Email: {booking['email'] or '—'}"
        )

# ===== Завершение без email =====
@router.callback_query(F.data == "finish_booking")
async def finish_booking(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    booking = BOOKINGS_INDEX[data["booking_id"]]

    await callback.message.answer("✅ Регистрация завершена без email.")
    await state.clear()

    if ADMIN_CHAT_ID:
        await router.bot.send_message(
            ADMIN_CHAT_ID,
            f"🆕 Заявка: {booking['context']}\nДата/время: {booking['date']} {booking['time']}\n"
            f"Клиент: @{booking['username'] or '—'}\nТел: {booking['phone']}\nИмя: {booking['name']}\n"
            f"Email: —"
        )
    await callback.answer()
