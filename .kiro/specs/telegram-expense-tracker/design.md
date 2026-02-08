# Design Document: Telegram Expense Tracker

## Overview

The Telegram Expense Tracker is a personal finance application that provides a CLI-like interface through Telegram for recording and managing expenses. The system consists of three main components: a Telegram bot interface, a core expense tracking engine, and a Google Sheets synchronization service. The architecture prioritizes simplicity and reliability, with local persistence ensuring no data loss even when Google Sheets sync is temporarily unavailable.

The application follows a single-user model where each bot instance is tied to one authorized Telegram user. Expenses are captured through natural command syntax, stored locally, and automatically synced to a user-configured Google Sheet for long-term storage and analysis.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    User[User via Telegram]
    Bot[Telegram Bot Handler]
    Core[Expense Tracker Core]
    Storage[Local Storage]
    Sync[Google Sheets Sync Service]
    Sheet[Google Sheet]
    
    User -->|Commands| Bot
    Bot -->|Parse & Validate| Core
    Core -->|Store| Storage
    Core -->|Trigger Sync| Sync
    Sync -->|Read Pending| Storage
    Sync -->|Write| Sheet
    Bot -->|Query| Storage
    Storage -->|Results| Bot
    Bot -->|Response| User
```

### Component Interaction Flow

1. **Command Reception**: User sends command via Telegram → Bot receives and parses
2. **Validation**: Bot validates command format and parameters
3. **Storage**: Core stores expense to local database
4. **Sync Trigger**: Core triggers async sync to Google Sheets
5. **Feedback**: Bot sends confirmation to user
6. **Background Sync**: Sync service attempts to write to Google Sheets with retry logic

### Technology Stack

- **Language**: Python 3.8+
- **Telegram Bot API**: python-telegram-bot library for bot interface and inline keyboards
- **Local Storage**: JSON files for MVP simplicity
- **Google Sheets API**: gspread library for data synchronization
- **Async Processing**: asyncio for non-blocking sync operations

## Components and Interfaces

### 1. Telegram Bot Handler

**Responsibilities:**
- Receive and parse user commands
- Display inline keyboards for category selection
- Format and send responses to user
- Handle callback queries from inline buttons

**Key Interfaces:**

```python
class TelegramBotHandler:
    """Handles Telegram bot interactions"""
    
    # Command handlers
    async def handle_expense_command(self, message: Message) -> None: ...
    async def handle_category_command(self, message: Message) -> None: ...
    async def handle_list_command(self, message: Message) -> None: ...
    async def handle_help_command(self, message: Message) -> None: ...
    async def handle_config_command(self, message: Message) -> None: ...
    
    # Callback handlers
    async def handle_category_selection(self, callback: CallbackQuery) -> None: ...
    
    # Response formatting
    def format_expense_confirmation(self, expense: Expense) -> str: ...
    def format_expense_list(self, expenses: List[Expense]) -> str: ...
    def format_category_list(self, categories: List[Category]) -> str: ...
    
    # Inline keyboard generation
    def create_category_keyboard(self, categories: List[Category]) -> InlineKeyboardMarkup: ...
```

**Command Syntax:**
- Add expense: `/expense <amount> <description> [category]` or `/e <amount> <description> [category]`
  - If category is omitted, inline keyboard will be displayed for selection
- Add category: `/addcat <category_name>` or `/ac <category_name>`
- List categories: `/categories` or `/cats`
- Delete category: `/delcat <category_name>` or `/dc <category_name>`
- List recent expenses: `/list` or `/l`
- List expenses by date: `/list <YYYY-MM-DD>`
- Delete expense: `/delete <expense_id>` or `/del <expense_id>`
- Configure sheet: `/config <sheet_link>`
- Help: `/help` or `/start`

### 2. Expense Tracker Core

**Responsibilities:**
- Validate and process expense data
- Manage category definitions
- Coordinate storage and sync operations
- Enforce business rules

**Key Interfaces:**

```python
class ExpenseTrackerCore:
    """Core business logic for expense tracking"""
    
    # Expense operations
    async def create_expense(
        self, amount: float, description: str, 
        category: Optional[str], user_id: str
    ) -> Expense: ...
    
    async def get_recent_expenses(self, user_id: str, limit: int = 10) -> List[Expense]: ...
    async def get_expenses_by_date(self, user_id: str, date: datetime.date) -> List[Expense]: ...
    async def delete_expense(self, expense_id: str, user_id: str) -> DeleteResult: ...
    
    # Category operations
    async def add_category(self, name: str, user_id: str) -> Category: ...
    async def delete_category(self, name: str, user_id: str) -> None: ...
    async def list_categories(self, user_id: str) -> List[Category]: ...
    async def get_category_by_name(self, name: str, user_id: str) -> Optional[Category]: ...
    
    # Configuration
    async def set_sheet_link(self, user_id: str, sheet_link: str) -> None: ...
    async def get_sheet_link(self, user_id: str) -> Optional[str]: ...
    
    # Authorization
    def is_authorized(self, telegram_id: str) -> bool: ...
    async def authorize_user(self, telegram_id: str) -> None: ...
