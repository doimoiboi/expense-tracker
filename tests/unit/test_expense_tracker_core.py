"""Unit tests for ExpenseTrackerCore class."""

import pytest
import os
import tempfile
from src.core import ExpenseTrackerCore
from src.storage import LocalStorage
from src.models import UserConfig


@pytest.fixture
def temp_storage():
    """Create a temporary storage instance for testing."""
    # Create a temporary file
    fd, temp_file = tempfile.mkstemp(suffix='.json')
    os.close(fd)
    
    # Create storage instance
    storage = LocalStorage(data_file=temp_file)
    
    yield storage
    
    # Cleanup
    if os.path.exists(temp_file):
        os.remove(temp_file)


@pytest.fixture
def core(temp_storage):
    """Create an ExpenseTrackerCore instance with temporary storage."""
    return ExpenseTrackerCore(storage=temp_storage)


class TestExpenseTrackerCoreAuthorization:
    """Test authorization functionality of ExpenseTrackerCore."""
    
    def test_init_with_storage(self, temp_storage):
        """Test that ExpenseTrackerCore initializes with storage dependency."""
        core = ExpenseTrackerCore(storage=temp_storage)
        assert core.storage is temp_storage
    
    @pytest.mark.asyncio
    async def test_is_authorized_returns_false_for_new_user(self, core):
        """Test that is_authorized returns False for a user that hasn't been authorized."""
        telegram_id = "123456789"
        result = await core.is_authorized(telegram_id)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_authorize_user_creates_config(self, core, temp_storage):
        """Test that authorize_user creates a user configuration."""
        telegram_id = "123456789"
        
        # Authorize the user
        await core.authorize_user(telegram_id)
        
        # Verify config was created
        config = await temp_storage.get_user_config(telegram_id)
        assert config is not None
        assert config.user_id == telegram_id
        assert config.sheet_link == ""  # Empty sheet link initially
        assert config.authorized_at is not None
    
    @pytest.mark.asyncio
    async def test_is_authorized_returns_true_after_authorization(self, core):
        """Test that is_authorized returns True after a user has been authorized."""
        telegram_id = "123456789"
        
        # Authorize the user
        await core.authorize_user(telegram_id)
        
        # Check authorization
        result = await core.is_authorized(telegram_id)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_authorize_user_replaces_existing_authorization(self, core, temp_storage):
        """Test that authorizing a new user replaces the previous authorization."""
        first_user = "111111111"
        second_user = "222222222"
        
        # Authorize first user
        await core.authorize_user(first_user)
        result = await core.is_authorized(first_user)
        assert result is True
        
        # Authorize second user
        await core.authorize_user(second_user)
        result = await core.is_authorized(second_user)
        assert result is True
        
        # First user should no longer be authorized (single-user system)
        result = await core.is_authorized(first_user)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_is_authorized_with_empty_telegram_id(self, core):
        """Test that is_authorized handles empty telegram_id gracefully."""
        result = await core.is_authorized("")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_authorize_user_with_different_ids(self, core):
        """Test authorizing users with various valid Telegram ID formats."""
        test_ids = ["123456789", "987654321", "1", "2147483647"]
        
        for telegram_id in test_ids:
            await core.authorize_user(telegram_id)
            result = await core.is_authorized(telegram_id)
            assert result is True


