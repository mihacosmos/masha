import aiosqlite
import json
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime as dt
from contextlib import asynccontextmanager

from .models import Booking, BookingStatus, Post
from config.settings import settings

logger = logging.getLogger(__name__)


class Database:
    """SQLite database manager."""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or settings.database_url.replace("sqlite:///", "")
    
    async def init_db(self):
        """Initialize database tables."""
        async with aiosqlite.connect(self.db_path) as db:
            # Bookings table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    datetime TEXT NOT NULL,
                    context TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    phone TEXT,
                    email TEXT,
                    name TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Posts table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS posts (
                    id TEXT PRIMARY KEY,
                    text TEXT NOT NULL,
                    buttons TEXT NOT NULL,
                    is_pinned BOOLEAN DEFAULT FALSE,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes
            await db.execute("CREATE INDEX IF NOT EXISTS idx_bookings_date ON bookings(date)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_bookings_user_id ON bookings(user_id)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(status)")
            
            await db.commit()
            logger.info("Database initialized successfully")
    
    @asynccontextmanager
    async def get_connection(self):
        """Get database connection context manager."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            yield db
    
    # Booking methods
    async def create_booking(self, booking: Booking) -> Booking:
        """Create a new booking."""
        booking.created_at = dt.now()
        booking.updated_at = dt.now()
        
        async with self.get_connection() as db:
            await db.execute("""
                INSERT INTO bookings (id, user_id, username, date, time, datetime, context, 
                                    status, phone, email, name, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                booking.id, booking.user_id, booking.username, booking.date, booking.time,
                booking.datetime.isoformat(), booking.context, booking.status.value,
                booking.phone, booking.email, booking.name,
                booking.created_at.isoformat(), booking.updated_at.isoformat()
            ))
            await db.commit()
        
        logger.info(f"Created booking {booking.id} for user {booking.user_id}")
        return booking
    
    async def get_booking(self, booking_id: str) -> Optional[Booking]:
        """Get booking by ID."""
        async with self.get_connection() as db:
            async with db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return self._row_to_booking(dict(row))
        return None
    
    async def get_bookings_by_date(self, date: str) -> List[Booking]:
        """Get all bookings for a specific date."""
        async with self.get_connection() as db:
            async with db.execute("SELECT * FROM bookings WHERE date = ? ORDER BY time", (date,)) as cursor:
                rows = await cursor.fetchall()
                return [self._row_to_booking(dict(row)) for row in rows]
    
    async def get_user_bookings(self, user_id: int) -> List[Booking]:
        """Get all bookings for a specific user."""
        async with self.get_connection() as db:
            async with db.execute("SELECT * FROM bookings WHERE user_id = ? ORDER BY datetime DESC", (user_id,)) as cursor:
                rows = await cursor.fetchall()
                return [self._row_to_booking(dict(row)) for row in rows]
    
    async def update_booking(self, booking: Booking) -> Booking:
        """Update existing booking."""
        booking.updated_at = dt.now()
        
        async with self.get_connection() as db:
            await db.execute("""
                UPDATE bookings SET 
                    status = ?, phone = ?, email = ?, name = ?, updated_at = ?
                WHERE id = ?
            """, (
                booking.status.value, booking.phone, booking.email, booking.name,
                booking.updated_at.isoformat(), booking.id
            ))
            await db.commit()
        
        logger.info(f"Updated booking {booking.id}")
        return booking
    
    async def delete_booking(self, booking_id: str) -> bool:
        """Delete booking by ID."""
        async with self.get_connection() as db:
            cursor = await db.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
            await db.commit()
            return cursor.rowcount > 0
    
    async def get_bookings_count_by_date(self, date: str) -> int:
        """Get count of bookings for a specific date."""
        async with self.get_connection() as db:
            async with db.execute("SELECT COUNT(*) as count FROM bookings WHERE date = ?", (date,)) as cursor:
                row = await cursor.fetchone()
                return row['count'] if row else 0
    
    # Post methods
    async def create_post(self, post: Post) -> Post:
        """Create a new post."""
        post.created_at = dt.now()
        post.updated_at = dt.now()
        
        async with self.get_connection() as db:
            await db.execute("""
                INSERT INTO posts (id, text, buttons, is_pinned, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                post.id, post.text, json.dumps(post.buttons), post.is_pinned,
                post.created_at.isoformat(), post.updated_at.isoformat()
            ))
            await db.commit()
        
        logger.info(f"Created post {post.id}")
        return post
    
    async def get_post(self, post_id: str) -> Optional[Post]:
        """Get post by ID."""
        async with self.get_connection() as db:
            async with db.execute("SELECT * FROM posts WHERE id = ?", (post_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return self._row_to_post(dict(row))
        return None
    
    async def get_pinned_posts(self) -> List[Post]:
        """Get all pinned posts."""
        async with self.get_connection() as db:
            async with db.execute("SELECT * FROM posts WHERE is_pinned = TRUE ORDER BY created_at DESC") as cursor:
                rows = await cursor.fetchall()
                return [self._row_to_post(dict(row)) for row in rows]
    
    # Helper methods
    def _row_to_booking(self, row: Dict[str, Any]) -> Booking:
        """Convert database row to Booking object."""
        return Booking(
            id=row['id'],
            user_id=row['user_id'],
            username=row['username'],
            date=row['date'],
            time=row['time'],
            datetime=dt.fromisoformat(row['datetime']),
            context=row['context'],
            status=BookingStatus(row['status']),
            phone=row['phone'],
            email=row['email'],
            name=row['name'],
            created_at=dt.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=dt.fromisoformat(row['updated_at']) if row['updated_at'] else None
        )
    
    def _row_to_post(self, row: Dict[str, Any]) -> Post:
        """Convert database row to Post object."""
        return Post(
            id=row['id'],
            text=row['text'],
            buttons=json.loads(row['buttons']),
            is_pinned=bool(row['is_pinned']),
            created_at=dt.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=dt.fromisoformat(row['updated_at']) if row['updated_at'] else None
        )


# Global database instance
db = Database()



