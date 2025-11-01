import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from aiogram.types import User, Message, CallbackQuery, Chat, Contact
from aiogram.fsm.context import FSMContext

from handlers.booking import BookingFSM, create_booking, can_book
from handlers.admin import PostConstructor, NewPost
from utils.validators import validate_phone, validate_email, validate_name


@pytest.fixture
def mock_user():
    """Create mock user for testing."""
    return User(
        id=12345,
        is_bot=False,
        first_name="Test",
        username="testuser"
    )


@pytest.fixture
def mock_message(mock_user):
    """Create mock message for testing."""
    message = MagicMock(spec=Message)
    message.from_user = mock_user
    message.text = "Test message"
    message.answer = AsyncMock()
    message.bot = MagicMock()
    message.bot.send_message = AsyncMock()
    return message


@pytest.fixture
def mock_callback_query(mock_user):
    """Create mock callback query for testing."""
    callback = MagicMock(spec=CallbackQuery)
    callback.from_user = mock_user
    callback.data = "test_callback"
    callback.message = MagicMock()
    callback.message.edit_text = AsyncMock()
    callback.message.answer = AsyncMock()
    callback.answer = AsyncMock()
    return callback


@pytest.fixture
def mock_state():
    """Create mock FSM context for testing."""
    state = MagicMock(spec=FSMContext)
    state.set_state = AsyncMock()
    state.update_data = AsyncMock()
    state.get_data = AsyncMock(return_value={})
    state.clear = AsyncMock()
    return state


class TestBookingHandlers:
    """Test booking handlers."""
    
    def test_create_booking(self, mock_user):
        """Test booking creation."""
        booking = create_booking(mock_user, "2025-12-27", "12:00", "meet")
        
        assert booking.user_id == mock_user.id
        assert booking.username == mock_user.username
        assert booking.date == "2025-12-27"
        assert booking.time == "12:00"
        assert booking.context == "meet"
        assert booking.status.value == "pending"
    
    @pytest.mark.asyncio
    async def test_can_book(self):
        """Test booking availability check."""
        with patch('handlers.booking.db') as mock_db:
            mock_db.get_bookings_count_by_date.return_value = 1
            
            result = await can_book("2025-12-27")
            assert result == True
            
            mock_db.get_bookings_count_by_date.return_value = 2
            result = await can_book("2025-12-27")
            assert result == False
    
    @pytest.mark.asyncio
    async def test_start_booking_valid_link(self, mock_message, mock_state):
        """Test start booking with valid deep link."""
        mock_message.text = "/start booking_2025-12-27_12:00"
        
        with patch('handlers.booking.can_book', return_value=True), \
             patch('handlers.booking.db') as mock_db:
            
            mock_booking = MagicMock()
            mock_booking.id = "test-booking-id"
            mock_db.create_booking.return_value = mock_booking
            
            from handlers.booking import start_booking
            await start_booking(mock_message, mock_state)
            
            mock_message.answer.assert_called_once()
            mock_state.update_data.assert_called_once_with(booking_id="test-booking-id")
            mock_state.set_state.assert_called_once_with(BookingFSM.waiting_for_contact)
    
    @pytest.mark.asyncio
    async def test_start_booking_invalid_link(self, mock_message, mock_state):
        """Test start booking with invalid deep link."""
        mock_message.text = "/start invalid_link"
        
        from handlers.booking import start_booking
        await start_booking(mock_message, mock_state)
        
        mock_message.answer.assert_called_with("❌ Ошибка ссылки. Попробуйте снова выбрать дату и время.")
    
    @pytest.mark.asyncio
    async def test_start_booking_no_slots(self, mock_message, mock_state):
        """Test start booking when no slots available."""
        mock_message.text = "/start booking_2025-12-27_12:00"
        
        with patch('handlers.booking.can_book', return_value=False):
            from handlers.booking import start_booking
            await start_booking(mock_message, mock_state)
            
            mock_message.answer.assert_called_with("❌ К сожалению, на эту дату больше нет свободных мест.")


class TestAdminHandlers:
    """Test admin handlers."""
    
    @pytest.mark.asyncio
    async def test_start_post_constructor(self, mock_message, mock_state):
        """Test post constructor start."""
        with patch('handlers.admin.is_admin', return_value=True):
            from handlers.admin import start_post_constructor
            await start_post_constructor(mock_message, mock_state)
            
            mock_message.answer.assert_called_with("✍️ Введите текст поста")
            mock_state.set_state.assert_called_once_with(PostConstructor.waiting_for_text)
    
    @pytest.mark.asyncio
    async def test_get_post_text_valid(self, mock_message, mock_state):
        """Test post text input with valid text."""
        mock_message.text = "Valid post text"
        mock_state.update_data = AsyncMock()
        
        with patch('handlers.admin.validate_post_text', return_value=True):
            from handlers.admin import get_post_text
            await get_post_text(mock_message, mock_state)
            
            mock_state.update_data.assert_called_once_with(post_text="Valid post text")
            mock_message.answer.assert_called()
            mock_state.set_state.assert_called_once_with(PostConstructor.waiting_for_buttons_count)
    
    @pytest.mark.asyncio
    async def test_get_post_text_invalid(self, mock_message, mock_state):
        """Test post text input with invalid text."""
        mock_message.text = "A" * 5000  # Too long
        
        with patch('handlers.admin.validate_post_text', return_value=False):
            from handlers.admin import get_post_text
            await get_post_text(mock_message, mock_state)
            
            mock_message.answer.assert_called_with("❌ Текст поста слишком длинный. Максимум 4096 символов.")


class TestValidation:
    """Test validation functions."""
    
    def test_validate_phone(self):
        """Test phone validation."""
        assert validate_phone("+79123456789") == True
        assert validate_phone("79123456789") == True
        assert validate_phone("123") == False
        assert validate_phone("") == False
    
    def test_validate_email(self):
        """Test email validation."""
        assert validate_email("test@example.com") == True
        assert validate_email("invalid-email") == False
        assert validate_email("") == False
    
    def test_validate_name(self):
        """Test name validation."""
        assert validate_name("John Doe") == True
        assert validate_name("Мария Иванова") == True
        assert validate_name("A") == False  # Too short
        assert validate_name("") == False



