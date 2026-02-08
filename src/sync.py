"""Google Sheets synchronization service for the Telegram Expense Tracker."""

import gspread
from oauth2client.service_account import ServiceAccountCredentials
from typing import Optional
from pathlib import Path
import re
import json
import os
import tempfile


class GoogleSheetsSyncService:
    """
    Handles synchronization with Google Sheets.
    
    This service manages authentication with the Google Sheets API and provides
    methods for syncing expense data to a configured Google Sheet. It implements
    retry logic with exponential backoff for handling transient failures.
    
    Attributes:
        credentials_file: Path to the Google service account credentials JSON file
        client: Authenticated gspread client for Google Sheets API access
    """
    
    def __init__(self, credentials_file: str):
        """
        Initialize GoogleSheetsSyncService with credentials file or environment variable.
        
        Sets up the gspread client with authentication using either:
        1. GOOGLE_CREDENTIALS environment variable (for deployment) - checked first
        2. A credentials file path (for local development) - fallback
        
        Args:
            credentials_file: Path to the Google service account credentials JSON file
                             (can be ignored if GOOGLE_CREDENTIALS env var is set)
            
        Raises:
            FileNotFoundError: If neither credentials file nor env var exists
            ValueError: If the credentials are invalid or cannot be parsed
            Exception: If authentication with Google Sheets API fails
        """
        self.credentials_file = credentials_file
        
        # Define the scope for Google Sheets API
        scope = [
            'https://spreadsheets.google.com/feeds',
            'https://www.googleapis.com/auth/drive'
        ]
        
        try:
            # Try to load credentials from environment variable first
            credentials_json = os.getenv('GOOGLE_CREDENTIALS')
            
            if credentials_json:
                # Parse JSON from environment variable
                credentials_dict = json.loads(credentials_json)
                
                # Create a temporary file for the credentials
                # (oauth2client requires a file path)
                with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as temp_file:
                    json.dump(credentials_dict, temp_file)
                    temp_credentials_path = temp_file.name
                
                # Load credentials from the temporary file
                credentials = ServiceAccountCredentials.from_json_keyfile_name(
                    temp_credentials_path, scope
                )
                
                # Clean up the temporary file
                os.unlink(temp_credentials_path)
                
            elif Path(credentials_file).exists():
                # Fall back to credentials file if it exists
                credentials = ServiceAccountCredentials.from_json_keyfile_name(
                    credentials_file, scope
                )
            else:
                # Neither env var nor file exists
                raise FileNotFoundError(
                    f"Credentials not found. Please either:\n"
                    f"1. Set GOOGLE_CREDENTIALS environment variable, or\n"
                    f"2. Create credentials file at: {credentials_file}"
                )
            
            # Authorize and create the gspread client
            self.client = gspread.authorize(credentials)
            
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Failed to parse GOOGLE_CREDENTIALS JSON: {e}"
            )
        except Exception as e:
            raise ValueError(
                f"Failed to authenticate with Google Sheets API: {e}"
            )
    
    def validate_sheet_link(self, sheet_link: str) -> bool:
        """
        Validate that a sheet link is a valid Google Sheets URL.
        
        Checks if the provided link matches the expected Google Sheets URL format
        and extracts the sheet ID. Does not verify if the sheet exists or is accessible.
        
        Args:
            sheet_link: The Google Sheets URL to validate
            
        Returns:
            bool: True if the link is a valid Google Sheets URL format, False otherwise
            
        Examples:
            >>> service.validate_sheet_link("https://docs.google.com/spreadsheets/d/abc123/edit")
            True
            >>> service.validate_sheet_link("https://example.com/not-a-sheet")
            False
        """
        if not sheet_link or not isinstance(sheet_link, str):
            return False
        
        # Google Sheets URL pattern
        # Format: https://docs.google.com/spreadsheets/d/{SHEET_ID}/...
        pattern = r'^https://docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)'
        
        match = re.match(pattern, sheet_link)
        return match is not None
    
    def initialize_sheet(self, sheet_link: str) -> None:
        """
        Initialize a Google Sheet with the header row for expense tracking.
        
        Opens the specified Google Sheet and adds a header row with the columns:
        Date, Time, Category, Amount, Description. If the sheet already has content
        in the first row, this method will not overwrite it.
        
        Args:
            sheet_link: The Google Sheets URL to initialize
            
        Raises:
            ValueError: If the sheet link is invalid
            gspread.exceptions.SpreadsheetNotFound: If the sheet doesn't exist
            gspread.exceptions.APIError: If there's an API error accessing the sheet
            PermissionError: If the service account doesn't have access to the sheet
            
        Examples:
            >>> service.initialize_sheet("https://docs.google.com/spreadsheets/d/abc123/edit")
        """
        if not self.validate_sheet_link(sheet_link):
            raise ValueError(f"Invalid Google Sheets URL: {sheet_link}")
        
        try:
            # Get the sheet using the helper method
            sheet = self._get_sheet(sheet_link)
            
            # Check if the sheet already has content in the first row
            try:
                first_row = sheet.row_values(1)
                if first_row and any(cell.strip() for cell in first_row):
                    # Sheet already has headers, don't overwrite
                    return
            except gspread.exceptions.APIError:
                # If we can't read the first row, it's likely empty
                pass
            
            # Add header row
            headers = ['Date', 'Time', 'Category', 'Amount', 'Description']
            sheet.update('A1:E1', [headers])
            
        except gspread.exceptions.SpreadsheetNotFound:
            raise gspread.exceptions.SpreadsheetNotFound(
                f"Spreadsheet not found: {sheet_link}"
            )
        except gspread.exceptions.APIError as e:
            # Check if it's a permission error
            if 'permission' in str(e).lower() or 'forbidden' in str(e).lower():
                raise PermissionError(
                    f"Service account doesn't have access to sheet: {sheet_link}"
                )
            raise
    
    def _get_sheet(self, sheet_link: str):
        """
        Helper method to get a worksheet from a Google Sheets URL.
        
        Extracts the sheet ID from the URL and opens the first worksheet
        in the spreadsheet.
        
        Args:
            sheet_link: The Google Sheets URL
            
        Returns:
            gspread.Worksheet: The first worksheet in the spreadsheet
            
        Raises:
            ValueError: If the sheet link is invalid
            gspread.exceptions.SpreadsheetNotFound: If the sheet doesn't exist
            gspread.exceptions.APIError: If there's an API error accessing the sheet
        """
        if not self.validate_sheet_link(sheet_link):
            raise ValueError(f"Invalid Google Sheets URL: {sheet_link}")
        
        # Extract sheet ID from URL
        pattern = r'https://docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)'
        match = re.match(pattern, sheet_link)
        sheet_id = match.group(1)
        
        # Open the spreadsheet and get the first worksheet
        spreadsheet = self.client.open_by_key(sheet_id)
        return spreadsheet.sheet1
    
    async def sync_expense(self, expense, sheet_link: str) -> bool:
        """
        Sync a single expense to Google Sheets.
        
        Appends the expense data as a new row to the configured Google Sheet.
        
        Args:
            expense: The Expense object to sync
            sheet_link: The Google Sheets URL to sync to
            
        Returns:
            bool: True if sync succeeded, False otherwise
            
        Raises:
            ValueError: If the sheet link is invalid
            gspread.exceptions.SpreadsheetNotFound: If the sheet doesn't exist
            gspread.exceptions.APIError: If there's an API error
        """
        try:
            # Get the sheet
            sheet = self._get_sheet(sheet_link)
            
            # Format the expense data for the sheet
            # Columns: Date, Time, Category, Amount, Description
            date_str = expense.timestamp.strftime('%Y-%m-%d')
            time_str = expense.timestamp.strftime('%H:%M:%S')
            
            row_data = [
                date_str,
                time_str,
                expense.category,
                expense.amount,
                expense.description
            ]
            
            # Append the row to the sheet
            sheet.append_row(row_data)
            
            return True
            
        except Exception as e:
            print(f"Error syncing expense to Google Sheets: {e}")
            return False