class TestExpenseTrackerCoreExpenseOperations:
    """Test expense operations of ExpenseTrackerCore."""
    
    @pytest.mark.asyncio
    async def test_create_expense_with_valid_data(self, core):
        """Test creating an expense with valid data."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        expense = await core.create_expense(
            amount=25.50,
            description="Lunch at cafe",
            category="Food",
            user_id=user_id
        )
        
        assert expense is not None
        assert expense.amount == 25.50
        assert expense.description == "Lunch at cafe"
        assert expense.category == "Food"
        assert expense.user_id == user_id
        assert expense.sync_status == "pending"
        assert expense.id is not None
        assert expense.timestamp is not None
        assert expense.created_at is not None
    
    @pytest.mark.asyncio
    async def test_create_expense_without_category_uses_default(self, core):
        """Test that creating an expense without a category uses the default 'General' category."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        expense = await core.create_expense(
            amount=10.00,
            description="Test expense",
            category=None,
            user_id=user_id
        )
        
        assert expense.category == "General"
    
    @pytest.mark.asyncio
    async def test_create_expense_with_empty_category_uses_default(self, core):
        """Test that creating an expense with empty category uses the default."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        expense = await core.create_expense(
            amount=10.00,
            description="Test expense",
            category="",
            user_id=user_id
        )
        
        assert expense.category == "General"
    
    @pytest.mark.asyncio
    async def test_create_expense_unauthorized_user_raises_error(self, core):
        """Test that creating an expense for an unauthorized user raises ValueError."""
        user_id = "123456789"
        # Don't authorize the user
        
        with pytest.raises(ValueError, match="User is not authorized"):
            await core.create_expense(
                amount=25.50,
                description="Lunch",
                category="Food",
                user_id=user_id
            )
    
    @pytest.mark.asyncio
    async def test_create_expense_with_negative_amount_raises_error(self, core):
        """Test that creating an expense with negative amount raises ValueError."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        with pytest.raises(ValueError, match="Invalid expense data"):
            await core.create_expense(
                amount=-10.00,
                description="Invalid expense",
                category="Food",
                user_id=user_id
            )
    
    @pytest.mark.asyncio
    async def test_create_expense_with_zero_amount_raises_error(self, core):
        """Test that creating an expense with zero amount raises ValueError."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        with pytest.raises(ValueError, match="Invalid expense data"):
            await core.create_expense(
                amount=0.0,
                description="Invalid expense",
                category="Food",
                user_id=user_id
            )
    
    @pytest.mark.asyncio
    async def test_create_expense_with_empty_description_raises_error(self, core):
        """Test that creating an expense with empty description raises ValueError."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        with pytest.raises(ValueError, match="Invalid expense data"):
            await core.create_expense(
                amount=10.00,
                description="",
                category="Food",
                user_id=user_id
            )
    
    @pytest.mark.asyncio
    async def test_create_expense_with_long_description_raises_error(self, core):
        """Test that creating an expense with description > 200 chars raises ValueError."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        long_description = "x" * 201
        
        with pytest.raises(ValueError, match="Invalid expense data"):
            await core.create_expense(
                amount=10.00,
                description=long_description,
                category="Food",
                user_id=user_id
            )
    
    @pytest.mark.asyncio
    async def test_create_expense_persists_to_storage(self, core, temp_storage):
        """Test that created expense is persisted to storage."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        expense = await core.create_expense(
            amount=25.50,
            description="Lunch",
            category="Food",
            user_id=user_id
        )
        
        # Retrieve from storage
        expenses = await temp_storage.get_expenses_by_user(user_id)
        assert len(expenses) == 1
        assert expenses[0].id == expense.id
        assert expenses[0].amount == 25.50
    
    @pytest.mark.asyncio
    async def test_get_recent_expenses_returns_up_to_limit(self, core):
        """Test that get_recent_expenses returns up to the specified limit."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create 15 expenses
        for i in range(15):
            await core.create_expense(
                amount=float(i + 1),
                description=f"Expense {i + 1}",
                category="Food",
                user_id=user_id
            )
        
        # Get recent expenses with default limit of 10
        expenses = await core.get_recent_expenses(user_id)
        
        assert len(expenses) == 10
    
    @pytest.mark.asyncio
    async def test_get_recent_expenses_returns_most_recent_first(self, core):
        """Test that get_recent_expenses returns expenses in descending order by timestamp."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create expenses with different amounts
        expense1 = await core.create_expense(
            amount=10.00,
            description="First",
            category="Food",
            user_id=user_id
        )
        expense2 = await core.create_expense(
            amount=20.00,
            description="Second",
            category="Food",
            user_id=user_id
        )
        expense3 = await core.create_expense(
            amount=30.00,
            description="Third",
            category="Food",
            user_id=user_id
        )
        
        expenses = await core.get_recent_expenses(user_id)
        
        # Most recent should be first
        assert len(expenses) == 3
        assert expenses[0].id == expense3.id
        assert expenses[1].id == expense2.id
        assert expenses[2].id == expense1.id
    
    @pytest.mark.asyncio
    async def test_get_recent_expenses_with_custom_limit(self, core):
        """Test that get_recent_expenses respects custom limit parameter."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create 10 expenses
        for i in range(10):
            await core.create_expense(
                amount=float(i + 1),
                description=f"Expense {i + 1}",
                category="Food",
                user_id=user_id
            )
        
        # Get only 5 expenses
        expenses = await core.get_recent_expenses(user_id, limit=5)
        
        assert len(expenses) == 5
    
    @pytest.mark.asyncio
    async def test_get_recent_expenses_unauthorized_user_raises_error(self, core):
        """Test that get_recent_expenses for unauthorized user raises ValueError."""
        user_id = "123456789"
        # Don't authorize the user
        
        with pytest.raises(ValueError, match="User is not authorized"):
            await core.get_recent_expenses(user_id)
    
    @pytest.mark.asyncio
    async def test_get_recent_expenses_returns_empty_list_when_no_expenses(self, core):
        """Test that get_recent_expenses returns empty list when user has no expenses."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        expenses = await core.get_recent_expenses(user_id)
        
        assert expenses == []
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_date_filters_correctly(self, core):
        """Test that get_expenses_by_date returns only expenses for the specified date."""
        from datetime import date, datetime, timedelta
        
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create expenses
        expense1 = await core.create_expense(
            amount=10.00,
            description="Today's expense",
            category="Food",
            user_id=user_id
        )
        
        # Get today's date
        today = date.today()
        
        # Get expenses for today
        expenses = await core.get_expenses_by_date(user_id, today)
        
        assert len(expenses) == 1
        assert expenses[0].id == expense1.id
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_date_returns_empty_for_no_matches(self, core):
        """Test that get_expenses_by_date returns empty list when no expenses match."""
        from datetime import date, timedelta
        
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create an expense today
        await core.create_expense(
            amount=10.00,
            description="Today's expense",
            category="Food",
            user_id=user_id
        )
        
        # Query for yesterday
        yesterday = date.today() - timedelta(days=1)
        expenses = await core.get_expenses_by_date(user_id, yesterday)
        
        assert expenses == []
    
    @pytest.mark.asyncio
    async def test_get_expenses_by_date_unauthorized_user_raises_error(self, core):
        """Test that get_expenses_by_date for unauthorized user raises ValueError."""
        from datetime import date
        
        user_id = "123456789"
        # Don't authorize the user
        
        with pytest.raises(ValueError, match="User is not authorized"):
            await core.get_expenses_by_date(user_id, date.today())
    
    @pytest.mark.asyncio
    async def test_delete_expense_removes_from_storage(self, core, temp_storage):
        """Test that delete_expense removes the expense from storage."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create an expense
        expense = await core.create_expense(
            amount=10.00,
            description="To be deleted",
            category="Food",
            user_id=user_id
        )
        
        # Verify it exists
        expenses = await temp_storage.get_expenses_by_user(user_id)
        assert len(expenses) == 1
        
        # Delete the expense
        deleted_expense = await core.delete_expense(expense.id, user_id)
        
        assert deleted_expense.id == expense.id
        
        # Verify it's gone
        expenses = await temp_storage.get_expenses_by_user(user_id)
        assert len(expenses) == 0
    
    @pytest.mark.asyncio
    async def test_delete_expense_returns_deleted_expense(self, core):
        """Test that delete_expense returns the deleted expense object."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create an expense
        expense = await core.create_expense(
            amount=10.00,
            description="To be deleted",
            category="Food",
            user_id=user_id
        )
        
        # Delete the expense
        deleted_expense = await core.delete_expense(expense.id, user_id)
        
        assert deleted_expense.id == expense.id
        assert deleted_expense.amount == 10.00
        assert deleted_expense.description == "To be deleted"
    
    @pytest.mark.asyncio
    async def test_delete_expense_unauthorized_user_raises_error(self, core):
        """Test that delete_expense for unauthorized user raises ValueError."""
        user_id = "123456789"
        # Don't authorize the user
        
        with pytest.raises(ValueError, match="User is not authorized"):
            await core.delete_expense("some-id", user_id)
    
    @pytest.mark.asyncio
    async def test_delete_expense_nonexistent_id_raises_error(self, core):
        """Test that deleting a nonexistent expense raises ValueError."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        with pytest.raises(ValueError, match="not found"):
            await core.delete_expense("nonexistent-id", user_id)
    
    @pytest.mark.asyncio
    async def test_delete_expense_wrong_user_raises_error(self, core):
        """Test that deleting another user's expense raises ValueError."""
        user1_id = "111111111"
        user2_id = "222222222"
        
        # Authorize first user and create expense
        await core.authorize_user(user1_id)
        expense = await core.create_expense(
            amount=10.00,
            description="User 1's expense",
            category="Food",
            user_id=user1_id
        )
        
        # Authorize second user
        await core.authorize_user(user2_id)
        
        # Try to delete user 1's expense as user 2
        with pytest.raises(ValueError, match="not found"):
            await core.delete_expense(expense.id, user2_id)
    
    @pytest.mark.asyncio
    async def test_delete_expense_does_not_affect_other_expenses(self, core, temp_storage):
        """Test that deleting one expense doesn't affect other expenses."""
        user_id = "123456789"
        await core.authorize_user(user_id)
        
        # Create multiple expenses
        expense1 = await core.create_expense(
            amount=10.00,
            description="Expense 1",
            category="Food",
            user_id=user_id
        )
        expense2 = await core.create_expense(
            amount=20.00,
            description="Expense 2",
            category="Food",
            user_id=user_id
        )
        expense3 = await core.create_expense(
            amount=30.00,
            description="Expense 3",
            category="Food",
            user_id=user_id
        )
        
        # Delete the middle one
        await core.delete_expense(expense2.id, user_id)
        
        # Verify the other two still exist
        expenses = await temp_storage.get_expenses_by_user(user_id)
        assert len(expenses) == 2
        expense_ids = [e.id for e in expenses]
        assert expense1.id in expense_ids
        assert expense3.id in expense_ids
        assert expense2.id not in expense_ids
