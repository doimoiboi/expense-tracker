"""Data models for the Telegram Expense Tracker application."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Tuple, Optional, List
import uuid
import re


SyncStatus = Literal['pending', 'synced', 'failed']


@dataclass
class ValidationResult:
    """Result of a validation operation."""
    is_valid: bool
    errors: List[str]
    
    @classmethod
    def success(cls) -> 'ValidationResult':
        """Create a successful validation result."""
        return cls(is_valid=True, errors=[])
    
    @classmethod
    def failure(cls, errors: List[str]) -> 'ValidationResult':
        """Create a failed validation result."""
        return cls(is_valid=False, errors=errors)


@dataclass
class Expense:
    """
    Represents an expense entry in the tracking system.
    
    Attributes:
        id: Unique identifier (UUID)
        user_id: Telegram user ID
        amount: Expense amount (must be positive)
        description: Expense description (1-200 characters)
        category: Expense category (1-50 characters)
        timestamp: When the expense occurred
        sync_status: Synchronization status with Google Sheets
        created_at: When the expense record was created
    """
    id: str
    user_id: str
    amount: float
    description: str
    category: str
    timestamp: datetime
    sync_status: SyncStatus
    created_at: datetime
    
    @classmethod
    def create(
        cls,
        user_id: str,
        amount: float,
        description: str,
        category: str
    ) -> 'Expense':
        """
        Create a new Expense instance with generated ID and timestamps.
        
        Args:
            user_id: Telegram user ID
            amount: Expense amount
            description: Expense description
            category: Expense category
            
        Returns:
            New Expense instance with pending sync status
        """
        now = datetime.now()
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            amount=amount,
            description=description,
            category=category,
            timestamp=now,
            sync_status='pending',
            created_at=now
        )
    
    def validate(self) -> ValidationResult:
        """
        Validate expense data according to business rules.
        
        Validation Rules:
        - Amount must be positive number
        - Description must be non-empty string (max 200 characters)
        - Category must be non-empty string (max 50 characters)
        - UserId must be valid Telegram ID (non-empty string)
        
        Returns:
            ValidationResult indicating success or failure with error messages
        """
        errors = []
        
        # Validate amount
        if not isinstance(self.amount, (int, float)):
            errors.append("Amount must be a number")
        elif self.amount <= 0:
            errors.append("Amount must be positive")
        
        # Validate description
        if not isinstance(self.description, str):
            errors.append("Description must be a string")
        elif len(self.description.strip()) == 0:
            errors.append("Description cannot be empty")
        elif len(self.description) > 200:
            errors.append("Description cannot exceed 200 characters")
        
        # Validate category
        if not isinstance(self.category, str):
            errors.append("Category must be a string")
        elif len(self.category.strip()) == 0:
            errors.append("Category cannot be empty")
        elif len(self.category) > 50:
            errors.append("Category cannot exceed 50 characters")
        
        # Validate user_id
        if not isinstance(self.user_id, str):
            errors.append("User ID must be a string")
        elif len(self.user_id.strip()) == 0:
            errors.append("User ID cannot be empty")
        
        if errors:
            return ValidationResult.failure(errors)
        return ValidationResult.success()
    
    def to_sheet_row(self) -> Tuple[str, str, str, float, str]:
        """
        Convert expense to Google Sheets row format.
        
        Returns:
            Tuple of (date, time, category, amount, description) matching
            the Google Sheets column order specified in the design:
            - Column A: Date (YYYY-MM-DD)
            - Column B: Time (HH:MM:SS)
            - Column C: Category
            - Column D: Amount
            - Column E: Description
        """
        date_str = self.timestamp.strftime('%Y-%m-%d')
        time_str = self.timestamp.strftime('%H:%M:%S')
        return (date_str, time_str, self.category, self.amount, self.description)


@dataclass
class Category:
    """
    Represents an expense category.
    
    Attributes:
        id: Unique identifier (UUID)
        user_id: Telegram user ID
        name: Category name (1-50 characters, alphanumeric with spaces/hyphens/underscores)
        created_at: When the category was created
    """
    id: str
    user_id: str
    name: str
    created_at: datetime
    
    @classmethod
    def create(cls, user_id: str, name: str) -> 'Category':
        """
        Create a new Category instance with generated ID and timestamp.
        
        Args:
            user_id: Telegram user ID
            name: Category name
            
        Returns:
            New Category instance
        """
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            name=name,
            created_at=datetime.now()
        )
    
    def validate(self) -> ValidationResult:
        """
        Validate category data according to business rules.
        
        Validation Rules:
        - Name must be non-empty string (max 50 characters)
        - Name cannot contain special characters (only alphanumeric, spaces, hyphens, underscores)
        
        Returns:
            ValidationResult indicating success or failure with error messages
        """
        errors = []
        
        # Validate name
        if not isinstance(self.name, str):
            errors.append("Category name must be a string")
        elif len(self.name.strip()) == 0:
            errors.append("Category name cannot be empty")
        elif len(self.name) > 50:
            errors.append("Category name cannot exceed 50 characters")
        else:
            # Check for valid characters (alphanumeric, spaces, hyphens, underscores)
            if not re.match(r'^[a-zA-Z0-9 _-]+$', self.name):
                errors.append("Category name can only contain letters, numbers, spaces, hyphens, and underscores")
        
        # Validate user_id
        if not isinstance(self.user_id, str):
            errors.append("User ID must be a string")
        elif len(self.user_id.strip()) == 0:
            errors.append("User ID cannot be empty")
        
        if errors:
            return ValidationResult.failure(errors)
        return ValidationResult.success()


@dataclass
class UserConfig:
    """
    Represents user configuration including Google Sheets link.
    
    Attributes:
        user_id: Telegram user ID
        sheet_link: Google Sheets URL
        authorized_at: When the user was authorized
    """
    user_id: str
    sheet_link: str
    authorized_at: datetime
    
    @classmethod
    def create(cls, user_id: str, sheet_link: str) -> 'UserConfig':
        """
        Create a new UserConfig instance with timestamp.
        
        Args:
            user_id: Telegram user ID
            sheet_link: Google Sheets URL
            
        Returns:
            New UserConfig instance
        """
        return cls(
            user_id=user_id,
            sheet_link=sheet_link,
            authorized_at=datetime.now()
        )
    
    def validate(self) -> ValidationResult:
        """
        Validate user config data according to business rules.
        
        Validation Rules:
        - SheetLink must be valid Google Sheets URL format
        - UserId must be valid Telegram ID (non-empty string)
        
        Returns:
            ValidationResult indicating success or failure with error messages
        """
        errors = []
        
        # Validate sheet_link
        if not isinstance(self.sheet_link, str):
            errors.append("Sheet link must be a string")
        elif len(self.sheet_link.strip()) == 0:
            errors.append("Sheet link cannot be empty")
        else:
            # Check for valid Google Sheets URL format
            sheets_pattern = r'^https://docs\.google\.com/spreadsheets/d/[a-zA-Z0-9_-]+(/.*)?$'
            if not re.match(sheets_pattern, self.sheet_link):
                errors.append("Sheet link must be a valid Google Sheets URL")
        
        # Validate user_id
        if not isinstance(self.user_id, str):
            errors.append("User ID must be a string")
        elif len(self.user_id.strip()) == 0:
            errors.append("User ID cannot be empty")
        
        if errors:
            return ValidationResult.failure(errors)
        return ValidationResult.success()
