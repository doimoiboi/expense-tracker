# Contributing to Telegram Expense Tracker

## Development Setup

1. Clone the repository
2. Run `./setup.sh` (Unix/macOS) or `setup.bat` (Windows)
3. Configure `.env` with your credentials
4. Run tests: `pytest`

## Testing Guidelines

### Unit Tests
- Test specific examples and edge cases
- Use descriptive test names
- Mock external dependencies (Telegram API, Google Sheets)

### Property-Based Tests
- Use Hypothesis for property tests
- Minimum 100 iterations per test
- Tag format: `# Feature: telegram-expense-tracker, Property N: [description]`
- Reference design properties in test docstrings

### Running Tests
```bash
# All tests
pytest

# Specific test type
pytest tests/unit/
pytest tests/property/
pytest tests/integration/

# With coverage
pytest --cov=src --cov-report=html
```

## Code Style

- Follow PEP 8
- Use type hints
- Add docstrings to all public methods
- Keep functions focused and small

## Pull Request Process

1. Create a feature branch
2. Write tests for new functionality
3. Ensure all tests pass
4. Update documentation
5. Submit PR with clear description
