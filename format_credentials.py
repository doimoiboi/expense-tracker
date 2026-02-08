"""Helper script to format credentials.json for .env file."""

import json

print("Credentials Formatter for .env")
print("=" * 50)
print()
print("This script will read your credentials.json file and")
print("format it properly for the GOOGLE_CREDENTIALS environment variable.")
print()

try:
    # Read the credentials file
    with open('credentials.json', 'r') as f:
        credentials = json.load(f)
    
    # Convert to a single-line JSON string
    credentials_str = json.dumps(credentials, separators=(',', ':'))
    
    print("✅ Successfully formatted credentials!")
    print()
    print("Add this line to your .env file:")
    print("-" * 50)
    print(f"GOOGLE_CREDENTIALS={credentials_str}")
    print("-" * 50)
    print()
    print("Note: Copy the entire line above (including GOOGLE_CREDENTIALS=)")
    print("      and paste it into your .env file on a single line.")
    
except FileNotFoundError:
    print("❌ Error: credentials.json file not found")
    print("   Please make sure credentials.json exists in the current directory")
except json.JSONDecodeError as e:
    print(f"❌ Error: Invalid JSON in credentials.json: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
