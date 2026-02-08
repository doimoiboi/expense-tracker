# Implementation Plan: Telegram Expense Tracker

## Overview

This implementation plan breaks down the Telegram Expense Tracker into discrete coding tasks. The approach follows an incremental development strategy: starting with core data models and storage, then building the expense tracking logic, followed by Telegram bot integration, and finally Google Sheets synchronization. Each task builds on previous work to ensure continuous integration and early validation.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create Python project with virtual environment
  - Install required packages: python-telegram-bot, gspread, hypothesis, pytest
  - Create directory structure: src/, tests/unit/, tests/property/, tests/integration/
  - Set up configuration files: requirements.txt, .env.example, .gitignore
  - _Requirements: All_

- [ ] 2. Implement core data models
  - [x] 2.1 Create Expense data model with validation
    - Implement Expense dataclass with all fields
    - Add create() class method
    - Implement validate() method with all validation rules
    - Implement to_sheet_row() method with correct column order
    - _Requirements: 1.1, 1.2, 3.5, 9.1_
  
  - [ ]* 2.2 Write property test for Expense validation
    - **Property 1: Expense Creation Completeness**
    - **Validates: Requirements 1.1, 1.2**
  
  - [ ]* 2.3 Write property test for non-numeric amount rejection
    - **Property 3: Non-Numeric Amount Rejection**
    - **Validates: Requirements 1.4**
  
  - [x] 2.4 Create Category data model with validation
    - Implement Category dataclass with all fields
    - Add create() class method
    - Implement validate() method with name format rules
    - _Requirements: 7.1, 7.3_
  
  - [ ]* 2.5 Write property test for Category validation
    - **Property 19: Category Availability After Creation**
    - **Validates: Requirements 7.1**
  
  - [x] 2.6 Create UserConfig data model with validation
    - Implement UserConfig dataclass with all fields
    - Add create() class method
    - Implement validate() method for sheet link format
    - _Requirements: 2.1, 5.3_

- [ ] 3. Implement JSON-based local storage
  - [x] 3.1 Create LocalStorage class with file operations
    - Implement __init__ with data file path
    - Implement _load_data() and _save_data() methods
    - Add thread-safe file access with locking
    - Initialize default data structure if file doesn't exist
    - _Requirements: 9.1, 9.2_
  
  - [x] 3.2 Implement expense storage operations
    - Implement save_expense() method
    - Implement update_expense_sync_status() method
    - Implement delete_expense() method
    - Implement get_expenses_by_user() with optional limit
    - Implement get_expenses_by_date_range() method
    - Implement get_pending_expenses() method
    - _Requirements: 4.1, 4.2, 4.5, 9.1, 9.3_
  
  - [ ]* 3.3 Write property test for expense persistence round trip
    - **Property 29: Expense Persistence Round Trip**
    - **Validates: Requirements 9.2**
  
  - [ ]* 3.4 Write property test for expense deletion
    - **Property 13: Expense Deletion Removal**
    - **Validates: Requirements 4.5**
  
  - [x] 3.5 Implement category storage operations
    - Implement save_category() method
    - Implement delete_category() method
    - Implement get_categories_by_user() method
    - Implement get_category_by_name() method
    - Ensure default category is always present
    - _Requirements: 7.1, 7.2, 7.4, 7.5_
  
  - [ ]* 3.6 Write property test for category persistence round trip
    - **Property 31: Category Persistence Round Trip**
    - **Validates: Requirements 9.5**
  
  - [ ]* 3.7 Write property test for default category existence
    - **Property 23: Default Category Existence**
    - **Validates: Requirements 7.5**
  
  - [x] 3.8 Implement user configuration storage operations
    - Implement save_user_config() method
    - Implement get_user_config() method
    - _Requirements: 2.1, 5.3_
  
  - [ ]* 3.9 Write unit tests for LocalStorage edge cases
    - Test empty file initialization
    - Test corrupted JSON handling
    - Test concurrent access scenarios

