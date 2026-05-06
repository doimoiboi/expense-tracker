"""LLM service for natural language expense parsing via Anthropic API."""

import os
import json
import httpx
from typing import Optional, List
from dataclasses import dataclass


@dataclass
class ParsedCommand:
    """Result of LLM parsing a natural language message."""
    command: str  # e.g. "expense", "list", "delete", "addcat", "delcat", "config", "sync", "categories", "help", "unknown"
    args: List[str]  # arguments as the CLI handler expects them


class LLMService:
    """
    Parses natural language messages into structured commands using Anthropic's API.
    
    Uses a lightweight model to map freeform text like "spent 25 on lunch"
    into structured commands that the existing handlers can process.
    
    Attributes:
        api_key: Anthropic API key
        model: Model identifier to use
        base_url: Anthropic API base URL
    """
    
    def __init__(self, api_key: str, model: str = "claude-haiku-4-20250414"):
        """
        Initialize LLMService.
        
        Args:
            api_key: Anthropic API key
            model: Model to use (defaults to Claude Haiku for speed/cost)
        """
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.anthropic.com/v1/messages"
    
    def _build_system_prompt(self, categories: List[str]) -> str:
        """
        Build the system prompt with the user's current categories.
        
        Args:
            categories: List of category names the user has configured
            
        Returns:
            System prompt string
        """
        categories_str = ", ".join(categories) if categories else "General"
        
        return f"""You are a command parser for an expense tracking bot. Your job is to interpret natural language messages and convert them into structured commands.

Available commands:
- expense: Add an expense. Requires amount (number) and description (text). Optionally a category.
- list: Show expenses. Optionally takes a date in YYYY-MM-DD format.
- delete: Delete an expense. Requires an expense ID (short hex string).
- addcat: Add a category. Requires a category name.
- delcat: Delete a category. Requires a category name.
- categories: List all categories. No arguments.
- config: Set Google Sheets link. Requires a URL.
- sync: Sync expenses to Google Sheets. No arguments.
- help: Show help. No arguments.

The user's current categories are: {categories_str}

When matching categories, be flexible with casing and common variations. Pick the closest matching category from the list above. If no category is mentioned or inferable, omit it.

Respond with ONLY a JSON object in this exact format, no other text:
{{"command": "<command_name>", "args": ["arg1", "arg2", ...]}}

For expense commands, args should be: ["<amount>", "<description>", "<category>"] (category optional).
For list commands with a date, args should be: ["<YYYY-MM-DD>"].
For list commands without a date, args should be: [].
For delete commands, args should be: ["<expense_id>"].
For addcat/delcat, args should be: ["<category_name>"].
For categories/sync/help, args should be: [].
For config, args should be: ["<url>"].

If you cannot understand the message or it doesn't relate to expense tracking, respond with:
{{"command": "unknown", "args": []}}"""

    async def parse_message(self, message: str, categories: List[str]) -> ParsedCommand:
        """
        Parse a natural language message into a structured command.
        
        Args:
            message: The user's natural language message
            categories: List of the user's current category names
            
        Returns:
            ParsedCommand with the identified command and arguments
        """
        system_prompt = self._build_system_prompt(categories)
        
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    self.base_url,
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "max_tokens": 150,
                        "system": system_prompt,
                        "messages": [
                            {"role": "user", "content": message}
                        ],
                    },
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Extract text from response
                text = data["content"][0]["text"].strip()
                
                # Parse JSON response
                parsed = json.loads(text)
                return ParsedCommand(
                    command=parsed.get("command", "unknown"),
                    args=parsed.get("args", []),
                )
        
        except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError) as e:
            print(f"LLM parse error: {e}")
            return ParsedCommand(command="unknown", args=[])