```

### 3. Local Storage

**Responsibilities:**
- Persist expenses, categories, and configuration
- Track sync status for each expense
- Provide query capabilities

**Data Schema:**

```python
@dataclass
class Expense:
    id: str  # UUID
    user_id: str  # Telegram ID
    amount: float
    description: str
    category: str
    timestamp: datetime
    sync_status: Literal['pending', 'synced', 'failed']
    created_at: datetime

@dataclass
class Category:
    id: str  # UUID
    user_id: str  # Telegram ID
    name: str
    created_at: datetime

@dataclass
class UserConfig:
    user_id: str  # Telegram ID
    sheet_link: str
    authorized_at: datetime
```

**JSON File Structure:**

```json
{
  "expenses": [
    {
      "id": "uuid-string",
      "user_id": "telegram-id",
      "amount": 25.50,
      "description": "Lunch",
      "category": "Food",
      "timestamp": "2024-01-15T12:30:00",
      "sync_status": "synced",
      "created_at": "2024-01-15T12:30:00"
    }
  ],
  "categories": [
    {
      "id": "uuid-string",
      "user_id": "telegram-id",
      "name": "Food",
      "created_at": "2024-01-15T10:00:00"
    }
  ],
  "config": {
    "user_id": "telegram-id",
    "sheet_link": "https://docs.google.com/spreadsheets/d/...",
    "authorized_at": "2024-01-15T09:00:00"
  }
}
```

**Key Interfaces:**

```python
class LocalStorage:
    """JSON-based local storage for expenses, categories, and config"""
    
    def __init__(self, data_file: str = "data.json"): ...
    
    # Expense storage
    async def save_expense(self, expense: Expense) -> None: ...
    async def update_expense_sync_status(
        self, expense_id: str, status: SyncStatus
    ) -> None: ...
    async def delete_expense(self, expense_id: str) -> None: ...
    async def get_expenses_by_user(
        self, user_id: str, limit: Optional[int] = None
    ) -> List[Expense]: ...
    async def get_expenses_by_date_range(
        self, user_id: str, start_date: datetime.date, end_date: datetime.date
    ) -> List[Expense]: ...
    async def get_pending_expenses(self, user_id: str) -> List[Expense]: ...
    
    # Category storage
    async def save_category(self, category: Category) -> None: ...
    async def delete_category(self, category_id: str) -> None: ...
    async def get_categories_by_user(self, user_id: str) -> List[Category]: ...
    async def get_category_by_name(
        self, user_id: str, name: str
    ) -> Optional[Category]: ...
    
    # Configuration storage
    async def save_user_config(self, config: UserConfig) -> None: ...
    async def get_user_config(self, user_id: str) -> Optional[UserConfig]: ...
    
    # Internal methods
    def _load_data(self) -> Dict: ...
    def _save_data(self, data: Dict) -> None: ...
```

### 4. Google Sheets Sync Service

**Responsibilities:**
- Authenticate with Google Sheets API
- Write expense data to configured sheet
- Implement retry logic with exponential backoff
- Update sync status in local storage

**Key Interfaces:**

```python
class GoogleSheetsSyncService:
    """Handles synchronization with Google Sheets"""
    
    def __init__(self, credentials_file: str): ...
    
    # Sync operations
    async def sync_expense(
        self, expense: Expense, sheet_link: str
    ) -> SyncResult: ...
    async def sync_pending_expenses(self, user_id: str) -> List[SyncResult]: ...
    
    # Sheet operations
    async def validate_sheet_link(self, sheet_link: str) -> bool: ...
    async def initialize_sheet(self, sheet_link: str) -> None: ...
    
    # Retry logic
    async def sync_with_retry(
        self, expense: Expense, sheet_link: str, max_retries: int = 3
    ) -> SyncResult: ...

@dataclass
class SyncResult:
    success: bool
    expense_id: str
    error: Optional[str] = None
    retry_count: int = 0
