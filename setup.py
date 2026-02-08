"""Setup script for Telegram Expense Tracker"""

from setuptools import setup, find_packages

setup(
    name="telegram-expense-tracker",
    version="0.1.0",
    description="A Telegram bot for tracking expenses with Google Sheets sync",
    author="Your Name",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=[
        "python-telegram-bot==20.7",
        "gspread==5.12.3",
        "oauth2client==4.1.3",
        "pytest==7.4.3",
        "hypothesis==6.92.1",
        "python-dotenv==1.0.0",
        "aiofiles==23.2.1",
    ],
    extras_require={
        "dev": [
            "pytest-cov",
            "black",
            "flake8",
            "mypy",
        ],
    },
)