- [x] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Implement ExpenseTrackerCore business logic
  - [x] 5.1 Create ExpenseTrackerCore class with authorization
    - Implement __init__ with LocalStorage dependency
    - Implement is_authorized() method
    - Implement authorize_user() method
    - _Requirements: 5.1, 5.2, 5.3, 5.4_
  
  - [ ]* 5.2 Write property test for authorization enforcement
    - **Property 14: Unauthorized Access Rejection**
    - **Validates: Requirements 5.2, 5.4**
  
  - [ ]* 5.3 Write property test for authorized user persistence
    - **Property 15: Authorized User Persistence**
    - **Validates: Requirements 5.3**
  
  - [x] 5.4 Implement expense operations
    - Implement create_expense() with validation and storage
    - Implement get_recent_expenses() with limit of 10
    - Implement get_expenses_by_date() with date filtering
    - Implement delete_expense() with authorization check
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 4.1, 4.2, 4.5_
  
  - [ ]* 5.5 Write property test for recent expenses limit
    - **Property 10: Recent Expenses Limit**
    - **Validates: Requirements 4.1**
  
  - [ ]* 5.6 Write property test for date filter accuracy
    - **Property 11: Date Filter Accuracy**
    - **Validates: Requirements 4.2**
  
  - [x] 5.7 Implement category operations
    - Implement add_category() with duplicate checking
    - Implement delete_category() with validation
    - Implement list_categories() method
    - Implement get_category_by_name() method
    - _Requirements: 7.1, 7.2, 7.3, 7.4_
  
  - [ ]* 5.8 Write property test for duplicate category rejection
    - **Property 21: Duplicate Category Rejection**
    - **Validates: Requirements 7.3**
  
  - [ ]* 5.9 Write property test for category deletion
    - **Property 22: Category Deletion Removal**
    - **Validates: Requirements 7.4**
  
  - [x] 5.10 Implement configuration operations
    - Implement set_sheet_link() with validation
    - Implement get_sheet_link() method
    - _Requirements: 2.1, 2.2, 2.4_
  
  - [ ]* 5.11 Write property test for sheet link validation
    - **Property 4: Valid Sheet Link Storage**
    - **Property 5: Invalid Sheet Link Rejection**
    - **Validates: Requirements 2.1, 2.2, 2.4**

- [x] 6. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Implement Google Sheets synchronization service
  - [x] 7.1 Create GoogleSheetsSyncService class
    - Implement __init__ with credentials file
    - Set up gspread client authentication
    - _Requirements: 3.1, 3.2, 3.3, 3.4_
  
  - [x] 7.2 Implement sheet operations
    - Implement validate_sheet_link() method
    - Implement initialize_sheet() with header row
    - Add helper methods for sheet access
    - _Requirements: 2.1, 2.2, 2.3_
  
  - [x] 7.3 Implement sync operations with retry logic
    - Implement sync_expense() method
    - Implement sync_with_retry() with exponential backoff (2s, 4s, 8s)
    - Implement sync_pending_expenses() method
    - Update sync status in local storage after each attempt
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 9.3_
  
  - [ ]* 7.4 Write property test for sync retry behavior
    - **Property 6: Sync Retry with Exponential Backoff**
    - **Validates: Requirements 3.2**
  
  - [ ]* 7.5 Write property test for local storage on sync failure
    - **Property 7: Local Storage on Sync Failure**
    - **Validates: Requirements 3.3**
  
  - [ ]* 7.6 Write property test for pending expense sync
    - **Property 8: Pending Expense Sync on Reconnection**
    - **Validates: Requirements 3.4**
  
  - [ ]* 7.7 Write property test for sheet data format
    - **Property 9: Sheet Data Format Consistency**
    - **Validates: Requirements 3.5**
  
  - [ ]* 7.8 Write unit tests for Google Sheets sync
    - Test API error handling
    - Test permission denied scenarios
    - Test network timeout handling

- [ ] 8. Implement Telegram bot handler
  - [x] 8.1 Create TelegramBotHandler class with command routing
    - Implement __init__ with ExpenseTrackerCore and GoogleSheetsSyncService dependencies
    - Set up command handlers registration
    - Add authorization middleware for all commands
    - _Requirements: 1.1, 5.2_
  
  - [x] 8.2 Implement expense command handlers
    - Implement handle_expense_command() with parsing
    - Parse amount, description, and optional category from message
    - Show inline keyboard if category is missing
    - Trigger sync after expense creation
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 8.1, 8.3_
  
  - [ ]* 8.3 Write property test for invalid command format rejection
    - **Property 2: Invalid Command Format Rejection**
    - **Validates: Requirements 1.3**
  
  - [x] 8.3 Implement category selection callback handler
    - Implement handle_category_selection() for inline keyboard callbacks
    - Apply selected category to pending expense
    - Complete expense creation and sync
    - _Requirements: 8.2_
  
  - [ ]* 8.4 Write property test for category selection
    - **Property 25: Category Selection Application**
    - **Validates: Requirements 8.2**
  
  - [x] 8.4 Implement category management command handlers
    - Implement handle_category_command() for add/delete/list
    - Parse category name from message
    - _Requirements: 7.1, 7.2, 7.3, 7.4_
  
  - [x] 8.5 Implement list command handler
    - Implement handle_list_command() with optional date parameter
    - Parse date from message if provided
    - Format and display expenses
    - _Requirements: 4.1, 4.2, 4.3, 4.4_
  
  - [ ]* 8.6 Write property test for expense display format
    - **Property 12: Expense Display Format Completeness**
    - **Validates: Requirements 4.3**
  
  - [x] 8.6 Implement delete command handler
    - Implement handle_delete_command() with expense ID parsing
    - Check if expense was synced and notify user accordingly
    - _Requirements: 4.5, 4.6_
  
  - [x] 8.7 Implement configuration command handler
    - Implement handle_config_command() with sheet link parsing
    - Validate and store sheet link
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  
  - [x] 8.8 Implement help command handler
    - Implement handle_help_command() with command list
    - Format help message with all available commands and syntax
    - _Requirements: 1.5_
  
  - [ ]* 8.9 Write unit test for help command
    - Test help message contains all commands
    - Test help message formatting

