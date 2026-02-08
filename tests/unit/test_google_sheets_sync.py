"""Unit tests for GoogleSheetsSyncService class."""

import pytest
import os
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from src.sync import GoogleSheetsSyncService
import gspread


class TestGoogleSheetsSyncServiceInit:
    """Tests for GoogleSheetsSyncService initialization."""
    
    def test_init_with_missing_credentials_file(self):
        """Test that __init__ raises FileNotFoundError when credentials file doesn't exist."""
        non_existent_file = "non_existent_credentials.json"
        
        with pytest.raises(FileNotFoundError) as exc_info:
            GoogleSheetsSyncService(non_existent_file)
        
        assert "Credentials file not found" in str(exc_info.value)
        assert non_existent_file in str(exc_info.value)
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_init_with_valid_credentials_file(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that __init__ successfully creates client with valid credentials."""
        # Create a temporary credentials file
        creds_file = tmp_path / "test_credentials.json"
        creds_data = {
            "type": "service_account",
            "project_id": "test-project",
            "private_key_id": "test-key-id",
            "private_key": "-----BEGIN PRIVATE KEY-----\ntest\n-----END PRIVATE KEY-----\n",
            "client_email": "test@test-project.iam.gserviceaccount.com",
            "client_id": "123456789",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs"
        }
        creds_file.write_text(json.dumps(creds_data))
        
        # Mock the credentials and client
        mock_credentials = Mock()
        mock_from_json.return_value = mock_credentials
        mock_client = Mock()
        mock_authorize.return_value = mock_client
        
        # Initialize the service
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Verify credentials were loaded with correct scope
        mock_from_json.assert_called_once()
        call_args = mock_from_json.call_args
        assert call_args[0][0] == str(creds_file)
        scope = call_args[0][1]
        assert 'https://spreadsheets.google.com/feeds' in scope
        assert 'https://www.googleapis.com/auth/drive' in scope
        
        # Verify client was authorized
        mock_authorize.assert_called_once_with(mock_credentials)
        
        # Verify service has the client
        assert service.client == mock_client
        assert service.credentials_file == str(creds_file)
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    def test_init_with_invalid_credentials_format(
        self, mock_from_json, tmp_path
    ):
        """Test that __init__ raises ValueError when credentials file is invalid."""
        # Create a temporary credentials file with invalid content
        creds_file = tmp_path / "invalid_credentials.json"
        creds_file.write_text("invalid json content")
        
        # Mock the credentials loading to raise an exception
        mock_from_json.side_effect = Exception("Invalid credentials format")
        
        # Attempt to initialize the service
        with pytest.raises(ValueError) as exc_info:
            GoogleSheetsSyncService(str(creds_file))
        
        assert "Failed to authenticate with Google Sheets API" in str(exc_info.value)
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_init_authentication_failure(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that __init__ raises ValueError when authentication fails."""
        # Create a temporary credentials file
        creds_file = tmp_path / "test_credentials.json"
        creds_data = {"type": "service_account"}
        creds_file.write_text(json.dumps(creds_data))
        
        # Mock successful credential loading but failed authorization
        mock_credentials = Mock()
        mock_from_json.return_value = mock_credentials
        mock_authorize.side_effect = Exception("Authentication failed")
        
        # Attempt to initialize the service
        with pytest.raises(ValueError) as exc_info:
            GoogleSheetsSyncService(str(creds_file))
        
        assert "Failed to authenticate with Google Sheets API" in str(exc_info.value)
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_init_stores_credentials_file_path(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that __init__ stores the credentials file path."""
        # Create a temporary credentials file
        creds_file = tmp_path / "test_credentials.json"
        creds_data = {"type": "service_account"}
        creds_file.write_text(json.dumps(creds_data))
        
        # Mock the credentials and client
        mock_credentials = Mock()
        mock_from_json.return_value = mock_credentials
        mock_client = Mock()
        mock_authorize.return_value = mock_client
        
        # Initialize the service
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Verify the credentials file path is stored
        assert service.credentials_file == str(creds_file)



class TestValidateSheetLink:
    """Tests for validate_sheet_link method."""
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_validate_sheet_link_with_valid_url(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that validate_sheet_link returns True for valid Google Sheets URLs."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        mock_authorize.return_value = Mock()
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test various valid URL formats
        valid_urls = [
            "https://docs.google.com/spreadsheets/d/abc123/edit",
            "https://docs.google.com/spreadsheets/d/abc123",
            "https://docs.google.com/spreadsheets/d/1234567890abcdefghijklmnopqrstuvwxyz/edit#gid=0",
            "https://docs.google.com/spreadsheets/d/abc-123_XYZ/edit",
        ]
        
        for url in valid_urls:
            assert service.validate_sheet_link(url) is True, f"Failed for URL: {url}"
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_validate_sheet_link_with_invalid_url(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that validate_sheet_link returns False for invalid URLs."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        mock_authorize.return_value = Mock()
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test various invalid URLs
        invalid_urls = [
            "https://example.com/not-a-sheet",
            "http://docs.google.com/spreadsheets/d/abc123",  # http instead of https
            "https://docs.google.com/document/d/abc123",  # document instead of spreadsheet
            "not-a-url",
            "",
            "https://sheets.google.com/abc123",
        ]
        
        for url in invalid_urls:
            assert service.validate_sheet_link(url) is False, f"Should fail for URL: {url}"
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_validate_sheet_link_with_none_or_non_string(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that validate_sheet_link returns False for None or non-string inputs."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        mock_authorize.return_value = Mock()
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test None and non-string inputs
        assert service.validate_sheet_link(None) is False
        assert service.validate_sheet_link(123) is False
        assert service.validate_sheet_link([]) is False
        assert service.validate_sheet_link({}) is False


class TestInitializeSheet:
    """Tests for initialize_sheet method."""
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_initialize_sheet_with_valid_url(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that initialize_sheet adds headers to an empty sheet."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        
        # Mock the client and sheet
        mock_sheet = Mock()
        mock_sheet.row_values.return_value = []  # Empty first row
        mock_spreadsheet = Mock()
        mock_spreadsheet.sheet1 = mock_sheet
        mock_client = Mock()
        mock_client.open_by_key.return_value = mock_spreadsheet
        mock_authorize.return_value = mock_client
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test
        sheet_link = "https://docs.google.com/spreadsheets/d/abc123/edit"
        service.initialize_sheet(sheet_link)
        
        # Verify headers were added
        mock_sheet.update.assert_called_once_with(
            'A1:E1', 
            [['Date', 'Time', 'Category', 'Amount', 'Description']]
        )
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_initialize_sheet_with_existing_headers(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that initialize_sheet doesn't overwrite existing headers."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        
        # Mock the client and sheet with existing headers
        mock_sheet = Mock()
        mock_sheet.row_values.return_value = ['Date', 'Time', 'Category', 'Amount', 'Description']
        mock_spreadsheet = Mock()
        mock_spreadsheet.sheet1 = mock_sheet
        mock_client = Mock()
        mock_client.open_by_key.return_value = mock_spreadsheet
        mock_authorize.return_value = mock_client
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test
        sheet_link = "https://docs.google.com/spreadsheets/d/abc123/edit"
        service.initialize_sheet(sheet_link)
        
        # Verify headers were NOT added (update not called)
        mock_sheet.update.assert_not_called()
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_initialize_sheet_with_invalid_url(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that initialize_sheet raises ValueError for invalid URLs."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        mock_authorize.return_value = Mock()
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test
        invalid_url = "https://example.com/not-a-sheet"
        with pytest.raises(ValueError) as exc_info:
            service.initialize_sheet(invalid_url)
        
        assert "Invalid Google Sheets URL" in str(exc_info.value)
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_initialize_sheet_with_nonexistent_sheet(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that initialize_sheet raises SpreadsheetNotFound for nonexistent sheets."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        
        # Mock the client to raise SpreadsheetNotFound
        mock_client = Mock()
        mock_client.open_by_key.side_effect = gspread.exceptions.SpreadsheetNotFound("Not found")
        mock_authorize.return_value = mock_client
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test
        sheet_link = "https://docs.google.com/spreadsheets/d/nonexistent/edit"
        with pytest.raises(gspread.exceptions.SpreadsheetNotFound):
            service.initialize_sheet(sheet_link)
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_initialize_sheet_with_permission_error(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that initialize_sheet raises PermissionError for access denied."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        
        # Mock the client to raise APIError with permission message
        # Create a proper mock response object
        mock_response = Mock()
        mock_response.text = "Permission denied"
        mock_response.json.return_value = {"error": "Permission denied"}
        
        api_error = gspread.exceptions.APIError(mock_response)
        mock_client = Mock()
        mock_client.open_by_key.side_effect = api_error
        mock_authorize.return_value = mock_client
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test
        sheet_link = "https://docs.google.com/spreadsheets/d/abc123/edit"
        with pytest.raises(PermissionError) as exc_info:
            service.initialize_sheet(sheet_link)
        
        assert "doesn't have access" in str(exc_info.value)


class TestGetSheet:
    """Tests for _get_sheet helper method."""
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_get_sheet_with_valid_url(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that _get_sheet returns the first worksheet for a valid URL."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        
        # Mock the client and sheet
        mock_sheet = Mock()
        mock_spreadsheet = Mock()
        mock_spreadsheet.sheet1 = mock_sheet
        mock_client = Mock()
        mock_client.open_by_key.return_value = mock_spreadsheet
        mock_authorize.return_value = mock_client
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test
        sheet_link = "https://docs.google.com/spreadsheets/d/abc123/edit"
        result = service._get_sheet(sheet_link)
        
        # Verify
        assert result == mock_sheet
        mock_client.open_by_key.assert_called_once_with('abc123')
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_get_sheet_with_invalid_url(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that _get_sheet raises ValueError for invalid URLs."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        mock_authorize.return_value = Mock()
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test
        invalid_url = "https://example.com/not-a-sheet"
        with pytest.raises(ValueError) as exc_info:
            service._get_sheet(invalid_url)
        
        assert "Invalid Google Sheets URL" in str(exc_info.value)
    
    @patch('src.sync.ServiceAccountCredentials.from_json_keyfile_name')
    @patch('src.sync.gspread.authorize')
    def test_get_sheet_extracts_correct_sheet_id(
        self, mock_authorize, mock_from_json, tmp_path
    ):
        """Test that _get_sheet correctly extracts the sheet ID from various URL formats."""
        # Setup
        creds_file = tmp_path / "test_credentials.json"
        creds_file.write_text(json.dumps({"type": "service_account"}))
        mock_from_json.return_value = Mock()
        
        # Mock the client
        mock_sheet = Mock()
        mock_spreadsheet = Mock()
        mock_spreadsheet.sheet1 = mock_sheet
        mock_client = Mock()
        mock_client.open_by_key.return_value = mock_spreadsheet
        mock_authorize.return_value = mock_client
        
        service = GoogleSheetsSyncService(str(creds_file))
        
        # Test various URL formats
        test_cases = [
            ("https://docs.google.com/spreadsheets/d/abc123/edit", "abc123"),
            ("https://docs.google.com/spreadsheets/d/xyz-789_ABC/edit#gid=0", "xyz-789_ABC"),
            ("https://docs.google.com/spreadsheets/d/1234567890", "1234567890"),
        ]
        
        for url, expected_id in test_cases:
            mock_client.open_by_key.reset_mock()
            service._get_sheet(url)
            mock_client.open_by_key.assert_called_once_with(expected_id)
