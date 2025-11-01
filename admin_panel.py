import logging
from aiogram import Router, F, types
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest

router = Router()
logger = logging.getLogger(__name__)

# ===== Список админов =====
ADMINS = [852639060, 123456789]  # твой ID и Машин ID
CHANNEL_ID = -1003157152252      # твой канал

def is_admin(user_id: int) -> bool:
    return user_id in ADMINS

# ============================================================
# FSM для конструктора постов (/post)
# ============================================================

class PostConstructor(StatesGroup):
    waiting_for_text = State()
    waiting_for_buttons_count = State()
    waiting_for_button_name = State()
    waiting_for_button_url = State()

@router.message(F.text == "/post")
async def start_post_constructor(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён")
        return
    await message.answer("✍️ Введите текст поста")
    await state.set_state(PostConstructor.waiting_for_text)

@router.message(PostConstructor.waiting_for_text)
async def get_post_text(message: types.Message, state: FSMContext):
    await state.update_data(post_text=message.text)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=str(i), callback_data=f"btn_count:{i}") for i in range(1, 5)],
        [InlineKeyboardButton(text=str(i), callback_data=f"btn_count:{i}") for i in range(5, 9)]
    ])
    await message.answer("🔢 Сколько кнопок вы хотите под постом?", reply_markup=kb)
    await state.set_state(PostConstructor.waiting_for_buttons_count)

@router.callback_query(PostConstructor.waiting_for_buttons_count, F.data.startswith("btn_count:"))
async def set_buttons_count(callback: types.CallbackQuery, state: FSMContext):
    count = int(callback.data.split(":")[1])
    await state.update_data(buttons_count=count, buttons=[])
    await callback.message.answer(f"Будет {count} кнопок.\n\nВведите название первой кнопки:")
    await state.update_data(current_button=1)
    await state.set_state(PostConstructor.waiting_for_button_name)
    await callback.answer()

@router.message(PostConstructor.waiting_for_button_name)
async def get_button_name(message: types.Message, state: FSMContext):
    await state.update_data(current_name=message.text)
    await message.answer(f"🔗 Теперь введите ссылку для кнопки «{message.text}»")
    await state.set_state(PostConstructor.waiting_for_button_url)

@router.message(PostConstructor.waiting_for_button_url)
async def get_button_url(message: types.Message, state: FSMContext):
    data = await state.get_data()
    current = data["current_button"]
    name = data["current_name"]
    url = message.text.strip()

    # Валидация URL
    if not url.startswith(('http://', 'https://', 'tg://', 't.me/')):
        if '@' in url and not url.startswith('http'):
            # Если это username, добавляем https://t.me/
            url = f"https://t.me/{url.replace('@', '')}"
        else:
            # Если это просто текст, добавляем https://
            url = f"https://{url}"

    buttons = data["buttons"]
    buttons.append({"text": name, "url": url})
    await state.update_data(buttons=buttons)

    if current < data["buttons_count"]:
        await state.update_data(current_button=current + 1)
        await message.answer(f"✅ Кнопка «{name}» добавлена.\n\nВведите название кнопки №{current+1}:")
        await state.set_state(PostConstructor.waiting_for_button_name)
    else:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=b["text"], url=b["url"])] for b in buttons]
        )
        await message.answer("✅ Все кнопки собраны! Вот как будет выглядеть пост:")
        await message.answer(data["post_text"], reply_markup=kb)

        await message.bot.send_message(CHANNEL_ID, data["post_text"], reply_markup=kb)
        await message.answer("📢 Пост опубликован в канал!")
        await state.clear()

# ============================================================
# FSM для закрепа с меню (/new)
# ============================================================

class NewPost(StatesGroup):
    waiting_for_text = State()
    waiting_for_button_name = State()

def start_keyboard(btn_name: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=btn_name, callback_data="open_menu")]
    ])

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗓 Записаться на встречу", callback_data="opt_meeting")],
        [InlineKeyboardButton(text="📖 Купить журнал", callback_data="opt_magazine")],
        [InlineKeyboardButton(text="🎯 Авторские сессии", callback_data="opt_sessions")],
        [InlineKeyboardButton(text="🚀 Наставничество", callback_data="opt_mentorship")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="open_menu")]
    ])