```

**Sheet Format:**
- Column A: Date (YYYY-MM-DD)
- Column B: Time (HH:MM:SS)
- Column C: Category
- Column D: Amount
- Column E: Description

## Data Models

### Expense

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Tuple
import uuid

SyncStatus = Literal['pending', 'synced', 'failed']

@dataclass
class Expense:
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
        cls, user_id: str, amount: float, 
        description: str, category: str
    ) -> 'Expense':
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
        """Validate expense data"""
        ...
    
    def to_sheet_row(self) -> Tuple[str, str, str, float, str]:
        """Convert to Google Sheets row format"""
        date_str = self.timestamp.strftime('%Y-%m-%d')
        time_str = self.timestamp.strftime('%H:%M:%S')
        return (date_str, time_str, self.category, self.amount, self.description)
```

**Validation Rules:**
- Amount must be positive number
- Description must be non-empty string (max 200 characters)
- Category must be non-empty string (max 50 characters)
- UserId must be valid Telegram ID

### Category

```python
from dataclasses import dataclass
from datetime import datetime
import uuid
import re

@dataclass
class Category:
    id: str
    user_id: str
    name: str
    created_at: datetime
    
    @classmethod
    def create(cls, user_id: str, name: str) -> 'Category':
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            name=name,
            created_at=datetime.now()
        )
    
    def validate(self) -> ValidationResult:
        """Validate category data"""
        ...
```

**Validation Rules:**
- Name must be non-empty string (max 50 characters)
- Name must be unique per user
- Name cannot contain special characters (only alphanumeric, spaces, hyphens, underscores)

### UserConfig

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class UserConfig:
    user_id: str
    sheet_link: str
    authorized_at: datetime
    
    @classmethod
    def create(cls, user_id: str, sheet_link: str) -> 'UserConfig':
        return cls(
            user_id=user_id,
            sheet_link=sheet_link,
            authorized_at=datetime.now()
        )
    
    def validate(self) -> ValidationResult:
        """Validate user config data"""
        ...
