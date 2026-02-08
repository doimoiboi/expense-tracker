"""Verification script to check if the project setup is complete"""

import sys
import os
from pathlib import Path


def check_directory_structure():
    """Check if all required directories exist"""
    required_dirs = [
        "src",
        "tests/unit",
        "tests/property",
        "tests/integration",
    ]
    
    print("Checking directory structure...")
    all_exist = True
    for dir_path in required_dirs:
        exists = Path(dir_path).exists()
        status = "✓" if exists else "✗"
        print(f"  {status} {dir_path}")
        all_exist = all_exist and exists
    
    return all_exist


def check_files():
    """Check if all required files exist"""
    required_files = [
        "requirements.txt",
        ".env.example",
        ".gitignore",
        "pytest.ini",
        "README.md",
        "setup.py",
    ]
    
    print("\nChecking required files...")
    all_exist = True
    for file_path in required_files:
        exists = Path(file_path).exists()
        status = "✓" if exists else "✗"
        print(f"  {status} {file_path}")
        all_exist = all_exist and exists
    
    return all_exist


def check_dependencies():
    """Check if required packages are installed"""
    required_packages = [
        "telegram",
        "gspread",
        "pytest",
        "hypothesis",
        "dotenv",
    ]
    
    print("\nChecking installed packages...")
    all_installed = True
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package}")
            all_installed = False
    
    return all_installed


def main():
    """Run all verification checks"""
    print("=" * 60)
    print("Telegram Expense Tracker - Setup Verification")
    print("=" * 60)
    
    dirs_ok = check_directory_structure()
    files_ok = check_files()
    deps_ok = check_dependencies()
    
    print("\n" + "=" * 60)
    if dirs_ok and files_ok and deps_ok:
        print("✓ All checks passed! Setup is complete.")
        print("\nNext steps:")
        print("1. Copy .env.example to .env and configure your credentials")
        print("2. Set up Google Sheets API and download credentials.json")
        print("3. Start implementing the data models (Task 2)")
        return 0
    else:
        print("✗ Some checks failed. Please review the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
