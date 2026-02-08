"""Core business logic for the Telegram Expense Tracker application."""

from typing import Optional, List
from datetime import date, datetime
from dataclasses import dataclass
from src.storage import LocalStorage
from src.models import UserConfig, Expense, ValidationResult


class ExpenseTrackerCore:
    """
    Core business logic for expense tracking.
    
    This class coordinates storage operations, enforces business rules,
    and manages user authorization for the expense tracking system.
    
    Attributes:
        storage: LocalStorage instance for data persistence
    """
    
    def __init__(self, storage: LocalStorage):
        """
        Initialize ExpenseTrackerCore with storage dependency.
        
        Args:
            storage: LocalStorage instance for data persistence
        """
        self.storage = storage
    
    async def is_authorized(self, telegram_id: str) -> bool:
        """
        Check if a Telegram user is authorized to use the system.
        
        The system follows a single-user model where only one Telegram ID
        is authorized. This method checks if the provided Telegram ID matches
        the authorized user stored in the configuration.
        
        Args:
            telegram_id: The Telegram user ID to check
            
        Returns:
            True if the user is authorized, False otherwise
        """
        config = await self.storage.get_user_config(telegram_id)
        return config is not None
    
    async def authorize_user(self, telegram_id: str) -> None:
        """
        Authorize a Telegram user to use the system.
        
        This method creates a user configuration entry for the provided Telegram ID,
        effectively authorizing them to use the expense tracking system. The system
        follows a single-user model, so calling this method will replace any existing
        authorization.
        
        Note: This method does not set a sheet link. The user must configure their
        Google Sheet separately using the set_sheet_link method.
        
        Args:
            telegram_id: The Telegram user ID to authorize
            
        Raises:
            IOError: If there's an error writing to storage
        """
        # Create a user config with a placeholder sheet link
        # The user will need to configure their actual sheet link later
        config = UserConfig.create(
            user_id=telegram_id,
            sheet_link=""  # Empty sheet link, to be configured later
        )
        
        await self.storage.save_user_config(config)
    
    # Expense operations
    
    async def create_expense(
        self,
        amount: float,
        description: str,
        category: Optional[str],
        user_id: str
    ) -> Expense:
        """
        Create a new expense with validation and storage.
        
        This method validates the expense data, creates an Expense object,
        validates it according to business rules, and persists it to storage.
        
        Args:
            amount: The expense amount (must be positive)
            description: The expense description (1-200 characters)
            category: The expense category (1-50 characters), or None to use default
            user_id: The Telegram user ID
            
        Returns:
            The created Expense object
            
        Raises:
            ValueError: If the expense data is invalid or user is not authorized
            IOError: If there's an error writing to storage
        """
        # Check authorization
        if not await self.is_authorized(user_id):
            raise ValueError("User is not authorized")
        
        # Use default category if none provided
        if category is None or category.strip() == "":
            # Get the default category (General)
            categories = await self.storage.get_categories_by_user(user_id)
            default_category = next((cat for cat in categories if cat.name == "General"), None)
            if default_category:
                category = default_category.name
            else:
                category = "General"
        
        # Create the expense
        expense = Expense.create(
            user_id=user_id,
            amount=amount,
            description=description,
            category=category
        )
        
        # Validate the expense
        validation_result = expense.validate()
        if not validation_result.is_valid:
            error_msg = "; ".join(validation_result.errors)
            raise ValueError(f"Invalid expense data: {error_msg}")
        
        # Save to storage
        await self.storage.save_expense(expense)
        
        return expense
    
    async def get_recent_expenses(self, user_id: str, limit: int = 10) -> List[Expense]:
        """
        Get the most recent expenses for a user.
        
        Returns up to the specified limit of expenses, ordered by timestamp
        descending (most recent first).
        
        Args:
            user_id: The Telegram user ID
            limit: Maximum number of expenses to return (default: 10)
            
        Returns:
            List of Expense objects, up to the specified limit
            
        Raises:
            ValueError: If user is not authorized
        """
        # Check authorization
        if not await self.is_authorized(user_id):
            raise ValueError("User is not authorized")
        
        # Get expenses from storage with limit
        expenses = await self.storage.get_expenses_by_user(user_id, limit=limit)
        
        return expenses
    
    async def get_expenses_by_date(self, user_id: str, target_date: date) -> List[Expense]:
        """
        Get all expenses for a specific date.
        
        Returns all expenses where the timestamp matches the specified date
        (time portion is ignored).
        
        Args:
            user_id: The Telegram user ID
            target_date: The date to filter expenses by
            
        Returns:
            List of Expense objects for the specified date, ordered by timestamp descending
            
        Raises:
            ValueError: If user is not authorized
        """
        # Check authorization
        if not await self.is_authorized(user_id):
            raise ValueError("User is not authorized")
        
        # Get expenses for the specific date (start and end of day)
        expenses = await self.storage.get_expenses_by_date_range(
            user_id=user_id,
            start_date=target_date,
            end_date=target_date
        )
        
        return expenses
    
    async def delete_expense(self, expense_id: str, user_id: str) -> Expense:
        """
        Delete an expense with authorization check.
        
        This method verifies that the user is authorized and that the expense
        belongs to them before deleting it from storage.
        
        Args:
            expense_id: The ID of the expense to delete
            user_id: The Telegram user ID
            
        Returns:
            The deleted Expense object (for confirmation/notification purposes)
            
        Raises:
            ValueError: If user is not authorized, expense not found, or expense
                       belongs to a different user
            IOError: If there's an error writing to storage
        """
        # Check authorization
        if not await self.is_authorized(user_id):
            raise ValueError("User is not authorized")
        
        # Get all user expenses to find the one to delete
        all_expenses = await self.storage.get_expenses_by_user(user_id, limit=None)
        
        # Find the expense to delete (support partial ID matching)
        expense_to_delete = None
        matching_expenses = []
        
        for expense in all_expenses:
            if expense.id == expense_id:
                # Exact match - use it immediately
                expense_to_delete = expense
                break
            elif expense.id.startswith(expense_id):
                # Partial match - collect for disambiguation
                matching_expenses.append(expense)
        
        # If no exact match, check partial matches
        if expense_to_delete is None:
            if len(matching_expenses) == 0:
                raise ValueError(f"Expense with ID {expense_id} not found")
            elif len(matching_expenses) > 1:
                raise ValueError(f"Ambiguous ID {expense_id} - matches multiple expenses. Please provide more characters.")
            else:
                expense_to_delete = matching_expenses[0]
        
        if expense_to_delete is None:
            raise ValueError(f"Expense with ID {expense_id} not found")
        
        # Verify the expense belongs to the user
        if expense_to_delete.user_id != user_id:
            raise ValueError("Expense does not belong to this user")
        
        # Delete from storage using the full ID
        await self.storage.delete_expense(expense_to_delete.id)
        
        return expense_to_delete