```

**Validation Rules:**
- SheetLink must be valid Google Sheets URL format
- UserId must be valid Telegram ID


## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property 1: Expense Creation Completeness

*For any* valid amount, description, and optional category, when a user creates an expense, the stored Expense_Entry should contain all provided fields plus a timestamp.

**Validates: Requirements 1.1, 1.2**

### Property 2: Invalid Command Format Rejection

*For any* malformed expense command (missing required fields, incorrect order, invalid syntax), the system should return an error message describing the expected format.

**Validates: Requirements 1.3**

### Property 3: Non-Numeric Amount Rejection

*For any* non-numeric string provided as an amount, the system should reject the expense creation and return an error message.

**Validates: Requirements 1.4**

### Property 4: Valid Sheet Link Storage

*For any* valid Google Sheets URL, when configured by the user, the system should store the link and make it available for sync operations.

**Validates: Requirements 2.1, 2.4**

### Property 5: Invalid Sheet Link Rejection

*For any* invalid URL format, the system should reject the sheet link configuration and return an error message.

**Validates: Requirements 2.2**

### Property 6: Sync Retry with Exponential Backoff

*For any* expense that fails to sync, the system should retry up to 3 times with exponentially increasing delays between attempts.

**Validates: Requirements 3.2**

### Property 7: Local Storage on Sync Failure

*For any* expense that fails to sync after all retries, the system should mark it as pending in local storage and notify the user.

**Validates: Requirements 3.3**

### Property 8: Pending Expense Sync on Reconnection

*For any* set of pending expenses, when the Google Sheets connection is restored, all pending expenses should be synced.

**Validates: Requirements 3.4**

### Property 9: Sheet Data Format Consistency

*For any* expense written to Google Sheets, the row should contain exactly 5 columns in order: date, time, category, amount, description.

**Validates: Requirements 3.5**

### Property 10: Recent Expenses Limit

*For any* user with N expenses where N >= 10, requesting recent expenses should return exactly the 10 most recent expenses ordered by timestamp descending.

**Validates: Requirements 4.1**

### Property 11: Date Filter Accuracy

*For any* specific date and set of expenses, the filtered results should include all and only expenses with timestamps matching that date.

**Validates: Requirements 4.2**

### Property 12: Expense Display Format Completeness

*For any* expense, the formatted display string should contain the date, amount, description, category, and expense ID fields.

**Validates: Requirements 4.3**

### Property 13: Expense Deletion Removal

*For any* existing expense, after deletion, it should not appear in any expense list queries.

**Validates: Requirements 4.5**

### Property 14: Unauthorized Access Rejection

*For any* Telegram ID that is not the authorized user, all command attempts should be rejected with an access denied message.

**Validates: Requirements 5.2, 5.4**

### Property 15: Authorized User Persistence

*For any* authorized Telegram ID, after system restart, the same Telegram ID should remain authorized.

**Validates: Requirements 5.3**

### Property 16: Error Message Presence

*For any* failed command or operation, the system should return a non-empty error message to the user.

**Validates: Requirements 6.1**

### Property 17: Success Confirmation Completeness

*For any* successfully created expense, the confirmation message should include the amount, description, category, and timestamp.

**Validates: Requirements 6.2**

### Property 18: Sync Status in Feedback

*For any* expense creation, the response message should indicate whether the expense was synced to Google Sheets or stored locally pending sync.

**Validates: Requirements 6.3, 6.4**

### Property 19: Category Availability After Creation

*For any* newly created category, it should immediately appear in the list of available categories and be usable for expense entries.

**Validates: Requirements 7.1**

### Property 20: Category List Completeness

*For any* user with N defined categories, listing categories should return all N categories.

**Validates: Requirements 7.2**

### Property 21: Duplicate Category Rejection

*For any* existing category name, attempting to create another category with the same name should be rejected with an error message.

**Validates: Requirements 7.3**

### Property 22: Category Deletion Removal

*For any* existing category, after deletion, it should not appear in the categories list and should not be available for new expenses.

**Validates: Requirements 7.4**

### Property 23: Default Category Existence

*For any* system state, there should always be at least one category available (the default category).

**Validates: Requirements 7.5**

### Property 24: Inline Keyboard Display on Missing Category

*For any* expense command without a category parameter, the system should display an inline keyboard with all available categories.

**Validates: Requirements 8.1**

### Property 25: Category Selection Application

*For any* category selected via inline keyboard, the created expense should have that category assigned.

**Validates: Requirements 8.2**

### Property 26: Inline Keyboard Bypass with Direct Category

*For any* expense command that includes a category parameter, the system should create the expense without displaying an inline keyboard.

**Validates: Requirements 8.3**

### Property 27: Inline Keyboard Layout Constraint

*For any* inline keyboard with N categories, the keyboard should be arranged in rows with a maximum of 3 buttons per row.

**Validates: Requirements 8.4**

### Property 28: Local Storage Before Sync

*For any* expense creation, the expense should be persisted to local storage before any sync attempt to Google Sheets begins.

**Validates: Requirements 9.1**

### Property 29: Expense Persistence Round Trip

*For any* set of expenses, after storing them and restarting the system, all expenses should be retrievable with identical data.

**Validates: Requirements 9.2**

### Property 30: Sync Status Update on Success

*For any* expense that successfully syncs to Google Sheets, its sync status should be updated from 'pending' to 'synced'.

**Validates: Requirements 9.3, 9.4**

### Property 31: Category Persistence Round Trip

*For any* set of categories, after adding/deleting them and restarting the system, the category list should reflect all changes.

**Validates: Requirements 9.5**

## Error Handling

### Error Categories

**1. Input Validation Errors**
- Invalid command format
- Non-numeric amount
- Empty or oversized description
- Invalid category name format
- Invalid sheet link format

**Response Strategy:** Return immediate error message with clear explanation and example of correct format.

**2. Authorization Errors**
- Unauthorized Telegram ID
- Missing user configuration

**Response Strategy:** Return access denied message. For missing configuration, guide user through setup process.

**3. External Service Errors**
- Google Sheets API unavailable
- Network timeout
- Permission denied on sheet
- Rate limiting

**Response Strategy:** 
- Store expense locally with 'pending' status
- Notify user of local storage
- Implement retry with exponential backoff
- Background sync when service recovers

**4. Data Integrity Errors**
- Duplicate category name
- Missing default category
- Corrupted local storage

**Response Strategy:**
- Reject operations that would violate constraints
- Auto-repair missing default category
- Log corruption errors and attempt recovery

### Error Response Format

All error messages should follow this structure:
```
❌ Error: [Brief description]

[Detailed explanation]

Example: [Correct usage example if applicable]
```

### Retry Logic

For Google Sheets sync failures:
- Attempt 1: Immediate
- Attempt 2: After 2 seconds
- Attempt 3: After 4 seconds
- Attempt 4: After 8 seconds

After all retries fail:
- Mark expense as 'pending'
- Notify user
- Schedule background sync check every 5 minutes

## Testing Strategy

### Dual Testing Approach

This feature requires both unit testing and property-based testing for comprehensive coverage:

**Unit Tests** focus on:
- Specific command parsing examples
- Edge cases (empty lists, no categories, first-time setup)
- Error message content verification
- Integration between components
- Telegram API callback handling

**Property-Based Tests** focus on:
- Universal properties across all valid inputs
- Data validation rules
- Persistence and round-trip properties
- Authorization enforcement
- Format consistency

### Property-Based Testing Configuration

**Library Selection:**
- **Python**: Hypothesis

**Test Configuration:**
- Minimum 100 iterations per property test
- Each test must reference its design property number
- Tag format: `# Feature: telegram-expense-tracker, Property N: [property description]`

