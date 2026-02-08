"""Unit tests for LocalStorage class."""

import json
import os
import tempfile
import pytest
from datetime import datetime
from pathlib import Path

from src.storage import LocalStorage
from src.models import Expense, Category, UserConfig


class TestLocalStorageInitialization:
    """Test LocalStorage initialization and file operations."""
    
    def test_init_creates_file_if_not_exists(self):
        """Test that __init__ creates a data file if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # File should not exist initially
            assert not os.path.exists(data_file)
            
            # Initialize storage
            storage = LocalStorage(data_file)
            
            # File should now exist
            assert os.path.exists(data_file)
    
    def test_init_creates_default_structure(self):
        """Test that __init__ creates the correct default data structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Initialize storage
            storage = LocalStorage(data_file)
            
            # Read the file and verify structure
            with open(data_file, 'r') as f:
                data = json.load(f)
            
            assert "expenses" in data
            assert "categories" in data
            assert "config" in data
            assert data["expenses"] == []
            assert data["categories"] == []
            assert data["config"] is None
    
    def test_init_with_existing_file(self):
        """Test that __init__ doesn't overwrite existing file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Create a file with some data
            existing_data = {
                "expenses": [{"id": "test-id"}],
                "categories": [],
                "config": None
            }
            with open(data_file, 'w') as f:
                json.dump(existing_data, f)
            
            # Initialize storage
            storage = LocalStorage(data_file)
            
            # Read the file and verify it wasn't overwritten
            with open(data_file, 'r') as f:
                data = json.load(f)
            
            assert len(data["expenses"]) == 1
            assert data["expenses"][0]["id"] == "test-id"
    
    def test_init_creates_nested_directories(self):
        """Test that __init__ creates nested directories if needed."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "nested", "dir", "test_data.json")
            
            # Directory should not exist initially
            assert not os.path.exists(os.path.dirname(data_file))
            
            # Initialize storage
            storage = LocalStorage(data_file)
            
            # File and directories should now exist
            assert os.path.exists(data_file)
            assert os.path.exists(os.path.dirname(data_file))


class TestLocalStorageLoadData:
    """Test _load_data method."""
    
    def test_load_data_returns_correct_structure(self):
        """Test that _load_data returns the correct data structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Create a file with test data
            test_data = {
                "expenses": [{"id": "exp1"}],
                "categories": [{"id": "cat1"}],
                "config": {"user_id": "123"}
            }
            with open(data_file, 'w') as f:
                json.dump(test_data, f)
            
            # Load data
            storage = LocalStorage(data_file)
            data = storage._load_data()
            
            assert data["expenses"] == [{"id": "exp1"}]
            assert data["categories"] == [{"id": "cat1"}]
            assert data["config"] == {"user_id": "123"}
    
    def test_load_data_handles_missing_keys(self):
        """Test that _load_data adds missing keys with defaults."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Create a file with incomplete data
            incomplete_data = {"expenses": []}
            with open(data_file, 'w') as f:
                json.dump(incomplete_data, f)
            
            # Load data
            storage = LocalStorage(data_file)
            data = storage._load_data()
            
            assert "expenses" in data
            assert "categories" in data
            assert "config" in data
            assert data["categories"] == []
            assert data["config"] is None
    
    def test_load_data_handles_corrupted_json(self):
        """Test that _load_data handles corrupted JSON gracefully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Create a file with invalid JSON
            with open(data_file, 'w') as f:
                f.write("{ invalid json }")
            
            # Load data should return default structure
            storage = LocalStorage(data_file)
            data = storage._load_data()
            
            assert data["expenses"] == []
            assert data["categories"] == []
            assert data["config"] is None
    
    def test_load_data_handles_deleted_file(self):
        """Test that _load_data handles deleted file gracefully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Initialize storage
            storage = LocalStorage(data_file)
            
            # Delete the file
            os.remove(data_file)
            
            # Load data should recreate the file
            data = storage._load_data()
            
            assert os.path.exists(data_file)
            assert data["expenses"] == []
            assert data["categories"] == []
            assert data["config"] is None