- [ ] 9. Implement response formatting methods
  - [x] 9.1 Implement expense confirmation formatting
    - Implement format_expense_confirmation() with all fields
    - Include sync status in message
    - _Requirements: 6.2, 6.3, 6.4_
  
  - [ ]* 9.2 Write property test for success confirmation
    - **Property 17: Success Confirmation Completeness**
    - **Property 18: Sync Status in Feedback**
    - **Validates: Requirements 6.2, 6.3, 6.4**
  
  - [x] 9.3 Implement expense list formatting
    - Implement format_expense_list() with readable layout
    - Include expense IDs for deletion
    - Handle empty list case
    - _Requirements: 4.3, 4.4_
  
  - [x] 9.4 Implement category list formatting
    - Implement format_category_list() with readable layout
    - _Requirements: 7.2_
  
  - [x] 9.5 Implement error message formatting
    - Add consistent error message format across all handlers
    - Include examples in error messages where applicable
    - _Requirements: 6.1_
  
  - [ ]* 9.6 Write property test for error message presence
    - **Property 16: Error Message Presence**
    - **Validates: Requirements 6.1**

- [ ] 10. Implement inline keyboard generation
  - [x] 10.1 Create category inline keyboard
    - Implement create_category_keyboard() with grid layout
    - Arrange categories in rows with max 3 buttons per row
    - _Requirements: 8.1, 8.4_
  
  - [ ]* 10.2 Write property test for inline keyboard layout
    - **Property 27: Inline Keyboard Layout Constraint**
    - **Validates: Requirements 8.4**
  
  - [ ]* 10.3 Write property test for inline keyboard display conditions
    - **Property 24: Inline Keyboard Display on Missing Category**
    - **Property 26: Inline Keyboard Bypass with Direct Category**
    - **Validates: Requirements 8.1, 8.3**

- [x] 11. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 12. Create main application entry point
  - [x] 12.1 Create main.py with bot initialization
    - Load configuration from environment variables
    - Initialize LocalStorage, ExpenseTrackerCore, GoogleSheetsSyncService
    - Initialize TelegramBotHandler with dependencies
    - Start bot polling
    - _Requirements: All_
  
  - [x] 12.2 Add environment configuration
    - Create .env.example with required variables
    - Document TELEGRAM_BOT_TOKEN, GOOGLE_CREDENTIALS_PATH
    - Add configuration loading with python-dotenv
    - _Requirements: All_
  
  - [x] 12.3 Add background sync scheduler
    - Implement periodic sync check every 5 minutes
    - Sync pending expenses when connection is available
    - _Requirements: 3.4_

- [ ]* 13. Write integration tests
  - [ ]* 13.1 Write end-to-end flow test
    - Test: authorize user → configure sheet → add category → create expense → verify in sheet
    - _Requirements: All_
  
  - [ ]* 13.2 Write sync recovery test
    - Test: create expenses while offline → verify local storage → restore connection → verify sync
    - _Requirements: 3.3, 3.4, 9.1, 9.2_
  
  - [ ]* 13.3 Write authorization flow test
    - Test: unauthorized user attempts commands → verify rejection
    - _Requirements: 5.1, 5.2, 5.4_

- [ ] 14. Create documentation
  - [x] 14.1 Write README.md
    - Add project overview and features
    - Add installation instructions
    - Add configuration guide
    - Add usage examples for all commands
    - Add troubleshooting section
    - _Requirements: All_
  
  - [x] 14.2 Add inline code documentation
    - Add docstrings to all classes and methods
    - Add type hints throughout codebase
    - _Requirements: All_

- [x] 15. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties with minimum 100 iterations
- Unit tests validate specific examples and edge cases
- The implementation follows a bottom-up approach: data models → storage → business logic → bot interface → sync service
- All property tests should use Hypothesis library with appropriate generators
- Each property test must include a comment tag: `# Feature: telegram-expense-tracker, Property N: [property description]`
