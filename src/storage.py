"""Local storage implementation using JSON files for the Telegram Expense Tracker."""

import json
import os
from datetime import datetime, date
from threading import Lock
from typing import Dict, List, Optional
from pathlib import Path

from src.models import Expense, Category, UserConfig, SyncStatus


class LocalStorage:
    """
    JSON-based local storage for expenses, categories, and user configuration.
    
    This class provides thread-safe file operations for persisting and retrieving
    expense tracking data. It uses a file lock to ensure data integrity during
    concurrent access.
    
    Attributes:
        data_file: Path to the JSON data file
        _lock: Thread lock for file access synchronization
    """
    
    def __init__(self, data_file: str = "data.json"):
        """
        Initialize LocalStorage with the specified data file path.
        
        Args:
            data_file: Path to the JSON file for data persistence (default: "data.json")
        """
        self.data_file = data_file
        self._lock = Lock()
        
        # Initialize default data structure if file doesn't exist
        if not os.path.exists(self.data_file):
            self._initialize_default_data()
    
    def _initialize_default_data(self) -> None:
        """
        Initialize the data file with default structure if it doesn't exist.
        
        Creates a new JSON file with empty expenses list, empty categories list,
        and null config.
        """
        default_data = {
            "expenses": [],
            "categories": [],
            "config": None
        }
        
        # Ensure the directory exists
        data_path = Path(self.data_file)
        data_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write default data
        with self._lock:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(default_data, f, indent=2, ensure_ascii=False)
    
    def _load_data(self) -> Dict:
        """
        Load data from the JSON file.
        
        This method is thread-safe and handles file reading with proper locking.
        
        Returns:
            Dictionary containing expenses, categories, and config data
            
        Raises:
            FileNotFoundError: If the data file doesn't exist
            json.JSONDecodeError: If the file contains invalid JSON
        """
        with self._lock:
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                # Ensure all required keys exist
                if "expenses" not in data:
                    data["expenses"] = []
                if "categories" not in data:
                    data["categories"] = []
                if "config" not in data:
                    data["config"] = None
                    
                return data
            except FileNotFoundError:
                # If file was deleted, recreate it with default data
                default_data = {
                    "expenses": [],
                    "categories": [],
                    "config": None
                }
                
                # Ensure the directory exists
                data_path = Path(self.data_file)
                data_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Write default data (we're already holding the lock)
                with open(self.data_file, 'w', encoding='utf-8') as f:
                    json.dump(default_data, f, indent=2, ensure_ascii=False)
                
                return default_data
            except json.JSONDecodeError as e:
                # Log the error and return default structure
                # In production, you might want to backup the corrupted file
                print(f"Warning: Corrupted JSON file detected: {e}")
                print("Initializing with default data structure")
                return {
                    "expenses": [],
                    "categories": [],
                    "config": None
                }
    
    def _save_data(self, data: Dict) -> None:
        """
        Save data to the JSON file.
        
        This method is thread-safe and handles file writing with proper locking.
        The data is written with indentation for readability.
        
        Args:
            data: Dictionary containing expenses, categories, and config data
            
        Raises:
            IOError: If there's an error writing to the file
        """
        with self._lock:
            # Ensure the directory exists
            data_path = Path(self.data_file)
            data_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to a temporary file first, then rename for atomic operation
            temp_file = f"{self.data_file}.tmp"
            try:
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                
                # Atomic rename (on most systems)
                os.replace(temp_file, self.data_file)
            except Exception as e:
                # Clean up temp file if it exists
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                raise IOError(f"Failed to save data: {e}")
    
    # Helper methods for serialization/deserialization
    
    def _expense_to_dict(self, expense: Expense) -> Dict:
        """Convert Expense object to dictionary for JSON storage."""
        return {
            "id": expense.id,
            "user_id": expense.user_id,
            "amount": expense.amount,
            "description": expense.description,
            "category": expense.category,
            "timestamp": expense.timestamp.isoformat(),
            "sync_status": expense.sync_status,
            "created_at": expense.created_at.isoformat()
        }
    
    def _dict_to_expense(self, data: Dict) -> Expense:
        """Convert dictionary from JSON storage to Expense object."""
        return Expense(
            id=data["id"],
            user_id=data["user_id"],
            amount=data["amount"],
            description=data["description"],
            category=data["category"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            sync_status=data["sync_status"],
            created_at=datetime.fromisoformat(data["created_at"])
        )
    
    def _category_to_dict(self, category: Category) -> Dict:
        """Convert Category object to dictionary for JSON storage."""
        return {
            "id": category.id,
            "user_id": category.user_id,
            "name": category.name,
            "created_at": category.created_at.isoformat()
        }
    
    def _dict_to_category(self, data: Dict) -> Category:
        """Convert dictionary from JSON storage to Category object."""
        return Category(
            id=data["id"],
            user_id=data["user_id"],
            name=data["name"],
            created_at=datetime.fromisoformat(data["created_at"])
        )
    
    def _config_to_dict(self, config: UserConfig) -> Dict:
        """Convert UserConfig object to dictionary for JSON storage."""
        return {
            "user_id": config.user_id,
            "sheet_link": config.sheet_link,
            "authorized_at": config.authorized_at.isoformat()
        }
    
    def _dict_to_config(self, data: Dict) -> UserConfig:
        """Convert dictionary from JSON storage to UserConfig object."""
        return UserConfig(
            user_id=data["user_id"],
            sheet_link=data["sheet_link"],
            authorized_at=datetime.fromisoformat(data["authorized_at"])
        )
    
    # Expense storage operations
    
    async def save_expense(self, expense: Expense) -> None:
        """
        Save an expense to local storage.
        
        If an expense with the same ID already exists, it will be updated.
        Otherwise, a new expense will be added.
        
        Args:
            expense: The Expense object to save
            
        Raises:
            IOError: If there's an error writing to the file
        """
        data = self._load_data()
        
        # Convert expense to dictionary
        expense_dict = self._expense_to_dict(expense)
        
        # Check if expense already exists
        existing_index = None
        for i, exp in enumerate(data["expenses"]):
            if exp["id"] == expense.id:
                existing_index = i
                break
        
        if existing_index is not None:
            # Update existing expense
            data["expenses"][existing_index] = expense_dict
        else:
            # Add new expense
            data["expenses"].append(expense_dict)
        
        self._save_data(data)
    
    async def update_expense_sync_status(
        self, expense_id: str, status: SyncStatus
    ) -> None:
        """
        Update the sync status of an expense.
        
        Args:
            expense_id: The ID of the expense to update
            status: The new sync status ('pending', 'synced', or 'failed')
            
        Raises:
            ValueError: If the expense with the given ID is not found
            IOError: If there's an error writing to the file
        """
        data = self._load_data()
        
        # Find the expense
        expense_found = False
        for expense in data["expenses"]:
            if expense["id"] == expense_id:
                expense["sync_status"] = status
                expense_found = True
                break
        
        if not expense_found:
            raise ValueError(f"Expense with ID {expense_id} not found")
        
        self._save_data(data)
    
    async def delete_expense(self, expense_id: str) -> None:
        """
        Delete an expense from local storage.
        
        Args:
            expense_id: The ID of the expense to delete
            
        Raises:
            ValueError: If the expense with the given ID is not found
            IOError: If there's an error writing to the file
        """
        data = self._load_data()
        
        # Find and remove the expense
        initial_length = len(data["expenses"])
        data["expenses"] = [exp for exp in data["expenses"] if exp["id"] != expense_id]
        
        if len(data["expenses"]) == initial_length:
            raise ValueError(f"Expense with ID {expense_id} not found")
        
        self._save_data(data)
    
    async def get_expenses_by_user(
        self, user_id: str, limit: Optional[int] = None
    ) -> List[Expense]:
        """
        Get expenses for a specific user, optionally limited to a certain number.
        
        Expenses are returned in reverse chronological order (most recent first).
        
        Args:
            user_id: The Telegram user ID
            limit: Optional maximum number of expenses to return
            
        Returns:
            List of Expense objects for the user, sorted by timestamp descending
        """
        data = self._load_data()
        
        # Filter expenses by user_id
        user_expenses = [
            self._dict_to_expense(exp)
            for exp in data["expenses"]
            if exp["user_id"] == user_id
        ]
        
        # Sort by timestamp descending (most recent first)
        user_expenses.sort(key=lambda e: e.timestamp, reverse=True)
        
        # Apply limit if specified
        if limit is not None:
            user_expenses = user_expenses[:limit]
        
        return user_expenses
    
    async def get_expenses_by_date_range(
        self, user_id: str, start_date: datetime.date, end_date: datetime.date
    ) -> List[Expense]:
        """
        Get expenses for a specific user within a date range.
        
        The date range is inclusive on both ends. Only the date portion of the
        expense timestamp is considered (time is ignored).
        
        Args:
            user_id: The Telegram user ID
            start_date: Start date of the range (inclusive)
            end_date: End date of the range (inclusive)
            
        Returns:
            List of Expense objects within the date range, sorted by timestamp descending
        """
        data = self._load_data()
        
        # Filter expenses by user_id and date range
        filtered_expenses = []
        for exp_dict in data["expenses"]:
            if exp_dict["user_id"] == user_id:
                expense = self._dict_to_expense(exp_dict)
                expense_date = expense.timestamp.date()
                
                if start_date <= expense_date <= end_date:
                    filtered_expenses.append(expense)
        
        # Sort by timestamp descending (most recent first)
        filtered_expenses.sort(key=lambda e: e.timestamp, reverse=True)
        
        return filtered_expenses
    
    async def get_pending_expenses(self, user_id: str) -> List[Expense]:
        """
        Get all expenses with 'pending' sync status for a specific user.
        
        Args:
            user_id: The Telegram user ID
            
        Returns:
            List of Expense objects with pending sync status, sorted by timestamp ascending
            (oldest first, for sync processing)
        """
        data = self._load_data()
        
        # Filter expenses by user_id and pending status
        pending_expenses = [
            self._dict_to_expense(exp)
            for exp in data["expenses"]
            if exp["user_id"] == user_id and exp["sync_status"] == "pending"
        ]
        
        # Sort by timestamp ascending (oldest first for sync processing)
        pending_expenses.sort(key=lambda e: e.timestamp)
        
        return pending_expenses
    
    # Category storage operations
    
    async def save_category(self, category: Category) -> None:
        """
        Save a category to local storage.
        
        If a category with the same ID already exists, it will be updated.
        Otherwise, a new category will be added.
        
        Args:
            category: The Category object to save
            
        Raises:
            IOError: If there's an error writing to the file
        """
        data = self._load_data()
        
        # Convert category to dictionary
        category_dict = self._category_to_dict(category)
        
        # Check if category already exists
        existing_index = None
        for i, cat in enumerate(data["categories"]):
            if cat["id"] == category.id:
                existing_index = i
                break
        
        if existing_index is not None:
            # Update existing category
            data["categories"][existing_index] = category_dict
        else:
            # Add new category
            data["categories"].append(category_dict)
        
        self._save_data(data)
    
    async def delete_category(self, category_id: str) -> None:
        """
        Delete a category from local storage.
        
        Args:
            category_id: The ID of the category to delete
            
        Raises:
            ValueError: If the category with the given ID is not found
            IOError: If there's an error writing to the file
        """
        data = self._load_data()
        
        # Find and remove the category
        initial_length = len(data["categories"])
        data["categories"] = [cat for cat in data["categories"] if cat["id"] != category_id]
        
        if len(data["categories"]) == initial_length:
            raise ValueError(f"Category with ID {category_id} not found")
        
        self._save_data(data)
    
    async def get_categories_by_user(self, user_id: str) -> List[Category]:
        """
        Get all categories for a specific user.
        
        Categories are returned in chronological order (oldest first).
        Ensures that a default category is always present.
        
        Args:
            user_id: The Telegram user ID
            
        Returns:
            List of Category objects for the user, sorted by created_at ascending
        """
        data = self._load_data()
        
        # Filter categories by user_id
        user_categories = [
            self._dict_to_category(cat)
            for cat in data["categories"]
            if cat["user_id"] == user_id
        ]
        
        # Ensure default category exists
        if not any(cat.name == "General" for cat in user_categories):
            # Create and save default category
            default_category = Category.create(user_id=user_id, name="General")
            await self.save_category(default_category)
            user_categories.append(default_category)
        
        # Sort by created_at ascending (oldest first)
        user_categories.sort(key=lambda c: c.created_at)
        
        return user_categories
    
    async def get_category_by_name(
        self, user_id: str, name: str
    ) -> Optional[Category]:
        """
        Get a category by name for a specific user.
        
        The name comparison is case-sensitive.
        
        Args:
            user_id: The Telegram user ID
            name: The category name to search for
            
        Returns:
            Category object if found, None otherwise
        """
        data = self._load_data()
        
        # Search for category by user_id and name
        for cat_dict in data["categories"]:
            if cat_dict["user_id"] == user_id and cat_dict["name"] == name:
                return self._dict_to_category(cat_dict)
        
        return None
    
    # Configuration storage operations
    
    async def save_user_config(self, config: UserConfig) -> None:
        """
        Save user configuration to local storage.
        
        This replaces any existing configuration for the user.
        
        Args:
            config: The UserConfig object to save
            
        Raises:
            IOError: If there's an error writing to the file
        """
        data = self._load_data()
        
        # Convert config to dictionary
        config_dict = self._config_to_dict(config)
        
        # Replace the config (single user system)
        data["config"] = config_dict
        
        self._save_data(data)
    
    async def get_user_config(self, user_id: str) -> Optional[UserConfig]:
        """
        Get user configuration from local storage.
        
        Args:
            user_id: The Telegram user ID
            
        Returns:
            UserConfig object if found and matches the user_id, None otherwise
        """
        data = self._load_data()
        
        # Check if config exists and matches the user_id
        if data["config"] is not None:
            config = self._dict_to_config(data["config"])
            if config.user_id == user_id:
                return config
        
        return None