**Generator Requirements:**

For comprehensive property testing, implement these generators:

```python
from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

# Amount generator: positive numbers with 2 decimal places
@st.composite
def generate_amount(draw) -> float:
    return round(draw(st.floats(min_value=0.01, max_value=999999.99)), 2)

# Description generator: non-empty strings, 1-200 chars
def generate_description() -> SearchStrategy[str]:
    return st.text(min_size=1, max_size=200, alphabet=st.characters(blacklist_categories=['Cc', 'Cs']))

# Category generator: alphanumeric with spaces/hyphens/underscores, 1-50 chars
def generate_category_name() -> SearchStrategy[str]:
    return st.text(
        min_size=1, max_size=50,
        alphabet=st.characters(whitelist_categories=['L', 'N'], whitelist_characters=' -_')
    )

# Telegram ID generator: valid Telegram user IDs
def generate_telegram_id() -> SearchStrategy[str]:
    return st.integers(min_value=1, max_value=2147483647).map(str)

# Date generator: valid dates within reasonable range
def generate_date() -> SearchStrategy[datetime.date]:
    return st.dates(min_value=datetime.date(2020, 1, 1), max_value=datetime.date(2030, 12, 31))

# Sheet link generator: valid Google Sheets URLs
def generate_sheet_link() -> SearchStrategy[str]:
    sheet_id = st.text(min_size=44, max_size=44, alphabet=st.characters(whitelist_categories=['L', 'N'], whitelist_characters='-_'))
    return sheet_id.map(lambda id: f"https://docs.google.com/spreadsheets/d/{id}")

# Invalid input generators for error testing
def generate_invalid_amount() -> SearchStrategy[str]:
    return st.one_of(
        st.text(alphabet=st.characters(whitelist_categories=['L'])),
        st.just(""),
        st.just("abc"),
        st.just("-10")
    )

def generate_invalid_sheet_link() -> SearchStrategy[str]:
    return st.one_of(
        st.just("not-a-url"),
        st.just("http://example.com"),
        st.just(""),
        st.text(max_size=10)
    )

def generate_malformed_command() -> SearchStrategy[str]:
    return st.one_of(
        st.just("/expense"),
        st.just("/expense abc"),
        st.just("/e"),
        st.text(max_size=5)
    )
```

### Test Organization

```
tests/
├── unit/
│   ├── test_telegram_bot_handler.py
│   ├── test_expense_tracker_core.py
│   ├── test_local_storage.py
│   └── test_google_sheets_sync.py
├── property/
│   ├── test_expense_creation_properties.py
│   ├── test_category_management_properties.py
│   ├── test_authorization_properties.py
│   ├── test_persistence_properties.py
│   └── test_sync_properties.py
└── integration/
    ├── test_end_to_end_flow.py
    └── test_sync_recovery.py
```

### Critical Test Scenarios

**Unit Test Examples:**
- Help command returns formatted command list
- Empty expense list returns "no expenses found" message
- First-time user setup flow
- Inline keyboard with 7 categories creates 3 rows (3+3+1)

**Property Test Examples:**
- Property 1: All valid expense inputs create complete expense entries
- Property 13: All unauthorized IDs are rejected
- Property 28: All expenses survive system restart
- Property 30: Category changes persist across restarts

**Integration Test Examples:**
- Complete flow: authorize user → configure sheet → add category → create expense → verify in sheet
- Sync recovery: create expenses while offline → verify local storage → restore connection → verify sync

### Mocking Strategy

**Mock Google Sheets API** for:
- Controlled failure scenarios
- Retry logic testing
- Permission error simulation

**Mock Telegram API** for:
- Command message simulation
- Callback query simulation
- Response verification

**Use Real Local Storage** for:
- Persistence testing
- Round-trip properties
- Data integrity verification

### Success Criteria

Tests pass when:
- All unit tests pass with >90% code coverage
- All property tests pass with 100 iterations each
- Integration tests verify end-to-end flows
- Error scenarios are handled gracefully
- No data loss occurs in any failure scenario