# ============================================================
# Календарь и выбор времени
# ============================================================

def calendar_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="2025-12-26", callback_data="date_2025-12-26")],
        [InlineKeyboardButton(text="2025-12-27", callback_data="date_2025-12-27")],
        [InlineKeyboardButton(text="2025-12-28", callback_data="date_2025-12-28")],
    ])

def time_keyboard(date: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="10:00", callback_data=f"time_{date}_10:00")],
        [InlineKeyboardButton(text="12:00", callback_data=f"time_{date}_12:00")],
        [InlineKeyboardButton(text="15:00", callback_data=f"time_{date}_15:00")],
        [InlineKeyboardButton(text="18:00", callback_data=f"time_{date}_18:00")],
    ])

@router.callback_query(F.data.startswith("date_"))
async def choose_date(callback: types.CallbackQuery, state: FSMContext):
    date = callback.data.split("_")[1]
    await state.update_data(date=date)
    await state.set_state("waiting_for_time")
    await callback.message.edit_text(
        f"📅 Дата выбрана: {date}\n\nВыберите время:",
        reply_markup=time_keyboard(date)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("time_"))
async def choose_time(callback: types.CallbackQuery, state: FSMContext):
    _, date, time = callback.data.split("_")
    await state.update_data(date=date, time=time)

    deep_link = f"https://t.me/PRO_TUR_BOT?start=booking_{date}_{time}"

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➡️ Продолжить", url=deep_link)]
    ])

    await callback.message.edit_text(
        f"✅ Вы выбрали {date} в {time}\n\n"
        f"Нажмите «Продолжить», чтобы завершить бронирование",
        reply_markup=kb
    )
    await callback.answer()

# ============================================================
# Обработка закрепа (/new) и меню
# ============================================================

@router.message(F.text == "/new")
async def cmd_new(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён")
        return
    await message.answer("✍️ Введите текст поста для закрепа")
    await state.set_state(NewPost.waiting_for_text)

@router.message(NewPost.waiting_for_text)
async def get_newpost_text(message: types.Message, state: FSMContext):
    await state.update_data(post_text=message.text)
    await message.answer("🔘 Введите название кнопки для закрепа")
    await state.set_state(NewPost.waiting_for_button_name)

@router.message(NewPost.waiting_for_button_name)
async def get_newpost_button(message: types.Message, state: FSMContext):
    data = await state.get_data()
    post_text = data["post_text"]
    btn_name = message.text

    msg = await message.bot.send_message(
        chat_id=CHANNEL_ID,
        text=post_text,
        reply_markup=start_keyboard(btn_name)
    )
    try:
        await message.bot.pin_chat_message(CHANNEL_ID, msg.message_id, disable_notification=True)
    except TelegramBadRequest:
        pass

    await message.answer("✅ Пост опубликован и закреплён в канале")
    await state.clear()

@router.callback_query(F.data == "open_menu")
async def show_menu(callback: types.CallbackQuery):
    try:
        await callback.message.edit_text("Выберите действие 👇", reply_markup=main_menu())
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise
    await callback.answer()

# ===== Обработка выбора из меню =====
@router.callback_query(F.data.startswith("opt_"))
async def handle_option(callback: types.CallbackQuery, state: FSMContext):
    choice = callback.data

    if choice == "opt_meeting":
        # Запуск календаря
        await state.set_state("waiting_for_date")
        await callback.message.edit_text("📅 Выберите дату:", reply_markup=calendar_keyboard())
        await callback.answer()
        return

    if choice == "opt_magazine":
        text = "📖 Купить журнал можно здесь: https://example.com/magazine"
    elif choice == "opt_sessions":
        text = "🎯 Авторские сессии — подробности у Маши."
    elif choice == "opt_mentorship":
        text = "🚀 Наставничество — оставьте заявку в боте."
    else:
        text = "❓ Неизвестный выбор."

    try:
        await callback.message.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="⬅️ Назад", callback_data="open_menu")]
                ]
            )
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise
    await callback.answer()
