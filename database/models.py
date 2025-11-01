import uuid
import datetime as dt
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, asdict
from enum import Enum


class BookingStatus(str, Enum):
    """Booking status enumeration."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


@dataclass
class Booking:
    """Booking data model."""
    id: str
    user_id: int
    username: Optional[str]
    date: str
    time: str
    datetime: dt.datetime
    context: str
    status: BookingStatus
    phone: Optional[str] = None
    email: Optional[str] = None
    name: Optional[str] = None
    created_at: Optional[dt.datetime] = None
    updated_at: Optional[dt.datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = asdict(self)
        data['datetime'] = self.datetime.isoformat()
        if self.created_at:
            data['created_at'] = self.created_at.isoformat()
        if self.updated_at:
            data['updated_at'] = self.updated_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Booking':
        """Create from dictionary."""
        # Parse datetime fields
        if isinstance(data.get('datetime'), str):
            data['datetime'] = dt.datetime.fromisoformat(data['datetime'])
        if isinstance(data.get('created_at'), str):
            data['created_at'] = dt.datetime.fromisoformat(data['created_at'])
        if isinstance(data.get('updated_at'), str):
            data['updated_at'] = dt.datetime.fromisoformat(data['updated_at'])
        
        return cls(**data)


@dataclass
class Post:
    """Post data model."""
    id: str
    text: str
    buttons: List[Dict[str, str]]
    is_pinned: bool = False
    created_at: Optional[dt.datetime] = None
    updated_at: Optional[dt.datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = asdict(self)
        if self.created_at:
            data['created_at'] = self.created_at.isoformat()
        if self.updated_at:
            data['updated_at'] = self.updated_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Post':
        """Create from dictionary."""
        # Parse datetime fields
        if isinstance(data.get('created_at'), str):
            data['created_at'] = dt.datetime.fromisoformat(data['created_at'])
        if isinstance(data.get('updated_at'), str):
            data['updated_at'] = dt.datetime.fromisoformat(data['updated_at'])
        
        return cls(**data)



