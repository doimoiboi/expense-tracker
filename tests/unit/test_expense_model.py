"""Unit tests for the Expense data model."""

import pytest
from datetime import datetime
from src.models import Expense, ValidationResult


class TestExpenseCreate:
    """Tests for Expense.create() class method."""
    
    def test_create_generates_unique_id(self):
        """Test that create() generates a unique UUID for each expense."""
        expense1 = Expense.create("user123", 25.50, "Lunch", "Food")
        expense2 = Expense.create("user123", 25.50, "Lunch", "Food")
        
        assert expense1.id != expense2.id
        assert len(expense1.id) == 36  # UUID format
    
    def test_create_sets_all_fields(self):
        """Test that create() sets all required fields correctly."""
        user_id = "user123"
        amount = 25.50
        description = "Lunch at cafe"
        category = "Food"
        
        expense = Expense.create(user_id, amount, description, category)
        
        assert expense.user_id == user_id
        assert expense.amount == amount
        assert expense.description == description
        assert expense.category == category
        assert expense.sync_status == 'pending'
        assert isinstance(expense.timestamp, datetime)
        assert isinstance(expense.created_at, datetime)
    
    def test_create_sets_pending_sync_status(self):
        """Test that newly created expenses have pending sync status."""
        expense = Expense.create("user123", 10.00, "Test", "Test")
        assert expense.sync_status == 'pending'
    
    def test_create_sets_current_timestamp(self):
        """Test that create() sets timestamp to current time."""
        before = datetime.now()
        expense = Expense.create("user123", 10.00, "Test", "Test")
        after = datetime.now()
        
        assert before <= expense.timestamp <= after
        assert before <= expense.created_at <= after


class TestExpenseValidate:
    """Tests for Expense.validate() method."""
    
    def test_validate_valid_expense(self):
        """Test that a valid expense passes validation."""
        expense = Expense.create("user123", 25.50, "Lunch", "Food")
        result = expense.validate()
        
        assert result.is_valid is True
        assert len(result.errors) == 0
    
    def test_validate_rejects_zero_amount(self):
        """Test that zero amount is rejected."""
        expense = Expense.create("user123", 0, "Test", "Test")
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("positive" in error.lower() for error in result.errors)
    
    def test_validate_rejects_negative_amount(self):
        """Test that negative amount is rejected."""
        expense = Expense.create("user123", -10.50, "Test", "Test")
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("positive" in error.lower() for error in result.errors)
    
    def test_validate_rejects_empty_description(self):
        """Test that empty description is rejected."""
        expense = Expense.create("user123", 10.00, "", "Test")
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("description" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_rejects_whitespace_only_description(self):
        """Test that whitespace-only description is rejected."""
        expense = Expense.create("user123", 10.00, "   ", "Test")
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("description" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_rejects_description_over_200_chars(self):
        """Test that description over 200 characters is rejected."""
        long_description = "a" * 201
        expense = Expense.create("user123", 10.00, long_description, "Test")
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("description" in error.lower() and "200" in error for error in result.errors)
    
    def test_validate_accepts_description_exactly_200_chars(self):
        """Test that description with exactly 200 characters is accepted."""
        description = "a" * 200
        expense = Expense.create("user123", 10.00, description, "Test")
        result = expense.validate()
        
        assert result.is_valid is True
    
    def test_validate_rejects_empty_category(self):
        """Test that empty category is rejected."""
        expense = Expense.create("user123", 10.00, "Test", "")
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("category" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_rejects_category_over_50_chars(self):
        """Test that category over 50 characters is rejected."""
        long_category = "a" * 51
        expense = Expense.create("user123", 10.00, "Test", long_category)
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("category" in error.lower() and "50" in error for error in result.errors)
    
    def test_validate_accepts_category_exactly_50_chars(self):
        """Test that category with exactly 50 characters is accepted."""
        category = "a" * 50
        expense = Expense.create("user123", 10.00, "Test", category)
        result = expense.validate()
        
        assert result.is_valid is True
    
    def test_validate_rejects_empty_user_id(self):
        """Test that empty user_id is rejected."""
        expense = Expense.create("", 10.00, "Test", "Test")
        result = expense.validate()
        
        assert result.is_valid is False
        assert any("user id" in error.lower() and "empty" in error.lower() for error in result.errors)
    
    def test_validate_multiple_errors(self):
        """Test that multiple validation errors are collected."""
        expense = Expense.create("", -10.00, "", "")
        result = expense.validate()
        
        assert result.is_valid is False
        assert len(result.errors) >= 4  # user_id, amount, description, category


class TestExpenseToSheetRow:
    """Tests for Expense.to_sheet_row() method."""
    
    def test_to_sheet_row_format(self):
        """Test that to_sheet_row() returns correct format."""
        expense = Expense.create("user123", 25.50, "Lunch at cafe", "Food")
        row = expense.to_sheet_row()
        
        assert isinstance(row, tuple)
        assert len(row) == 5
    
    def test_to_sheet_row_column_order(self):
        """Test that to_sheet_row() returns columns in correct order."""
        expense = Expense.create("user123", 25.50, "Lunch at cafe", "Food")
        date_str, time_str, category, amount, description = expense.to_sheet_row()
        
        # Verify types and values
        assert isinstance(date_str, str)
        assert isinstance(time_str, str)
        assert category == "Food"
        assert amount == 25.50
        assert description == "Lunch at cafe"
    
    def test_to_sheet_row_date_format(self):
        """Test that date is formatted as YYYY-MM-DD."""
        expense = Expense.create("user123", 25.50, "Test", "Test")
        date_str, _, _, _, _ = expense.to_sheet_row()
        
        # Check format YYYY-MM-DD
        assert len(date_str) == 10
        assert date_str[4] == '-'
        assert date_str[7] == '-'
        
        # Verify it's a valid date
        datetime.strptime(date_str, '%Y-%m-%d')
    
    def test_to_sheet_row_time_format(self):
        """Test that time is formatted as HH:MM:SS."""
        expense = Expense.create("user123", 25.50, "Test", "Test")
        _, time_str, _, _, _ = expense.to_sheet_row()
        
        # Check format HH:MM:SS
        assert len(time_str) == 8
        assert time_str[2] == ':'
        assert time_str[5] == ':'
        
        # Verify it's a valid time
        datetime.strptime(time_str, '%H:%M:%S')
    
    def test_to_sheet_row_preserves_data(self):
        """Test that to_sheet_row() preserves all expense data."""
        amount = 123.45
        description = "Test expense with special chars: $@#"
        category = "Test Category"
        
        expense = Expense.create("user123", amount, description, category)
        _, _, row_category, row_amount, row_description = expense.to_sheet_row()
        
        assert row_category == category
        assert row_amount == amount
        assert row_description == description
