import pytest
import asyncio
import tempfile
import os
from datetime import datetime
from database.database import Database
from database.models import Booking, BookingStatus, Post


@pytest.fixture
async def temp_db():
    """Create temporary database for testing."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    db = Database(db_path)
    await db.init_db()
    yield db
    
    # Cleanup
    os.unlink(db_path)


@pytest.fixture
def sample_booking():
    """Create sample booking for testing."""
    return Booking(
        id="test-booking-id",
        user_id=12345,
        username="testuser",
        date="2025-12-27",
        time="12:00",
        datetime=datetime(2025, 12, 27, 12, 0),
        context="meet",
        status=BookingStatus.PENDING,
        phone="+79123456789",
        email="test@example.com",
        name="Test User"
    )


@pytest.fixture
def sample_post():
    """Create sample post for testing."""
    return Post(
        id="test-post-id",
        text="Test post text",
        buttons=[{"text": "Test Button", "url": "https://example.com"}],
        is_pinned=False
    )


class TestDatabase:
    """Test database operations."""
    
    @pytest.mark.asyncio
    async def test_init_db(self, temp_db):
        """Test database initialization."""
        # Database should be initialized without errors
        assert temp_db is not None
    
    @pytest.mark.asyncio
    async def test_create_booking(self, temp_db, sample_booking):
        """Test booking creation."""
        created_booking = await temp_db.create_booking(sample_booking)
        
        assert created_booking.id == sample_booking.id
        assert created_booking.user_id == sample_booking.user_id
        assert created_booking.created_at is not None
        assert created_booking.updated_at is not None
    
    @pytest.mark.asyncio
    async def test_get_booking(self, temp_db, sample_booking):
        """Test booking retrieval."""
        await temp_db.create_booking(sample_booking)
        retrieved_booking = await temp_db.get_booking(sample_booking.id)
        
        assert retrieved_booking is not None
        assert retrieved_booking.id == sample_booking.id
        assert retrieved_booking.user_id == sample_booking.user_id
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_booking(self, temp_db):
        """Test retrieval of nonexistent booking."""
        booking = await temp_db.get_booking("nonexistent-id")
        assert booking is None
    
    @pytest.mark.asyncio
    async def test_update_booking(self, temp_db, sample_booking):
        """Test booking update."""
        await temp_db.create_booking(sample_booking)
        
        # Update booking
        sample_booking.status = BookingStatus.CONFIRMED
        sample_booking.phone = "+79999999999"
        updated_booking = await temp_db.update_booking(sample_booking)
        
        assert updated_booking.status == BookingStatus.CONFIRMED
        assert updated_booking.phone == "+79999999999"
        assert updated_booking.updated_at > sample_booking.created_at
    
    @pytest.mark.asyncio
    async def test_get_bookings_by_date(self, temp_db, sample_booking):
        """Test getting bookings by date."""
        await temp_db.create_booking(sample_booking)
        
        # Create another booking for different date
        other_booking = Booking(
            id="other-booking-id",
            user_id=54321,
            username="otheruser",
            date="2025-12-28",
            time="10:00",
            datetime=datetime(2025, 12, 28, 10, 0),
            context="meet",
            status=BookingStatus.PENDING
        )
        await temp_db.create_booking(other_booking)
        
        # Get bookings for specific date
        bookings = await temp_db.get_bookings_by_date("2025-12-27")
        
        assert len(bookings) == 1
        assert bookings[0].id == sample_booking.id
    
    @pytest.mark.asyncio
    async def test_get_user_bookings(self, temp_db, sample_booking):
        """Test getting user bookings."""
        await temp_db.create_booking(sample_booking)
        
        # Create another booking for different user
        other_booking = Booking(
            id="other-booking-id",
            user_id=54321,
            username="otheruser",
            date="2025-12-28",
            time="10:00",
            datetime=datetime(2025, 12, 28, 10, 0),
            context="meet",
            status=BookingStatus.PENDING
        )
        await temp_db.create_booking(other_booking)
        
        # Get bookings for specific user
        user_bookings = await temp_db.get_user_bookings(12345)
        
        assert len(user_bookings) == 1
        assert user_bookings[0].id == sample_booking.id
    
    @pytest.mark.asyncio
    async def test_get_bookings_count_by_date(self, temp_db, sample_booking):
        """Test getting bookings count by date."""
        # Initially no bookings
        count = await temp_db.get_bookings_count_by_date("2025-12-27")
        assert count == 0
        
        # Create booking
        await temp_db.create_booking(sample_booking)
        
        # Check count
        count = await temp_db.get_bookings_count_by_date("2025-12-27")
        assert count == 1
    
    @pytest.mark.asyncio
    async def test_delete_booking(self, temp_db, sample_booking):
        """Test booking deletion."""
        await temp_db.create_booking(sample_booking)
        
        # Delete booking
        deleted = await temp_db.delete_booking(sample_booking.id)
        assert deleted == True
        
        # Verify deletion
        booking = await temp_db.get_booking(sample_booking.id)
        assert booking is None
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_booking(self, temp_db):
        """Test deletion of nonexistent booking."""
        deleted = await temp_db.delete_booking("nonexistent-id")
        assert deleted == False


class TestPostOperations:
    """Test post operations."""
    
    @pytest.mark.asyncio
    async def test_create_post(self, temp_db, sample_post):
        """Test post creation."""
        created_post = await temp_db.create_post(sample_post)
        
        assert created_post.id == sample_post.id
        assert created_post.text == sample_post.text
        assert created_post.created_at is not None
        assert created_post.updated_at is not None
    
    @pytest.mark.asyncio
    async def test_get_post(self, temp_db, sample_post):
        """Test post retrieval."""
        await temp_db.create_post(sample_post)
        retrieved_post = await temp_db.get_post(sample_post.id)
        
        assert retrieved_post is not None
        assert retrieved_post.id == sample_post.id
        assert retrieved_post.text == sample_post.text
    
    @pytest.mark.asyncio
    async def test_get_pinned_posts(self, temp_db, sample_post):
        """Test getting pinned posts."""
        # Create regular post
        await temp_db.create_post(sample_post)
        
        # Create pinned post
        pinned_post = Post(
            id="pinned-post-id",
            text="Pinned post text",
            buttons=[{"text": "Pinned Button", "callback_data": "open_menu"}],
            is_pinned=True
        )
        await temp_db.create_post(pinned_post)
        
        # Get pinned posts
        pinned_posts = await temp_db.get_pinned_posts()
        
        assert len(pinned_posts) == 1
        assert pinned_posts[0].id == pinned_post.id
        assert pinned_posts[0].is_pinned == True



