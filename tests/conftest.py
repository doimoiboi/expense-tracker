"""Pytest configuration and shared fixtures for all tests"""

import pytest
import os
import json
import tempfile
from pathlib import Path


@pytest.fixture
def temp_data_file():
    """Create a temporary data file for testing"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        # Initialize with empty data structure
        initial_data = {
            "expenses": [],
            "categories": [],
            "config": {}
        }
        json.dump(initial_data, f)
        temp_path = f.name
    
    yield temp_path
    
    # Cleanup
    if os.path.exists(temp_path):
        os.unlink(temp_path)


@pytest.fixture
def sample_user_id():
    """Provide a sample Telegram user ID for testing"""
    return "123456789"


@pytest.fixture
def sample_expense_data():
    """Provide sample expense data for testing"""
    return {
        "amount": 25.50,
        "description": "Lunch at cafe",
        "category": "Food"
    }


@pytest.fixture
def sample_category_data():
    """Provide sample category data for testing"""
    return {
        "name": "Food"
    }


@pytest.fixture
def sample_sheet_link():
    """Provide a sample Google Sheets link for testing"""
    return "https://docs.google.com/spreadsheets/d/1a2b3c4d5e6f7g8h9i0j1k2l3m4n5o6p7q8r9s0t1u2v3w4x5y6z"


# Hypothesis profile configuration
from hypothesis import settings, Verbosity

# Register custom Hypothesis profile for property tests
settings.register_profile("ci", max_examples=100, verbosity=Verbosity.verbose)
settings.register_profile("dev", max_examples=10, verbosity=Verbosity.normal)
settings.register_profile("debug", max_examples=10, verbosity=Verbosity.verbose)

# Load profile from environment or use default
settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "default"))
