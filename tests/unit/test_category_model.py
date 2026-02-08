"""Unit tests for the Category data model."""

import pytest
from datetime import datetime
from src.models import Category, ValidationResult


class TestCategoryCreate:
    """Tests for Category.create() class method."""
    
    def test_create_generates_unique_id(self):
        """Test that create() generates a unique UUID for each category."""
        category1 = Category.create("user123", "Food")
        category2 = Category.create("user123", "Food")
        
        assert category1.id != category2.id
        assert len(category1.id) == 36  # UUID format
    
    def test_create_sets_all_fields(self):
        """Test that create() sets all required fields correctly."""
        user_id = "user123"
        name = "Food"
        
        category = Category.create(user_id, name)
        
        assert category.user_id == user_id
        assert category.name == name
        assert isinstance(category.created_at, datetime)
    
    def test_create_sets_current_timestamp(self):
        """Test that create() sets timestamp to current time."""
        before = datetime.now()
        category = Category.create("user123", "Food")
        after = datetime.now()
        
        assert before <= category.created_at <= after


class TestCategoryValidate:
    """Tests for Category.validate() method."""
    
    def test_validate_valid_category(self):
        """Test that a valid category passes validation."""
        category = Category.create("user123", "Food")
        result = category.validate()
        
        assert result.is_valid is True
        assert len(result.errors) == 0
    
    def test_validate_accepts_alphanumeric_name(self):
        """Test that alphanumeric category names are accepted."""
        category = Category.create("user123", "Food123")
        result = category.validate()
        
        assert result.is_valid is True
    
    def test_validate_accepts_name_with_spaces(self):
        """Test that category names with spaces are accepted."""
        category = Category.create("user123", "Dining Out")
        result = category.validate()
        
        assert result.is_valid is True
    
    def test_validate_accepts_name_with_hyphens(self):
        """Test that category names with hyphens are accepted."""
        category = Category.create("user123", "Work-Related")
        result = category.validate()
        
        assert result.is_valid is True
    
    def test_validate_accepts_name_with_underscores(self):
        """Test that category names with underscores are accepted."""
        category = Category.create("user123", "Home_Expenses")
        result = category.validate()
        
        assert result.is_valid is True
    
    def test_validate_rejects_empty_name(self):
        """Test that empty category name is rejected."""
        category = Category.create("user123", "")
        result = category.validate()
        
        assert result.is_valid is False
        assert any("name" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_rejects_whitespace_only_name(self):
        """Test that whitespace-only category name is rejected."""
        category = Category.create("user123", "   ")
        result = category.validate()
        
        assert result.is_valid is False
        assert any("name" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_rejects_name_over_50_chars(self):
        """Test that category name over 50 characters is rejected."""
        long_name = "a" * 51
        category = Category.create("user123", long_name)
        result = category.validate()
        
        assert result.is_valid is False
        assert any("name" in error.lower() and "50" in error for error in result.errors)
    
    def test_validate_accepts_name_exactly_50_chars(self):
        """Test that category name with exactly 50 characters is accepted."""
        name = "a" * 50
        category = Category.create("user123", name)
        result = category.validate()
        
        assert result.is_valid is True
    
    def test_validate_rejects_special_characters(self):
        """Test that category names with special characters are rejected."""
        invalid_names = ["Food@Home", "Work#1", "Test$Category", "Food&Drink", "Test%"]
        
        for name in invalid_names:
            category = Category.create("user123", name)
            result = category.validate()
            
            assert result.is_valid is False, f"Should reject name: {name}"
            assert any("character" in error.lower() or "letters" in error.lower() for error in result.errors)
    
    def test_validate_rejects_empty_user_id(self):
        """Test that empty user_id is rejected."""
        category = Category.create("", "Food")
        result = category.validate()
        
        assert result.is_valid is False
        assert any("user id" in error.lower() and "empty" in error.lower() for error in result.errors)