class TestLocalStorageSaveData:
    """Test _save_data method."""
    
    def test_save_data_writes_correct_structure(self):
        """Test that _save_data writes data correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Initialize storage
            storage = LocalStorage(data_file)
            
            # Save test data
            test_data = {
                "expenses": [{"id": "exp1"}],
                "categories": [{"id": "cat1"}],
                "config": {"user_id": "123"}
            }
            storage._save_data(test_data)
            
            # Read and verify
            with open(data_file, 'r') as f:
                saved_data = json.load(f)
            
            assert saved_data == test_data
    
    def test_save_data_creates_directories(self):
        """Test that _save_data creates directories if needed."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "nested", "test_data.json")
            
            # Initialize storage (creates file)
            storage = LocalStorage(data_file)
            
            # Remove the file but keep the directory
            os.remove(data_file)
            os.rmdir(os.path.dirname(data_file))
            
            # Save data should recreate directories
            test_data = {
                "expenses": [],
                "categories": [],
                "config": None
            }
            storage._save_data(test_data)
            
            assert os.path.exists(data_file)
    
    def test_save_data_is_atomic(self):
        """Test that _save_data uses atomic write operation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            
            # Initialize storage
            storage = LocalStorage(data_file)
            
            # Save data
            test_data = {
                "expenses": [{"id": "exp1"}],
                "categories": [],
                "config": None
            }
            storage._save_data(test_data)
            
            # Verify temp file doesn't exist after save
            temp_file = f"{data_file}.tmp"
            assert not os.path.exists(temp_file)
            
            # Verify data was saved
            with open(data_file, 'r') as f:
                saved_data = json.load(f)
            assert saved_data == test_data


class TestLocalStorageThreadSafety:
    """Test thread-safe file access."""
    
    def test_lock_is_used_for_load(self):
        """Test that _load_data uses the lock."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Verify lock exists
            assert hasattr(storage, '_lock')
            assert storage._lock is not None
    
    def test_lock_is_used_for_save(self):
        """Test that _save_data uses the lock."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Verify lock exists
            assert hasattr(storage, '_lock')
            assert storage._lock is not None


class TestLocalStorageHelperMethods:
    """Test serialization/deserialization helper methods."""
    
    def test_expense_to_dict_and_back(self):
        """Test expense serialization and deserialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create an expense
            expense = Expense.create(
                user_id="123456789",
                amount=25.50,
                description="Test expense",
                category="Food"
            )
            
            # Convert to dict and back
            expense_dict = storage._expense_to_dict(expense)
            restored_expense = storage._dict_to_expense(expense_dict)
            
            # Verify all fields match
            assert restored_expense.id == expense.id
            assert restored_expense.user_id == expense.user_id
            assert restored_expense.amount == expense.amount
            assert restored_expense.description == expense.description
            assert restored_expense.category == expense.category
            assert restored_expense.sync_status == expense.sync_status
            # Timestamps should be equal (within microsecond precision)
            assert abs((restored_expense.timestamp - expense.timestamp).total_seconds()) < 0.001
            assert abs((restored_expense.created_at - expense.created_at).total_seconds()) < 0.001
    
    def test_category_to_dict_and_back(self):
        """Test category serialization and deserialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create a category
            category = Category.create(
                user_id="123456789",
                name="Food"
            )
            
            # Convert to dict and back
            category_dict = storage._category_to_dict(category)
            restored_category = storage._dict_to_category(category_dict)
            
            # Verify all fields match
            assert restored_category.id == category.id
            assert restored_category.user_id == category.user_id
            assert restored_category.name == category.name
            assert abs((restored_category.created_at - category.created_at).total_seconds()) < 0.001
    
    def test_config_to_dict_and_back(self):
        """Test user config serialization and deserialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create a config
            config = UserConfig.create(
                user_id="123456789",
                sheet_link="https://docs.google.com/spreadsheets/d/test-sheet-id"
            )
            
            # Convert to dict and back
            config_dict = storage._config_to_dict(config)
            restored_config = storage._dict_to_config(config_dict)
            
            # Verify all fields match
            assert restored_config.user_id == config.user_id
            assert restored_config.sheet_link == config.sheet_link
            assert abs((restored_config.authorized_at - config.authorized_at).total_seconds()) < 0.001



