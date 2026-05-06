"""Telegram bot handler for the Expense Tracker application."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)
from typing import List, Optional
from datetime import datetime
import re

from src.core import ExpenseTrackerCore
from src.sync import GoogleSheetsSyncService
from src.llm import LLMService, ParsedCommand
from src.models import Expense, Category


class TelegramBotHandler:
    """
    Handles Telegram bot interactions for the expense tracker.
    
    This class manages all bot commands, inline keyboards, and user interactions.
    It coordinates between the ExpenseTrackerCore for business logic and
    GoogleSheetsSyncService for data synchronization.
    
    Attributes:
        core: ExpenseTrackerCore instance for business logic
        sync_service: GoogleSheetsSyncService instance for Google Sheets sync
        application: Telegram Application instance
    """
    
    def __init__(
        self,
        core: ExpenseTrackerCore,
        sync_service: GoogleSheetsSyncService,
        bot_token: str,
        llm_service: Optional[LLMService] = None
    ):
        """
        Initialize TelegramBotHandler with dependencies.
        
        Args:
            core: ExpenseTrackerCore instance for business logic
            sync_service: GoogleSheetsSyncService instance for sync operations
            bot_token: Telegram bot token for authentication
            llm_service: Optional LLMService for natural language parsing
        """
        self.core = core
        self.sync_service = sync_service
        self.bot_token = bot_token
        self.llm_service = llm_service
        
        # Build the application
        self.application = Application.builder().token(bot_token).build()
        
        # Register command handlers
        self._register_handlers()
        
        # Set up bot commands menu
        self._setup_commands_menu()
    
    # Map of plain-text command keywords to handler method names
    PLAIN_TEXT_COMMANDS = {
        "expense": "handle_expense_command",
        "e": "handle_expense_command",
        "addcat": "handle_add_category",
        "ac": "handle_add_category",
        "categories": "handle_list_categories",
        "cats": "handle_list_categories",
        "delcat": "handle_delete_category",
        "dc": "handle_delete_category",
        "list": "handle_list_command",
        "ls": "handle_list_command",
        "delete": "handle_delete_expense",
        "del": "handle_delete_expense",
        "config": "handle_config_command",
        "sync": "handle_sync_command",
        "help": "handle_help_command",
    }
    
    def _register_handlers(self) -> None:
        """Register all command and callback handlers."""
        # Only /help and /start as slash commands
        self.application.add_handler(CommandHandler("start", self.handle_help_command))
        self.application.add_handler(CommandHandler("help", self.handle_help_command))
        
        # All other commands are handled via plain text messages
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_plain_text)
        )
        
        # Callback query handler for inline keyboards
        self.application.add_handler(CallbackQueryHandler(self.handle_category_selection))
    
    def _setup_commands_menu(self) -> None:
        """Set up the bot commands menu that appears when user types '/'."""
        commands = [
            BotCommand("help", "Show help and available commands"),
        ]
        
        # Set commands asynchronously when the bot starts
        async def set_commands(app):
            await app.bot.set_my_commands(commands)
        
        # Schedule the command setup
        self.application.post_init = set_commands
    
    async def _check_authorization(self, update: Update) -> bool:
        """
        Check if the user is authorized to use the bot.
        
        Args:
            update: Telegram update object
            
        Returns:
            True if authorized, False otherwise
        """
        user_id = str(update.effective_user.id)
        is_auth = await self.core.is_authorized(user_id)
        
        if not is_auth:
            await update.message.reply_text(
                "❌ Access Denied\n\n"
                "You are not authorized to use this bot. "
                "This is a personal expense tracker for a single user."
            )
        
        return is_auth
    
    # Command Handlers
    
    async def handle_plain_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Route plain text messages.
        
        - Messages starting with 'q ' are treated as CLI commands.
        - Everything else is sent to the LLM for natural language parsing.
        """
        text = update.message.text.strip()
        if not text:
            return
        
        # Check for CLI prefix 'q '
        if text.lower().startswith("q "):
            await self._handle_cli_command(text[2:].strip(), update, context)
        elif text.lower() == "q":
            await update.message.reply_text(
                "Usage: `q <command> [args]`\n\n"
                "Type `/help` to see available commands.",
                parse_mode='Markdown'
            )
        else:
            await self._handle_llm_message(text, update, context)
    
    async def _handle_cli_command(self, text: str, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Parse and route a CLI command (after the 'q' prefix is stripped).
        
        Args:
            text: The command text without the 'q ' prefix
            update: Telegram update object
            context: Telegram context object
        """
        if not text:
            return
        
        parts = text.split()
        keyword = parts[0].lower()
        
        handler_name = self.PLAIN_TEXT_COMMANDS.get(keyword)
        if handler_name is None:
            await update.message.reply_text(
                f"❌ Unknown command: `{keyword}`\n\n"
                "Type `/help` to see available commands.",
                parse_mode='Markdown'
            )
            return
        
        context.args = parts[1:]
        handler = getattr(self, handler_name)
        await handler(update, context)
    
    async def _handle_llm_message(self, text: str, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Send a message to the LLM for natural language parsing, then execute the result.
        
        Args:
            text: The user's natural language message
            update: Telegram update object
            context: Telegram context object
        """
        if not self.llm_service:
            # No LLM configured, ignore unrecognized messages
            await update.message.reply_text(
                "🤔 Natural language input is not configured.\n\n"
                "Use `q <command>` for direct commands.\n"
                "Type `/help` for all options.",
                parse_mode='Markdown'
            )
            return
        
        # Check authorization before making an API call
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        # Get user's categories for context
        try:
            categories = await self.core.storage.get_categories_by_user(user_id)
            category_names = [cat.name for cat in categories]
        except Exception:
            category_names = ["General"]
        
        # Parse with LLM
        parsed = await self.llm_service.parse_message(text, category_names)
        
        if parsed.command == "unknown":
            await update.message.reply_text(
                "🤔 I didn't understand that.\n\n"
                "Try something like:\n"
                "• `spent 25 on lunch`\n"
                "• `coffee 5.50`\n"
                "• `show my expenses`\n\n"
                "Or use `q <command>` for direct commands.\n"
                "Type `/help` for all options.",
                parse_mode='Markdown'
            )
            return
        
        # Route the parsed command to the appropriate handler
        handler_name = self.PLAIN_TEXT_COMMANDS.get(parsed.command)
        if handler_name is None:
            await update.message.reply_text(
                "🤔 I didn't understand that. Type `/help` for available commands.",
                parse_mode='Markdown'
            )
            return
        
        context.args = parsed.args
        handler = getattr(self, handler_name)
        await handler(update, context)
    
    async def handle_help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /help and /start commands.
        
        Displays all available commands and their syntax.
        """
        help_text = """
📊 *Telegram Expense Tracker*

*Just type naturally:*
`spent 25 on lunch`
`coffee 5\\.50`
`had dinner for 40 at Food`
`show my expenses`
`show expenses for 2024\\-01\\-15`

*CLI commands \\(prefix with q\\):*
`q e <amount> <description> [category]`
`q list [YYYY\\-MM\\-DD]`
`q ls`
`q delete <expense\\_id>`
`q del <expense\\_id>`
`q addcat <category\\_name>`
`q ac <category\\_name>`
`q categories`
`q cats`
`q delcat <category\\_name>`
`q dc <category\\_name>`
`q config <sheet\\_link>`
`q sync`
`q help`
"""
        await update.message.reply_text(help_text, parse_mode='MarkdownV2')
    
    async def handle_expense_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /expense and /e commands.
        
        Parse expense data and create expense entry. If category is not provided,
        display inline keyboard for category selection.
        """
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        # Parse command arguments
        if not context.args or len(context.args) < 2:
            await update.message.reply_text(
                "❌ Error: Invalid command format\n\n"
                "Expected format: `/expense <amount> <description> [category]`\n\n"
                "Example: `/expense 25.50 Lunch Food`"
            )
            return
        
        # Parse amount
        try:
            amount = float(context.args[0])
            if amount <= 0:
                raise ValueError("Amount must be positive")
        except ValueError:
            await update.message.reply_text(
                "❌ Error: Invalid amount\n\n"
                "Amount must be a positive number.\n\n"
                "Example: `/expense 25.50 Lunch`"
            )
            return
        
        # Parse description and category
        description_parts = context.args[1:]
        
        # Check if last part is a category
        category = None
        if len(description_parts) > 1:
            # Try to find if last word is a category
            potential_category = description_parts[-1]
            existing_category = await self.core.storage.get_category_by_name(user_id, potential_category)
            
            if existing_category:
                category = potential_category
                description = " ".join(description_parts[:-1])
            else:
                description = " ".join(description_parts)
        else:
            description = " ".join(description_parts)
        
        # If no category specified, show inline keyboard
        if not category:
            categories = await self.core.storage.get_categories_by_user(user_id)
            
            if len(categories) == 1 and categories[0].name == "General":
                # Only default category exists, use it
                category = "General"
            else:
                # Store expense data in user context for callback
                context.user_data['pending_expense'] = {
                    'amount': amount,
                    'description': description
                }
                
                # Show category selection keyboard
                keyboard = self.create_category_keyboard(categories)
                await update.message.reply_text(
                    f"💰 Expense: ${amount:.2f} - {description}\n\n"
                    "Please select a category:",
                    reply_markup=keyboard
                )
                return
        
        # Create expense with category
        try:
            expense = await self.core.create_expense(
                amount=amount,
                description=description,
                category=category,
                user_id=user_id
            )
            
            # Try to sync to Google Sheets
            sync_success = await self._try_sync_expense(expense, user_id)
            
            # Send confirmation
            confirmation = self.format_expense_confirmation(expense, sync_success)
            await update.message.reply_text(confirmation, parse_mode='Markdown')
            
        except ValueError as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
        except Exception as e:
            await update.message.reply_text(f"❌ Unexpected error: {str(e)}")
    
    async def handle_category_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle inline keyboard callback for category selection.
        
        Completes expense creation with the selected category.
        """
        query = update.callback_query
        await query.answer()
        
        user_id = str(update.effective_user.id)
        
        # Get pending expense data
        pending_expense = context.user_data.get('pending_expense')
        if not pending_expense:
            await query.edit_message_text("❌ Error: No pending expense found.")
            return
        
        # Get selected category from callback data
        category = query.data
        
        # Create expense
        try:
            expense = await self.core.create_expense(
                amount=pending_expense['amount'],
                description=pending_expense['description'],
                category=category,
                user_id=user_id
            )
            
            # Clear pending expense
            del context.user_data['pending_expense']
            
            # Try to sync to Google Sheets
            sync_success = await self._try_sync_expense(expense, user_id)
            
            # Send confirmation
            confirmation = self.format_expense_confirmation(expense, sync_success)
            await query.edit_message_text(confirmation, parse_mode='Markdown')
            
        except ValueError as e:
            await query.edit_message_text(f"❌ Error: {str(e)}")
        except Exception as e:
            await query.edit_message_text(f"❌ Unexpected error: {str(e)}")
    
    async def handle_add_category(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /addcat and /ac commands to add a new category."""
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        # Parse category name
        if not context.args:
            await update.message.reply_text(
                "❌ Error: Invalid command format\n\n"
                "Expected format: `/addcat <category_name>`\n\n"
                "Example: `/addcat Transportation`"
            )
            return
        
        category_name = " ".join(context.args)
        
        # Check if category already exists
        existing = await self.core.storage.get_category_by_name(user_id, category_name)
        if existing:
            await update.message.reply_text(
                f"❌ Error: Category '{category_name}' already exists."
            )
            return
        
        # Create category
        try:
            from src.models import Category
            category = Category.create(user_id=user_id, name=category_name)
            
            # Validate
            validation = category.validate()
            if not validation.is_valid:
                error_msg = "; ".join(validation.errors)
                await update.message.reply_text(f"❌ Error: {error_msg}")
                return
            
            # Save
            await self.core.storage.save_category(category)
            
            await update.message.reply_text(
                f"✅ Category '{category_name}' added successfully!"
            )
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_list_categories(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /categories and /cats commands to list all categories."""
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        try:
            categories = await self.core.storage.get_categories_by_user(user_id)
            
            if not categories:
                await update.message.reply_text("No categories found.")
                return
            
            formatted = self.format_category_list(categories)
            await update.message.reply_text(formatted, parse_mode='Markdown')
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_delete_category(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /delcat and /dc commands to delete a category."""
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        # Parse category name
        if not context.args:
            await update.message.reply_text(
                "❌ Error: Invalid command format\n\n"
                "Expected format: `/delcat <category_name>`\n\n"
                "Example: `/delcat Transportation`"
            )
            return
        
        category_name = " ".join(context.args)
        
        # Check if it's the default category
        if category_name == "General":
            await update.message.reply_text(
                "❌ Error: Cannot delete the default 'General' category."
            )
            return
        
        # Find and delete category
        try:
            category = await self.core.storage.get_category_by_name(user_id, category_name)
            
            if not category:
                await update.message.reply_text(
                    f"❌ Error: Category '{category_name}' not found."
                )
                return
            
            await self.core.storage.delete_category(category.id)
            
            await update.message.reply_text(
                f"✅ Category '{category_name}' deleted successfully!"
            )
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_list_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /list and /l commands.
        
        List recent expenses or expenses for a specific date.
        """
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        try:
            # Check if date parameter is provided
            if context.args:
                # Parse date
                date_str = context.args[0]
                try:
                    target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    expenses = await self.core.get_expenses_by_date(user_id, target_date)
                    
                    if not expenses:
                        await update.message.reply_text(
                            f"No expenses found for {date_str}."
                        )
                        return
                    
                except ValueError:
                    await update.message.reply_text(
                        "❌ Error: Invalid date format\n\n"
                        "Expected format: YYYY-MM-DD\n\n"
                        "Example: `/list 2024-01-15`"
                    )
                    return
            else:
                # Get recent expenses
                expenses = await self.core.get_recent_expenses(user_id, limit=10)
                
                if not expenses:
                    await update.message.reply_text("No expenses found.")
                    return
            
            # Format and send expenses
            formatted = self.format_expense_list(expenses)
            await update.message.reply_text(formatted, parse_mode='Markdown')
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_delete_expense(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /delete and /del commands to delete an expense."""
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        # Parse expense ID
        if not context.args:
            await update.effective_message.reply_text(
                "❌ Error: Invalid command format\n\n"
                "Expected format: `/delete <expense_id>`\n\n"
                "Use `/list` to see expense IDs."
            )
            return
        
        expense_id = context.args[0]
        
        try:
            deleted_expense = await self.core.delete_expense(expense_id, user_id)
            
            # Check if expense was synced
            if deleted_expense.sync_status == 'synced':
                await update.effective_message.reply_text(
                    f"✅ Expense deleted from local storage.\n\n"
                    f"⚠️ Note: This expense was already synced to Google Sheets. "
                    f"You'll need to manually delete it from the sheet if desired.\n\n"
                    f"Deleted: ${deleted_expense.amount:.2f} - {deleted_expense.description}"
                )
            else:
                await update.effective_message.reply_text(
                    f"✅ Expense deleted successfully!\n\n"
                    f"Deleted: ${deleted_expense.amount:.2f} - {deleted_expense.description}"
                )
            
        except ValueError as e:
            await update.effective_message.reply_text(f"❌ Error: {str(e)}")
        except Exception as e:
            await update.effective_message.reply_text(f"❌ Unexpected error: {str(e)}")
    
    async def handle_config_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /config command to set Google Sheets link."""
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        # Parse sheet link
        if not context.args:
            await update.message.reply_text(
                "❌ Error: Invalid command format\n\n"
                "Expected format: `/config <sheet_link>`\n\n"
                "Example: `/config https://docs.google.com/spreadsheets/d/abc123/edit`"
            )
            return
        
        sheet_link = context.args[0]
        
        # Validate sheet link
        if not self.sync_service.validate_sheet_link(sheet_link):
            await update.message.reply_text(
                "❌ Error: Invalid Google Sheets URL\n\n"
                "The link must be a valid Google Sheets URL.\n\n"
                "Example: `https://docs.google.com/spreadsheets/d/abc123/edit`"
            )
            return
        
        try:
            # Try to initialize the sheet (this will check permissions)
            self.sync_service.initialize_sheet(sheet_link)
            
            # Save configuration
            from src.models import UserConfig
            config = UserConfig.create(user_id=user_id, sheet_link=sheet_link)
            await self.core.storage.save_user_config(config)
            
            await update.message.reply_text(
                "✅ Google Sheets link configured successfully!\n\n"
                "Your expenses will now be synced to the configured sheet."
            )
            
        except PermissionError:
            await update.message.reply_text(
                "❌ Error: Permission denied\n\n"
                "The service account doesn't have access to this sheet. "
                "Please share the sheet with the service account email."
            )
        except Exception as e:
            await update.message.reply_text(
                f"❌ Error: Failed to configure sheet\n\n{str(e)}"
            )
    
    async def handle_sync_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /sync command to manually sync pending expenses."""
        # Check authorization
        if not await self._check_authorization(update):
            return
        
        user_id = str(update.effective_user.id)
        
        try:
            # Get user config
            config = await self.core.storage.get_user_config(user_id)
            
            if not config or not config.sheet_link:
                await update.message.reply_text(
                    "❌ Error: No Google Sheet configured\n\n"
                    "Please use `/config <sheet_link>` to configure your sheet first."
                )
                return
            
            # Check if sync service is available
            if not hasattr(self.sync_service, 'client') or self.sync_service.client is None:
                await update.message.reply_text(
                    "❌ Error: Google Sheets sync service not available\n\n"
                    "Please ensure Google credentials are configured."
                )
                return
            
            # Get pending expenses
            pending_expenses = await self.core.storage.get_pending_expenses(user_id)
            
            if not pending_expenses:
                await update.message.reply_text(
                    "✅ No pending expenses to sync!\n\n"
                    "All expenses are already synced to Google Sheets."
                )
                return
            
            # Send initial message
            await update.message.reply_text(
                f"🔄 Syncing {len(pending_expenses)} pending expense(s)...\n\n"
                "Please wait..."
            )
            
            # Sync each pending expense
            synced_count = 0
            failed_count = 0
            
            for expense in pending_expenses:
                try:
                    success = await self.sync_service.sync_expense(expense, config.sheet_link)
                    
                    if success:
                        # Update sync status
                        await self.core.storage.update_expense_sync_status(expense.id, 'synced')
                        synced_count += 1
                    else:
                        failed_count += 1
                        
                except Exception as e:
                    print(f"Error syncing expense {expense.id}: {e}")
                    failed_count += 1
            
            # Send result message
            if failed_count == 0:
                await update.message.reply_text(
                    f"✅ Successfully synced {synced_count} expense(s) to Google Sheets!"
                )
            else:
                await update.message.reply_text(
                    f"⚠️ Sync completed with some issues:\n\n"
                    f"✅ Synced: {synced_count}\n"
                    f"❌ Failed: {failed_count}\n\n"
                    f"Please check your Google Sheets configuration and try again."
                )
            
        except Exception as e:
            await update.message.reply_text(
                f"❌ Error during sync: {str(e)}"
            )
    
    # Helper Methods
    
    async def _try_sync_expense(self, expense: Expense, user_id: str) -> bool:
        """
        Try to sync an expense to Google Sheets.
        
        Args:
            expense: The expense to sync
            user_id: The user ID
            
        Returns:
            True if sync succeeded, False otherwise
        """
        try:
            # Get user config
            config = await self.core.storage.get_user_config(user_id)
            
            if not config or not config.sheet_link:
                # No sheet configured, keep as pending
                return False
            
            # Check if sync service is available
            if not hasattr(self.sync_service, 'client') or self.sync_service.client is None:
                # Sync service not initialized (no credentials)
                return False
            
            # Try to sync the expense
            sync_success = await self.sync_service.sync_expense(expense, config.sheet_link)
            
            if sync_success:
                # Update the expense sync status in storage
                await self.core.storage.update_expense_sync_status(expense.id, 'synced')
            
            return sync_success
            
        except Exception as e:
            print(f"Error in _try_sync_expense: {e}")
            return False
    
    # Formatting Methods
    
    def format_expense_confirmation(self, expense: Expense, sync_success: bool) -> str:
        """
        Format expense confirmation message.
        
        Args:
            expense: The created expense
            sync_success: Whether sync to Google Sheets succeeded
            
        Returns:
            Formatted confirmation message
        """
        sync_status = "✅ Synced to Google Sheets" if sync_success else "💾 Stored locally (pending sync)"
        
        return (
            f"✅ *Expense Added*\n\n"
            f"💰 Amount: ${expense.amount:.2f}\n"
            f"📝 Description: {expense.description}\n"
            f"🏷️ Category: {expense.category}\n"
            f"📅 Date: {expense.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"🆔 ID: `/delete {expense.id[:8]}`\n\n"
            f"{sync_status}"
        )
    
    def format_expense_list(self, expenses: List[Expense]) -> str:
        """
        Format list of expenses for display.
        
        Args:
            expenses: List of expenses to format
            
        Returns:
            Formatted expense list
        """
        if not expenses:
            return "No expenses found."
        
        lines = ["📊 *Expenses*\n"]
        
        for expense in expenses:
            date_str = expense.timestamp.strftime('%Y-%m-%d %H:%M')
            lines.append(
                f"• ${expense.amount:.2f} - {expense.description}\n"
                f"  🏷️ {expense.category}\n"
                f"  📅 {date_str}\n"
                f"  🆔 `/delete {expense.id[:8]}`\n"
            )
        
        return "\n".join(lines)
    
    def format_category_list(self, categories: List[Category]) -> str:
        """
        Format list of categories for display.
        
        Args:
            categories: List of categories to format
            
        Returns:
            Formatted category list
        """
        if not categories:
            return "No categories found."
        
        lines = ["🏷️ *Categories*\n"]
        
        for category in categories:
            default_marker = " (default)" if category.name == "General" else ""
            lines.append(f"• {category.name}{default_marker}")
        
        return "\n".join(lines)
    
    def create_category_keyboard(self, categories: List[Category]) -> InlineKeyboardMarkup:
        """
        Create inline keyboard for category selection.
        
        Arranges categories in rows with maximum 3 buttons per row.
        
        Args:
            categories: List of categories to display
            
        Returns:
            InlineKeyboardMarkup with category buttons
        """
        keyboard = []
        row = []
        
        for category in categories:
            button = InlineKeyboardButton(
                text=category.name,
                callback_data=category.name
            )
            row.append(button)
            
            # Create new row after 3 buttons
            if len(row) == 3:
                keyboard.append(row)
                row = []
        
        # Add remaining buttons
        if row:
            keyboard.append(row)
        
        return InlineKeyboardMarkup(keyboard)
    
    def run(self) -> None:
        """Start the bot with polling."""
        import asyncio
        print("🤖 Starting Telegram Expense Tracker Bot...")
        print("Press Ctrl+C to stop")
        
        # For Python 3.13 compatibility, ensure we have an event loop
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)
