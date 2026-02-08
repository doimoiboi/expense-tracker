"""Integration tests for main.py initialization."""

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

# We'll test the initialization logic without actually starting the bot


def test_load_configuration_with_valid_env(tmp_path):
    """Test that configuration loads correctly with valid environment variables."""
    # Create a temporary .env file
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TELEGRAM_BOT_TOKEN=test_token_123\n"
        "GOOGLE_CREDENTIALS_PATH=test_credentials.json\n"
        "DATA_FILE_PATH=test_data.json\n"
        "AUTHORIZED_USER_ID=123456789\n"
    )
    
    # Mock the load_dotenv to use our temp file
    with patch('main.load_dotenv'):
        with patch.dict(os.environ, {
            'TELEGRAM_BOT_TOKEN': 'test_token_123',
            'GOOGLE_CREDENTIALS_PATH': 'test_credentials.json',
            'DATA_FILE_PATH': 'test_data.json',
            'AUTHORIZED_USER_ID': '123456789'
        }):
            from main import load_configuration
            
            config = load_configuration()
            
            assert config['bot_token'] == 'test_token_123'
            assert config['credentials_path'] == 'test_credentials.json'
            assert config['data_file_path'] == 'test_data.json'
            assert config['authorized_user_id'] == '123456789'


def test_load_configuration_missing_bot_token():
    """Test that configuration raises error when bot token is missing."""
    with patch('main.load_dotenv'):
        with patch.dict(os.environ, {}, clear=True):
            from main import load_configuration
            
            with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
                load_configuration()


def test_load_configuration_with_defaults():
    """Test that configuration uses default values when optional vars are missing."""
    with patch('main.load_dotenv'):
        with patch.dict(os.environ, {
            'TELEGRAM_BOT_TOKEN': 'test_token_123'
        }, clear=True):
            from main import load_configuration
            
            config = load_configuration()
            
            assert config['bot_token'] == 'test_token_123'
            assert config['credentials_path'] == 'credentials.json'
            assert config['data_file_path'] == 'data.json'
            assert config['authorized_user_id'] is None


@pytest.mark.asyncio
async def test_initialize_authorized_user_new_user(tmp_path):
    """Test initializing a new authorized user."""
    from src.storage import LocalStorage
    from src.core import ExpenseTrackerCore
    from main import initialize_authorized_user
    
    # Create temporary storage
    data_file = tmp_path / "test_data.json"
    storage = LocalStorage(data_file=str(data_file))
    core = ExpenseTrackerCore(storage=storage)
    
    # Initialize user
    await initialize_authorized_user(core, "123456789")
    
    # Verify user is authorized
    is_authorized = await core.is_authorized("123456789")
    assert is_authorized is True


@pytest.mark.asyncio
async def test_initialize_authorized_user_existing_user(tmp_path):
    """Test initializing an already authorized user."""
    from src.storage import LocalStorage
    from src.core import ExpenseTrackerCore
    from main import initialize_authorized_user
    
    # Create temporary storage
    data_file = tmp_path / "test_data.json"
    storage = LocalStorage(data_file=str(data_file))
    core = ExpenseTrackerCore(storage=storage)
    
    # Authorize user first time
    await core.authorize_user("123456789")
    
    # Initialize again (should not raise error)
    await initialize_authorized_user(core, "123456789")
    
    # Verify user is still authorized
    is_authorized = await core.is_authorized("123456789")
    assert is_authorized is True


def test_component_initialization_order(tmp_path):
    """Test that components can be initialized in the correct order."""
    from src.storage import LocalStorage
    from src.core import ExpenseTrackerCore
    
    # Create temporary storage file
    data_file = tmp_path / "test_data.json"
    
    # Initialize LocalStorage
    storage = LocalStorage(data_file=str(data_file))
    assert storage is not None
    assert Path(data_file).exists()
    
    # Initialize ExpenseTrackerCore
    core = ExpenseTrackerCore(storage=storage)
    assert core is not None
    assert core.storage is storage
    
    # Note: We skip GoogleSheetsSyncService and TelegramBotHandler
    # as they require external credentials and tokens


def test_main_imports():
    """Test that all required imports in main.py are available."""
    try:
        from src.storage import LocalStorage
        from src.core import ExpenseTrackerCore
        from src.sync import GoogleSheetsSyncService
        from src.bot import TelegramBotHandler
        
        # If we get here, all imports succeeded
        assert True
    except ImportError as e:
        pytest.fail(f"Import failed: {e}")
