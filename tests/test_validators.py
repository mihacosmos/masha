import pytest
from utils.validators import (
    validate_phone, validate_email, validate_name, validate_post_text,
    validate_button_text, validate_url, sanitize_input, format_phone
)


class TestPhoneValidation:
    """Test phone number validation."""
    
    def test_valid_phone_numbers(self):
        """Test valid phone numbers."""
        valid_phones = [
            "+79123456789",
            "79123456789",
            "89123456789",
            "1234567890",
            "+1234567890"
        ]
        for phone in valid_phones:
            assert validate_phone(phone) == True, f"Phone {phone} should be valid"
    
    def test_invalid_phone_numbers(self):
        """Test invalid phone numbers."""
        invalid_phones = [
            "",
            "123",
            "abc",
            "+",
            "12345678901234567890",  # Too long
            "invalid-phone"
        ]
        for phone in invalid_phones:
            assert validate_phone(phone) == False, f"Phone {phone} should be invalid"


class TestEmailValidation:
    """Test email validation."""
    
    def test_valid_emails(self):
        """Test valid email addresses."""
        valid_emails = [
            "test@example.com",
            "user.name@domain.co.uk",
            "user+tag@example.org",
            "user123@test-domain.com"
        ]
        for email in valid_emails:
            assert validate_email(email) == True, f"Email {email} should be valid"
    
    def test_invalid_emails(self):
        """Test invalid email addresses."""
        invalid_emails = [
            "",
            "invalid-email",
            "@example.com",
            "user@",
            "user@.com",
            "user..name@example.com"
        ]
        for email in invalid_emails:
            assert validate_email(email) == False, f"Email {email} should be invalid"


class TestNameValidation:
    """Test name validation."""
    
    def test_valid_names(self):
        """Test valid names."""
        valid_names = [
            "John Doe",
            "Мария Иванова",
            "Jean-Pierre",
            "O'Connor",
            "Анна-Мария"
        ]
        for name in valid_names:
            assert validate_name(name) == True, f"Name {name} should be valid"
    
    def test_invalid_names(self):
        """Test invalid names."""
        invalid_names = [
            "",
            "A",  # Too short
            "A" * 51,  # Too long
            "John123",  # Contains numbers
            "John@Doe",  # Contains special characters
            "John_Doe"  # Contains underscore
        ]
        for name in invalid_names:
            assert validate_name(name) == False, f"Name {name} should be invalid"


class TestTextValidation:
    """Test text validation."""
    
    def test_post_text_validation(self):
        """Test post text validation."""
        # Valid text
        assert validate_post_text("Short text") == True
        assert validate_post_text("A" * 4096) == True
        
        # Invalid text
        assert validate_post_text("") == False
        assert validate_post_text("A" * 4097) == False
    
    def test_button_text_validation(self):
        """Test button text validation."""
        # Valid text
        assert validate_button_text("Button") == True
        assert validate_button_text("A" * 64) == True
        
        # Invalid text
        assert validate_button_text("") == False
        assert validate_button_text("A" * 65) == False


class TestURLValidation:
    """Test URL validation."""
    
    def test_valid_urls(self):
        """Test valid URLs."""
        valid_urls = [
            "https://example.com",
            "http://test.org",
            "https://subdomain.example.com/path",
            "http://example.com:8080/path?param=value"
        ]
        for url in valid_urls:
            assert validate_url(url) == True, f"URL {url} should be valid"
    
    def test_invalid_urls(self):
        """Test invalid URLs."""
        invalid_urls = [
            "",
            "not-a-url",
            "ftp://example.com",
            "example.com",
            "https://"
        ]
        for url in invalid_urls:
            assert validate_url(url) == False, f"URL {url} should be invalid"


class TestInputSanitization:
    """Test input sanitization."""
    
    def test_sanitize_input(self):
        """Test input sanitization."""
        test_cases = [
            ("<script>alert('xss')</script>", "scriptalert('xss')/script"),
            ("Normal text", "Normal text"),
            ("Text with 'quotes'", "Text with quotes"),
            ("Text with \"double quotes\"", "Text with double quotes"),
            ("", ""),
            ("   whitespace   ", "whitespace")
        ]
        
        for input_text, expected in test_cases:
            result = sanitize_input(input_text)
            assert result == expected, f"Input '{input_text}' should be sanitized to '{expected}'"


class TestPhoneFormatting:
    """Test phone number formatting."""
    
    def test_format_phone(self):
        """Test phone number formatting."""
        test_cases = [
            ("79123456789", "+7 (912) 345-67-89"),
            ("89123456789", "+7 (912) 345-67-89"),
            ("1234567890", "+1234567890"),
            ("+79123456789", "+7 (912) 345-67-89"),
            ("", "")
        ]
        
        for input_phone, expected in test_cases:
            result = format_phone(input_phone)
            assert result == expected, f"Phone '{input_phone}' should be formatted as '{expected}'"



