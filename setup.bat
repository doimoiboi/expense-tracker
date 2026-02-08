@echo off
REM Setup script for Telegram Expense Tracker (Windows)

echo Setting up Telegram Expense Tracker...

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Copy environment template
if not exist .env (
    echo Creating .env file from template...
    copy .env.example .env
    echo Please edit .env file with your configuration
) else (
    echo .env file already exists, skipping...
)

echo.
echo Setup complete! 🎉
echo.
echo Next steps:
echo 1. Edit .env file with your Telegram bot token and Google credentials
echo 2. Set up Google Sheets API and download credentials.json
echo 3. Run 'venv\Scripts\activate.bat' to activate the virtual environment
echo 4. Run 'python main.py' to start the bot

pause