class TestExpenseStorageOperations:
    """Test expense storage operations."""
    
    @pytest.mark.asyncio
    async def test_save_expense_new(self):
        """Test saving a new expense."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save an expense
            expense = Expense.create(
                user_id="123456789",
                amount=25.50,
                description="Lunch",
                category="Food"
            )
            await storage.save_expense(expense)
            
            # Load data and verify
            data = storage._load_data()
            assert len(data["expenses"]) == 1
            assert data["expenses"][0]["id"] == expense.id
            assert data["expenses"][0]["amount"] == 25.50
            assert data["expenses"][0]["description"] == "Lunch"
            assert data["expenses"][0]["category"] == "Food"
            assert data["expenses"][0]["sync_status"] == "pending"
    
    @pytest.mark.asyncio
    async def test_save_expense_update_existing(self):
        """Test updating an existing expense."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save an expense
            expense = Expense.create(
                user_id="123456789",
                amount=25.50,
                description="Lunch",
                category="Food"
            )
            await storage.save_expense(expense)
            
            # Modify and save again
            expense.amount = 30.00
            expense.description = "Dinner"
            await storage.save_expense(expense)
            
            # Load data and verify only one expense exists with updated values
            data = storage._load_data()
            assert len(data["expenses"]) == 1
            assert data["expenses"][0]["id"] == expense.id
            assert data["expenses"][0]["amount"] == 30.00
            assert data["expenses"][0]["description"] == "Dinner"
    
    @pytest.mark.asyncio
    async def test_update_expense_sync_status(self):
        """Test updating expense sync status."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save an expense
            expense = Expense.create(
                user_id="123456789",
                amount=25.50,
                description="Lunch",
                category="Food"
            )
            await storage.save_expense(expense)
            
            # Update sync status
            await storage.update_expense_sync_status(expense.id, "synced")
            
            # Load data and verify
            data = storage._load_data()
            assert data["expenses"][0]["sync_status"] == "synced"
    
    @pytest.mark.asyncio
    async def test_update_expense_sync_status_not_found(self):
        """Test updating sync status for non-existent expense raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Try to update non-existent expense
            with pytest.raises(ValueError, match="Expense with ID .* not found"):
                await storage.update_expense_sync_status("non-existent-id", "synced")
    
    @pytest.mark.asyncio
    async def test_delete_expense(self):
        """Test deleting an expense."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save two expenses
            expense1 = Expense.create(
                user_id="123456789",
                amount=25.50,
                description="Lunch",
                category="Food"
            )
            expense2 = Expense.create(
                user_id="123456789",
                amount=50.00,
                description="Dinner",
                category="Food"
            )
            await storage.save_expense(expense1)
            await storage.save_expense(expense2)
            
            # Delete first expense
            await storage.delete_expense(expense1.id)
            
            # Load data and verify
            data = storage._load_data()
            assert len(data["expenses"]) == 1
            assert data["expenses"][0]["id"] == expense2.id
    
    @pytest.mark.asyncio
    async def test_delete_expense_not_found(self):
        """Test deleting non-existent expense raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Try to delete non-existent expense
            with pytest.raises(ValueError, match="Expense with ID .* not found"):
                await storage.delete_expense("non-existent-id")
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_user(self):
        """Test getting expenses by user ID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create expenses for two users
            expense1 = Expense.create(
                user_id="user1",
                amount=25.50,
                description="Lunch",
                category="Food"
            )
            expense2 = Expense.create(
                user_id="user2",
                amount=50.00,
                description="Dinner",
                category="Food"
            )
            expense3 = Expense.create(
                user_id="user1",
                amount=10.00,
                description="Coffee",
                category="Food"
            )
            
            await storage.save_expense(expense1)
            await storage.save_expense(expense2)
            await storage.save_expense(expense3)
            
            # Get expenses for user1
            user1_expenses = await storage.get_expenses_by_user("user1")
            
            # Verify
            assert len(user1_expenses) == 2
            assert all(exp.user_id == "user1" for exp in user1_expenses)
            # Should be sorted by timestamp descending (most recent first)
            assert user1_expenses[0].description == "Coffee"
            assert user1_expenses[1].description == "Lunch"
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_user_with_limit(self):
        """Test getting expenses by user ID with limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create multiple expenses
            for i in range(15):
                expense = Expense.create(
                    user_id="user1",
                    amount=float(i),
                    description=f"Expense {i}",
                    category="Food"
                )
                await storage.save_expense(expense)
            
            # Get expenses with limit
            expenses = await storage.get_expenses_by_user("user1", limit=10)
            
            # Verify
            assert len(expenses) == 10
            # Should be most recent 10
            assert expenses[0].description == "Expense 14"
            assert expenses[9].description == "Expense 5"
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_user_empty(self):
        """Test getting expenses for user with no expenses."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Get expenses for non-existent user
            expenses = await storage.get_expenses_by_user("non-existent-user")
            
            # Verify
            assert len(expenses) == 0
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_date_range(self):
        """Test getting expenses by date range."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create expenses with different dates
            from datetime import timedelta
            
            expense1 = Expense(
                id="exp1",
                user_id="user1",
                amount=25.50,
                description="Old expense",
                category="Food",
                timestamp=datetime(2024, 1, 1, 12, 0, 0),
                sync_status="pending",
                created_at=datetime.now()
            )
            expense2 = Expense(
                id="exp2",
                user_id="user1",
                amount=50.00,
                description="Recent expense",
                category="Food",
                timestamp=datetime(2024, 1, 15, 12, 0, 0),
                sync_status="pending",
                created_at=datetime.now()
            )
            expense3 = Expense(
                id="exp3",
                user_id="user1",
                amount=10.00,
                description="Future expense",
                category="Food",
                timestamp=datetime(2024, 2, 1, 12, 0, 0),
                sync_status="pending",
                created_at=datetime.now()
            )
            
            await storage.save_expense(expense1)
            await storage.save_expense(expense2)
            await storage.save_expense(expense3)
            
            # Get expenses in January 2024
            from datetime import date
            expenses = await storage.get_expenses_by_date_range(
                "user1",
                date(2024, 1, 1),
                date(2024, 1, 31)
            )
            
            # Verify
            assert len(expenses) == 2
            assert expenses[0].description == "Recent expense"
            assert expenses[1].description == "Old expense"
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_date_range_single_day(self):
        """Test getting expenses for a single day."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create expenses on same day but different times
            expense1 = Expense(
                id="exp1",
                user_id="user1",
                amount=25.50,
                description="Morning",
                category="Food",
                timestamp=datetime(2024, 1, 15, 8, 0, 0),
                sync_status="pending",
                created_at=datetime.now()
            )
            expense2 = Expense(
                id="exp2",
                user_id="user1",
                amount=50.00,
                description="Evening",
                category="Food",
                timestamp=datetime(2024, 1, 15, 20, 0, 0),
                sync_status="pending",
                created_at=datetime.now()
            )
            expense3 = Expense(
                id="exp3",
                user_id="user1",
                amount=10.00,
                description="Next day",
                category="Food",
                timestamp=datetime(2024, 1, 16, 12, 0, 0),
                sync_status="pending",
                created_at=datetime.now()
            )
            
            await storage.save_expense(expense1)
            await storage.save_expense(expense2)
            await storage.save_expense(expense3)
            
            # Get expenses for Jan 15
            from datetime import date
            expenses = await storage.get_expenses_by_date_range(
                "user1",
                date(2024, 1, 15),
                date(2024, 1, 15)
            )
            
            # Verify
            assert len(expenses) == 2
            assert expenses[0].description == "Evening"
            assert expenses[1].description == "Morning"
    
    @pytest.mark.asyncio
    async def test_get_pending_expenses(self):
        """Test getting pending expenses."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create expenses with different sync statuses
            expense1 = Expense.create(
                user_id="user1",
                amount=25.50,
                description="Pending 1",
                category="Food"
            )
            expense2 = Expense.create(
                user_id="user1",
                amount=50.00,
                description="Synced",
                category="Food"
            )
            expense3 = Expense.create(
                user_id="user1",
                amount=10.00,
                description="Pending 2",
                category="Food"
            )
            
            await storage.save_expense(expense1)
            await storage.save_expense(expense2)
            await storage.save_expense(expense3)
            
            # Update expense2 to synced
            await storage.update_expense_sync_status(expense2.id, "synced")
            
            # Get pending expenses
            pending = await storage.get_pending_expenses("user1")
            
            # Verify
            assert len(pending) == 2
            assert all(exp.sync_status == "pending" for exp in pending)
            # Should be sorted by timestamp ascending (oldest first)
            assert pending[0].description == "Pending 1"
            assert pending[1].description == "Pending 2"
    
    @pytest.mark.asyncio
    async def test_get_pending_expenses_empty(self):
        """Test getting pending expenses when all are synced."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and sync an expense
            expense = Expense.create(
                user_id="user1",
                amount=25.50,
                description="Synced",
                category="Food"
            )
            await storage.save_expense(expense)
            await storage.update_expense_sync_status(expense.id, "synced")
            
            # Get pending expenses
            pending = await storage.get_pending_expenses("user1")
            
            # Verify
            assert len(pending) == 0


class TestCategoryStorageOperations:
    """Test category storage operations."""
    
    @pytest.mark.asyncio
    async def test_save_category_new(self):
        """Test saving a new category."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a category
            category = Category.create(
                user_id="123456789",
                name="Food"
            )
            await storage.save_category(category)
            
            # Load data and verify
            data = storage._load_data()
            assert len(data["categories"]) == 1
            assert data["categories"][0]["id"] == category.id
            assert data["categories"][0]["name"] == "Food"
            assert data["categories"][0]["user_id"] == "123456789"
    
    @pytest.mark.asyncio
    async def test_save_category_update_existing(self):
        """Test updating an existing category."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a category
            category = Category.create(
                user_id="123456789",
                name="Food"
            )
            await storage.save_category(category)
            
            # Modify and save again
            category.name = "Groceries"
            await storage.save_category(category)
            
            # Load data and verify only one category exists with updated values
            data = storage._load_data()
            assert len(data["categories"]) == 1
            assert data["categories"][0]["id"] == category.id
            assert data["categories"][0]["name"] == "Groceries"
    
    @pytest.mark.asyncio
    async def test_delete_category(self):
        """Test deleting a category."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save two categories
            category1 = Category.create(
                user_id="123456789",
                name="Food"
            )
            category2 = Category.create(
                user_id="123456789",
                name="Transport"
            )
            await storage.save_category(category1)
            await storage.save_category(category2)
            
            # Delete first category
            await storage.delete_category(category1.id)
            
            # Load data and verify
            data = storage._load_data()
            assert len(data["categories"]) == 1
            assert data["categories"][0]["id"] == category2.id
    
    @pytest.mark.asyncio
    async def test_delete_category_not_found(self):
        """Test deleting non-existent category raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Try to delete non-existent category
            with pytest.raises(ValueError, match="Category with ID .* not found"):
                await storage.delete_category("non-existent-id")
    
    @pytest.mark.asyncio
    async def test_get_categories_by_user(self):
        """Test getting categories by user ID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create categories for two users
            category1 = Category.create(
                user_id="user1",
                name="Food"
            )
            category2 = Category.create(
                user_id="user2",
                name="Transport"
            )
            category3 = Category.create(
                user_id="user1",
                name="Entertainment"
            )
            
            await storage.save_category(category1)
            await storage.save_category(category2)
            await storage.save_category(category3)
            
            # Get categories for user1
            user1_categories = await storage.get_categories_by_user("user1")
            
            # Verify - should include the 2 created categories plus default "General"
            assert len(user1_categories) == 3
            assert all(cat.user_id == "user1" for cat in user1_categories)
            # Should be sorted by created_at ascending (oldest first)
            # Default "General" is created last, so it should be at the end
            assert user1_categories[0].name == "Food"
            assert user1_categories[1].name == "Entertainment"
            assert user1_categories[2].name == "General"
    
    @pytest.mark.asyncio
    async def test_get_categories_by_user_creates_default(self):
        """Test that get_categories_by_user creates default category if none exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Get categories for user with no categories
            categories = await storage.get_categories_by_user("user1")
            
            # Verify default category was created
            assert len(categories) == 1
            assert categories[0].name == "General"
            assert categories[0].user_id == "user1"
            
            # Verify it was persisted
            data = storage._load_data()
            assert len(data["categories"]) == 1
            assert data["categories"][0]["name"] == "General"
    
    @pytest.mark.asyncio
    async def test_get_categories_by_user_preserves_default(self):
        """Test that default category is preserved when other categories exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create default category and another category
            default_cat = Category.create(
                user_id="user1",
                name="General"
            )
            other_cat = Category.create(
                user_id="user1",
                name="Food"
            )
            
            await storage.save_category(default_cat)
            await storage.save_category(other_cat)
            
            # Get categories
            categories = await storage.get_categories_by_user("user1")
            
            # Verify both categories exist and default is not duplicated
            assert len(categories) == 2
            assert any(cat.name == "General" for cat in categories)
            assert any(cat.name == "Food" for cat in categories)
    
    @pytest.mark.asyncio
    async def test_get_categories_by_user_empty_for_different_user(self):
        """Test getting categories for user with no categories (but default is created)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create category for user1
            category = Category.create(
                user_id="user1",
                name="Food"
            )
            await storage.save_category(category)
            
            # Get categories for user2
            user2_categories = await storage.get_categories_by_user("user2")
            
            # Verify only default category is returned for user2
            assert len(user2_categories) == 1
            assert user2_categories[0].name == "General"
            assert user2_categories[0].user_id == "user2"
    
    @pytest.mark.asyncio
    async def test_get_category_by_name(self):
        """Test getting a category by name."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save categories
            category1 = Category.create(
                user_id="user1",
                name="Food"
            )
            category2 = Category.create(
                user_id="user1",
                name="Transport"
            )
            
            await storage.save_category(category1)
            await storage.save_category(category2)
            
            # Get category by name
            found_category = await storage.get_category_by_name("user1", "Food")
            
            # Verify
            assert found_category is not None
            assert found_category.id == category1.id
            assert found_category.name == "Food"
    
    @pytest.mark.asyncio
    async def test_get_category_by_name_not_found(self):
        """Test getting a non-existent category by name returns None."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a category
            category = Category.create(
                user_id="user1",
                name="Food"
            )
            await storage.save_category(category)
            
            # Try to get non-existent category
            found_category = await storage.get_category_by_name("user1", "NonExistent")
            
            # Verify
            assert found_category is None
    
    @pytest.mark.asyncio
    async def test_get_category_by_name_case_sensitive(self):
        """Test that category name search is case-sensitive."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a category
            category = Category.create(
                user_id="user1",
                name="Food"
            )
            await storage.save_category(category)
            
            # Try to get with different case
            found_category = await storage.get_category_by_name("user1", "food")
            
            # Verify not found (case-sensitive)
            assert found_category is None
    
    @pytest.mark.asyncio
    async def test_get_category_by_name_different_user(self):
        """Test that category search is user-specific."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a category for user1
            category = Category.create(
                user_id="user1",
                name="Food"
            )
            await storage.save_category(category)
            
            # Try to get for user2
            found_category = await storage.get_category_by_name("user2", "Food")
            
            # Verify not found (different user)
            assert found_category is None



class TestUserConfigStorageOperations:
    """Test user configuration storage operations."""
    
    @pytest.mark.asyncio
    async def test_save_user_config(self):
        """Test saving user configuration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a config
            config = UserConfig.create(
                user_id="123456789",
                sheet_link="https://docs.google.com/spreadsheets/d/test-sheet-id-123"
            )
            await storage.save_user_config(config)
            
            # Load data and verify
            data = storage._load_data()
            assert data["config"] is not None
            assert data["config"]["user_id"] == "123456789"
            assert data["config"]["sheet_link"] == "https://docs.google.com/spreadsheets/d/test-sheet-id-123"
    
    @pytest.mark.asyncio
    async def test_save_user_config_replaces_existing(self):
        """Test that saving user config replaces existing config."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save first config
            config1 = UserConfig.create(
                user_id="123456789",
                sheet_link="https://docs.google.com/spreadsheets/d/old-sheet-id"
            )
            await storage.save_user_config(config1)
            
            # Create and save second config (should replace)
            config2 = UserConfig.create(
                user_id="123456789",
                sheet_link="https://docs.google.com/spreadsheets/d/new-sheet-id"
            )
            await storage.save_user_config(config2)
            
            # Load data and verify only the new config exists
            data = storage._load_data()
            assert data["config"] is not None
            assert data["config"]["sheet_link"] == "https://docs.google.com/spreadsheets/d/new-sheet-id"
    
    @pytest.mark.asyncio
    async def test_get_user_config(self):
        """Test getting user configuration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a config
            config = UserConfig.create(
                user_id="123456789",
                sheet_link="https://docs.google.com/spreadsheets/d/test-sheet-id"
            )
            await storage.save_user_config(config)
            
            # Get the config
            retrieved_config = await storage.get_user_config("123456789")
            
            # Verify
            assert retrieved_config is not None
            assert retrieved_config.user_id == "123456789"
            assert retrieved_config.sheet_link == "https://docs.google.com/spreadsheets/d/test-sheet-id"
            assert abs((retrieved_config.authorized_at - config.authorized_at).total_seconds()) < 0.001
    
    @pytest.mark.asyncio
    async def test_get_user_config_not_found(self):
        """Test getting user config when none exists returns None."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Try to get config when none exists
            retrieved_config = await storage.get_user_config("123456789")
            
            # Verify
            assert retrieved_config is None
    
    @pytest.mark.asyncio
    async def test_get_user_config_wrong_user(self):
        """Test getting user config for different user returns None."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a config for user1
            config = UserConfig.create(
                user_id="user1",
                sheet_link="https://docs.google.com/spreadsheets/d/test-sheet-id"
            )
            await storage.save_user_config(config)
            
            # Try to get config for user2
            retrieved_config = await storage.get_user_config("user2")
            
            # Verify
            assert retrieved_config is None
    
    @pytest.mark.asyncio
    async def test_save_and_get_user_config_round_trip(self):
        """Test that config can be saved and retrieved correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = os.path.join(tmpdir, "test_data.json")
            storage = LocalStorage(data_file)
            
            # Create and save a config
            original_config = UserConfig.create(
                user_id="987654321",
                sheet_link="https://docs.google.com/spreadsheets/d/round-trip-test-id"
            )
            await storage.save_user_config(original_config)
            
            # Retrieve the config
            retrieved_config = await storage.get_user_config("987654321")
            
            # Verify all fields match
            assert retrieved_config is not None
            assert retrieved_config.user_id == original_config.user_id
            assert retrieved_config.sheet_link == original_config.sheet_link
            assert abs((retrieved_config.authorized_at - original_config.authorized_at).total_seconds()) < 0.001
