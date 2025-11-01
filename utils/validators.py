import re
from typing import Optional


def validate_phone(phone: str) -> bool:
    """Validate phone number format."""
    if not phone:
        return False
    
    # Remove all non-digit characters except +
    cleaned = re.sub(r'[^\d+]', '', phone)
    
    # Check if it starts with + and has 10-15 digits
    if cleaned.startswith('+'):
        digits = cleaned[1:]
        return len(digits) >= 10 and len(digits) <= 15 and digits.isdigit()
    
    # Check if it's just digits (10-15 digits)
    return len(cleaned) >= 10 and len(cleaned) <= 15 and cleaned.isdigit()


def validate_email(email: str) -> bool:
    """Validate email format."""
    if not email:
        return False
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_name(name: str) -> bool:
    """Validate name format."""
    if not name:
        return False
    
    # Name should be 2-50 characters, contain only letters, spaces, hyphens, and apostrophes
    pattern = r'^[a-zA-Zа-яА-Я\s\-\']{2,50}$'
    return bool(re.match(pattern, name.strip()))


def validate_post_text(text: str) -> bool:
    """Validate post text length."""
    if not text:
        return False
    
    # Telegram message limit is 4096 characters
    return len(text.strip()) <= 4096


def validate_button_text(text: str) -> bool:
    """Validate button text length."""
    if not text:
        return False
    
    # Telegram button text limit is 64 characters
    return len(text.strip()) <= 64


def validate_url(url: str) -> bool:
    """Validate URL format."""
    if not url:
        return False
    
    pattern = r'^https?://[^\s/$.?#].[^\s]*$'
    return bool(re.match(pattern, url))


def sanitize_input(text: str) -> str:
    """Sanitize user input."""
    if not text:
        return ""
    
    # Remove potentially dangerous characters
    sanitized = re.sub(r'[<>"\']', '', text)
    return sanitized.strip()


def format_phone(phone: str) -> str:
    """Format phone number for display."""
    if not phone:
        return ""
    
    # Remove all non-digit characters
    digits = re.sub(r'[^\d]', '', phone)
    
    if len(digits) == 11 and digits.startswith('7'):
        # Russian format: +7 (XXX) XXX-XX-XX
        return f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"
    elif len(digits) == 10:
        # Assume Russian number without country code
        return f"+7 ({digits[0:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:10]}"
    else:
        # Return as is with + prefix if not present
        return f"+{digits}" if not phone.startswith('+') else phone



