"""Unit tests for the UserConfig data model."""

import pytest
from datetime import datetime
from src.models import UserConfig, ValidationResult


class TestUserConfigCreate:
    """Tests for UserConfig.create() class method."""
    
    def test_create_sets_all_fields(self):
        """Test that create() sets all required fields correctly."""
        user_id = "user123"
        sheet_link = "https://docs.google.com/spreadsheets/d/1234567890abcdefghijklmnopqrstuvwxyzABCDEF"
        
        config = UserConfig.create(user_id, sheet_link)
        
        assert config.user_id == user_id
        assert config.sheet_link == sheet_link
        assert isinstance(config.authorized_at, datetime)
    
    def test_create_sets_current_timestamp(self):
        """Test that create() sets timestamp to current time."""
        sheet_link = "https://docs.google.com/spreadsheets/d/1234567890abcdefghijklmnopqrstuvwxyzABCDEF"
        before = datetime.now()
        config = UserConfig.create("user123", sheet_link)
        after = datetime.now()
        
        assert before <= config.authorized_at <= after


class TestUserConfigValidate:
    """Tests for UserConfig.validate() method."""
    
    def test_validate_valid_config(self):
        """Test that a valid config passes validation."""
        sheet_link = "https://docs.google.com/spreadsheets/d/1234567890abcdefghijklmnopqrstuvwxyzABCDEF"
        config = UserConfig.create("user123", sheet_link)
        result = config.validate()
        
        assert result.is_valid is True
        assert len(result.errors) == 0
    
    def test_validate_accepts_sheet_link_with_path(self):
        """Test that sheet link with additional path is accepted."""
        sheet_link = "https://docs.google.com/spreadsheets/d/1234567890abcdefghijklmnopqrstuvwxyzABCDEF/edit#gid=0"
        config = UserConfig.create("user123", sheet_link)
        result = config.validate()
        
        assert result.is_valid is True
    
    def test_validate_accepts_sheet_link_with_underscores_and_hyphens(self):
        """Test that sheet link with underscores and hyphens in ID is accepted."""
        sheet_link = "https://docs.google.com/spreadsheets/d/abc_123-def_456-ghi_789-jkl_012-mno_345-pqr"
        config = UserConfig.create("user123", sheet_link)
        result = config.validate()
        
        assert result.is_valid is True
    
    def test_validate_rejects_empty_sheet_link(self):
        """Test that empty sheet link is rejected."""
        config = UserConfig.create("user123", "")
        result = config.validate()
        
        assert result.is_valid is False
        assert any("sheet link" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_rejects_invalid_url_format(self):
        """Test that invalid URL formats are rejected."""
        invalid_links = [
            "not-a-url",
            "http://example.com",
            "https://example.com",
            "https://google.com/spreadsheets/d/123",
            "ftp://docs.google.com/spreadsheets/d/123",
        ]
        
        for link in invalid_links:
            config = UserConfig.create("user123", link)
            result = config.validate()
            
            assert result.is_valid is False, f"Should reject link: {link}"
            assert any("google sheets" in error.lower() or "url" in error.lower() for error in result.errors)
    
    def test_validate_rejects_http_instead_of_https(self):
        """Test that HTTP (non-secure) links are rejected."""
        sheet_link = "http://docs.google.com/spreadsheets/d/1234567890abcdefghijklmnopqrstuvwxyzABCDEF"
        config = UserConfig.create("user123", sheet_link)
        result = config.validate()
        
        assert result.is_valid is False
        assert any("google sheets" in error.lower() or "url" in error.lower() for error in result.errors)
    
    def test_validate_rejects_empty_user_id(self):
        """Test that empty user_id is rejected."""
        sheet_link = "https://docs.google.com/spreadsheets/d/1234567890abcdefghijklmnopqrstuvwxyzABCDEF"
        config = UserConfig.create("", sheet_link)
        result = config.validate()
        
        assert result.is_valid is False
        assert any("user id" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_multiple_errors(self):
        """Test that multiple validation errors are collected."""
        config = UserConfig.create("", "invalid-url")
        result = config.validate()
        
        assert result.is_valid is False
        assert len(result.errors) >= 2  # user_id and sheet_link
