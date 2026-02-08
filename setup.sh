#!/bin/bash
# Setup script for Telegram Expense Tracker (Unix/macOS)

echo "Setting up Telegram Expense Tracker..."

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Copy environment template
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "Please edit .env file with your configuration"
else
    echo ".env file already exists, skipping..."
fi

echo ""
echo "Setup complete! 🎉"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your Telegram bot token and Google credentials"
echo "2. Set up Google Sheets API and download credentials.json"
echo "3. Run 'source venv/bin/activate' to activate the virtual environment"
echo "4. Run 'python main.py' to start the bot"
