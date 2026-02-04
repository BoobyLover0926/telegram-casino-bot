#!/usr/bin/env python3
"""
🎰 Telegram Gambling Bot — Main Entry Point

A play-money gambling bot featuring dice, slots, and blackjack.
Built as a learning project by Tony & Simon.

Usage:
    1. Get a bot token from @BotFather on Telegram
    2. Set environment variable: export BOT_TOKEN="your-token"
    3. Run: python bot.py
"""

import os
import logging
import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# Import our modules
from config import BOT_TOKEN, MIN_BET, MAX_BET, CURRENCY, CURRENCY_NAME
from database import (
    init_database,
    get_or_create_user,
    get_balance,
    update_balance,
    claim_daily,
    get_user_stats,
    get_leaderboard,
    update_biggest_win,
)
from games import (
    DiceGame, BetType, format_dice_result,
    SlotsGame, format_slots_result,
    BlackjackGame, GameState, format_blackjack_state, get_action_buttons,
)

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Token check
if not BOT_TOKEN:
    print("❌ Error: BOT_TOKEN environment variable not set!")
    print("Get a token from @BotFather and run:")
    print("  export BOT_TOKEN='your-token-here'")
    exit(1)

# Store active game sessions (in production, use database)
active_games: dict[int, BlackjackGame] = {}
user_seeds: dict[int, dict] = {}  # Store provably fair seeds per user


def get_user_game_seeds(user_id: int) -> dict:
    """Get or create game seeds for a user."""
    if user_id not in user_seeds:
        user_seeds[user_id] = {
            'dice': DiceGame(),
            'slots': SlotsGame(),
        }
    return user_seeds[user_id]


# ============================================================
# COMMAND HANDLERS
# ============================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send welcome message when /start is issued."""
    user = update.effective_user
    db_user = get_or_create_user(user.id, user.username, user.first_name)
    
    welcome_text = f"""
🎰 **Welcome to the Casino, {user.first_name}!** 🎰

This is a play-money gambling bot. No real money — just fun!

**Your balance:** {db_user['balance']:,} {CURRENCY}

**Games:**
🎲 /dice `<amount>` `<over/under>` — Roll the dice
🎰 /slots `<amount>` — Spin the slots  
🃏 /blackjack `<amount>` — Play 21

**Account:**
💰 /balance — Check your coins
🎁 /daily — Claim daily bonus
📊 /stats — Your statistics
🏆 /leaderboard — Top players

Good luck! 🍀
"""
    
    keyboard = [
        [
            InlineKeyboardButton("🎲 Dice", callback_data='help_dice'),
            InlineKeyboardButton("🎰 Slots", callback_data='help_slots'),
            InlineKeyboardButton("🃏 Blackjack", callback_data='help_bj'),
        ],
        [
            InlineKeyboardButton("💰 Balance", callback_data='balance'),
            InlineKeyboardButton("🎁 Daily", callback_data='daily'),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        welcome_text, 
        parse_mode='Markdown',
        reply_markup=reply_markup
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send help information."""
    help_text = """
❓ **How to Play** ❓

**🎲 Dice**
Bet on the roll! Choose over/under 50.
• `/dice 100 over` — Bet 100 on roll > 50
• `/dice 50 under` — Bet 50 on roll < 50
• Win = 1.96x your bet (2% house edge)

**🎰 Slots**
Spin and match symbols!
• `/slots 50` — Bet 50 coins
• 3 matching = Big win! 💎
• 2 matching = Partial payout

**🃏 Blackjack**
Classic 21 vs the dealer.
• `/blackjack 100` — Start with 100 bet
• Use buttons to Hit/Stand/Double
• Blackjack pays 3:2!

**💰 Economy**
• `/daily` — Free 500 coins every 24h
• `/balance` — Check your coins
• Min bet: {min_bet} | Max bet: {max_bet}

Good luck! 🍀
""".format(min_bet=MIN_BET, max_bet=MAX_BET)
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Check user's balance."""
    user = update.effective_user
    db_user = get_or_create_user(user.id, user.username, user.first_name)
    
    await update.message.reply_text(
        f"💰 **{user.first_name}'s Balance**\n\n"
        f"**{db_user['balance']:,}** {CURRENCY}\n\n"
        f"_Use /daily to claim free coins!_",
        parse_mode='Markdown'
    )


async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Claim daily bonus."""
    user = update.effective_user
    get_or_create_user(user.id, user.username, user.first_name)
    
    success, bonus, hours_left = claim_daily(user.id)
    
    if success:
        new_balance = get_balance(user.id)
        await update.message.reply_text(
            f"🎁 **Daily Bonus Claimed!**\n\n"
            f"+{bonus:,} {CURRENCY}!\n\n"
            f"New balance: **{new_balance:,}** {CURRENCY}\n"
            f"Come back tomorrow! 🌟",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            f"⏰ **Already Claimed!**\n\n"
            f"You can claim again in ~{hours_left} hours.\n\n"
            f"_Try your luck at the games instead!_",
            parse_mode='Markdown'
        )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show user statistics."""
    user = update.effective_user
    get_or_create_user(user.id, user.username, user.first_name)
    stats = get_user_stats(user.id)
    
    if stats:
        win_rate = 0
        if stats['games_played'] > 0:
            # Rough win rate based on profit
            if stats['total_won'] > 0:
                win_rate = (stats['total_won'] / (stats['total_won'] + stats['total_lost'])) * 100
        
        await update.message.reply_text(
            f"📊 **{user.first_name}'s Stats**\n\n"
            f"Balance: **{stats['balance']:,}** {CURRENCY}\n"
            f"Games Played: {stats['games_played']:,}\n"
            f"Total Wagered: {stats['total_wagered']:,} {CURRENCY}\n"
            f"Total Won: {stats['total_won']:,} {CURRENCY}\n"
            f"Total Lost: {stats['total_lost']:,} {CURRENCY}\n"
            f"Biggest Win: {stats['biggest_win']:,} {CURRENCY}\n"
            f"Win Rate: {win_rate:.1f}%",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text("❌ Could not load stats.")


async def leaderboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show top players."""
    leaders = get_leaderboard(10)
    
    if not leaders:
        await update.message.reply_text("🏆 No players yet! Be the first!")
        return
    
    text = "🏆 **Leaderboard** 🏆\n\n"
    medals = ['🥇', '🥈', '🥉']
    
    for i, player in enumerate(leaders):
        medal = medals[i] if i < 3 else f"{i+1}."
        name = player['first_name'] or player['username'] or 'Anonymous'
        text += f"{medal} {name} — **{player['balance']:,}** {CURRENCY}\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')


# ============================================================
# GAME COMMANDS
# ============================================================

async def dice_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Play dice game."""
    user = update.effective_user
    db_user = get_or_create_user(user.id, user.username, user.first_name)
    
    # Parse arguments
    if len(context.args) < 2:
        await update.message.reply_text(
            "🎲 **Dice Game**\n\n"
            "Usage: `/dice <amount> <over/under>`\n"
            "Example: `/dice 100 over`\n\n"
            "• Bet on whether roll is over or under 50\n"
            "• Win = 1.96x your bet\n"
            "• Roll of exactly 50 = house wins",
            parse_mode='Markdown'
        )
        return
    
    try:
        amount = int(context.args[0])
        bet_type_str = context.args[1].lower()
    except (ValueError, IndexError):
        await update.message.reply_text("❌ Invalid format. Use: `/dice 100 over`", parse_mode='Markdown')
        return
    
    # Validate bet type
    if bet_type_str not in ['over', 'under']:
        await update.message.reply_text("❌ Bet type must be `over` or `under`", parse_mode='Markdown')
        return
    
    bet_type = BetType.OVER if bet_type_str == 'over' else BetType.UNDER
    
    # Validate amount
    if amount < MIN_BET:
        await update.message.reply_text(f"❌ Minimum bet is {MIN_BET} {CURRENCY}")
        return
    if amount > MAX_BET:
        await update.message.reply_text(f"❌ Maximum bet is {MAX_BET:,} {CURRENCY}")
        return
    if amount > db_user['balance']:
        await update.message.reply_text(f"❌ Insufficient balance! You have {db_user['balance']:,} {CURRENCY}")
        return
    
    # Play the game
    seeds = get_user_game_seeds(user.id)
    game = seeds['dice']
    result = game.play(bet_type, amount)
    
    # Update balance
    if result.won:
        profit = result.payout - amount
        update_balance(user.id, profit, 'win', 'dice')
        if profit > 0:
            update_biggest_win(user.id, profit)
    else:
        update_balance(user.id, -amount, 'bet', 'dice')
    
    new_balance = get_balance(user.id)
    
    # Format and send result
    msg = format_dice_result(result)
    msg += f"\n\nBalance: **{new_balance:,}** {CURRENCY}"
    
    await update.message.reply_text(msg, parse_mode='Markdown')


async def slots_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Play slots game."""
    user = update.effective_user
    db_user = get_or_create_user(user.id, user.username, user.first_name)
    
    # Parse arguments
    if len(context.args) < 1:
        await update.message.reply_text(
            "🎰 **Slots**\n\n"
            "Usage: `/slots <amount>`\n"
            "Example: `/slots 50`\n\n"
            "**Payouts (3 matching):**\n"
            "🍒 Cherry: 2x\n"
            "🍋 Lemon: 3x\n"
            "🍊 Orange: 5x\n"
            "🍇 Grapes: 10x\n"
            "💎 Diamond: 25x\n"
            "7️⃣ Seven: 100x",
            parse_mode='Markdown'
        )
        return
    
    try:
        amount = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Invalid amount. Use: `/slots 50`", parse_mode='Markdown')
        return
    
    # Validate amount
    if amount < MIN_BET:
        await update.message.reply_text(f"❌ Minimum bet is {MIN_BET} {CURRENCY}")
        return
    if amount > MAX_BET:
        await update.message.reply_text(f"❌ Maximum bet is {MAX_BET:,} {CURRENCY}")
        return
    if amount > db_user['balance']:
        await update.message.reply_text(f"❌ Insufficient balance! You have {db_user['balance']:,} {CURRENCY}")
        return
    
    # Play the game
    seeds = get_user_game_seeds(user.id)
    game = seeds['slots']
    result = game.play(amount)
    
    # Update balance
    if result.won:
        profit = result.payout - amount
        update_balance(user.id, profit, 'win', 'slots')
        if profit > 0:
            update_biggest_win(user.id, profit)
    else:
        update_balance(user.id, -amount, 'bet', 'slots')
    
    new_balance = get_balance(user.id)
    
    # Format and send result
    msg = format_slots_result(result)
    msg += f"\n\nBalance: **{new_balance:,}** {CURRENCY}"
    
    await update.message.reply_text(msg, parse_mode='Markdown')


async def blackjack_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Start a blackjack game."""
    user = update.effective_user
    db_user = get_or_create_user(user.id, user.username, user.first_name)
    
    # Check if already in a game
    if user.id in active_games:
        game = active_games[user.id]
        if game.state == GameState.PLAYER_TURN:
            msg = format_blackjack_state(game)
            msg += "\n\n_You have an active game! Finish it first._"
            buttons = get_action_buttons(game)
            keyboard = [[InlineKeyboardButton(text, callback_data=data) for text, data in buttons]]
            await update.message.reply_text(msg, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
            return
    
    # Parse arguments
    if len(context.args) < 1:
        await update.message.reply_text(
            "🃏 **Blackjack**\n\n"
            "Usage: `/blackjack <amount>`\n"
            "Example: `/blackjack 100`\n\n"
            "• Get closer to 21 than the dealer\n"
            "• Blackjack (A + 10) pays 3:2\n"
            "• Dealer hits on 16, stands on 17",
            parse_mode='Markdown'
        )
        return
    
    try:
        amount = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Invalid amount. Use: `/blackjack 100`", parse_mode='Markdown')
        return
    
    # Validate amount
    if amount < MIN_BET:
        await update.message.reply_text(f"❌ Minimum bet is {MIN_BET} {CURRENCY}")
        return
    if amount > MAX_BET:
        await update.message.reply_text(f"❌ Maximum bet is {MAX_BET:,} {CURRENCY}")
        return
    if amount > db_user['balance']:
        await update.message.reply_text(f"❌ Insufficient balance! You have {db_user['balance']:,} {CURRENCY}")
        return
    
    # Deduct bet immediately
    update_balance(user.id, -amount, 'bet', 'blackjack')
    
    # Start game
    game = BlackjackGame()
    game.start_game(amount)
    active_games[user.id] = game
    
    # Check if game ended immediately (blackjack)
    if game.state == GameState.FINISHED:
        # Game over - process result
        if game.payout > 0:
            update_balance(user.id, game.payout, 'win', 'blackjack')
            profit = game.payout - amount
            if profit > 0:
                update_biggest_win(user.id, profit)
        
        del active_games[user.id]
        new_balance = get_balance(user.id)
        
        msg = format_blackjack_state(game, show_dealer_hole=True)
        msg += f"\n\nBalance: **{new_balance:,}** {CURRENCY}"
        await update.message.reply_text(msg, parse_mode='Markdown')
    else:
        # Player's turn
        msg = format_blackjack_state(game)
        buttons = get_action_buttons(game)
        keyboard = [[InlineKeyboardButton(text, callback_data=data) for text, data in buttons]]
        await update.message.reply_text(msg, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))


# ============================================================
# CALLBACK HANDLERS
# ============================================================

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle button presses."""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    data = query.data
    
    # Help buttons
    if data == 'help_dice':
        await query.message.reply_text(
            "🎲 **Dice Game**\n\n"
            "Usage: `/dice <amount> <over/under>`\n"
            "Example: `/dice 100 over`\n\n"
            "Win = 1.96x your bet!",
            parse_mode='Markdown'
        )
    elif data == 'help_slots':
        await query.message.reply_text(
            "🎰 **Slots**\n\n"
            "Usage: `/slots <amount>`\n"
            "Example: `/slots 50`\n\n"
            "Match 3 for big wins!",
            parse_mode='Markdown'
        )
    elif data == 'help_bj':
        await query.message.reply_text(
            "🃏 **Blackjack**\n\n"
            "Usage: `/blackjack <amount>`\n"
            "Example: `/blackjack 100`\n\n"
            "Beat the dealer to 21!",
            parse_mode='Markdown'
        )
    elif data == 'balance':
        db_user = get_or_create_user(user.id, user.username, user.first_name)
        await query.message.reply_text(
            f"💰 **Balance:** {db_user['balance']:,} {CURRENCY}",
            parse_mode='Markdown'
        )
    elif data == 'daily':
        get_or_create_user(user.id, user.username, user.first_name)
        success, bonus, hours_left = claim_daily(user.id)
        if success:
            new_balance = get_balance(user.id)
            await query.message.reply_text(
                f"🎁 **+{bonus:,} {CURRENCY}!**\nBalance: {new_balance:,}",
                parse_mode='Markdown'
            )
        else:
            await query.message.reply_text(f"⏰ Already claimed! Try again in ~{hours_left}h")
    
    # Blackjack buttons
    elif data.startswith('bj_'):
        if user.id not in active_games:
            await query.message.reply_text("❌ No active game. Start one with /blackjack")
            return
        
        game = active_games[user.id]
        original_bet = game.bet_amount
        
        if data == 'bj_hit':
            card = game.hit()
        elif data == 'bj_stand':
            game.stand()
        elif data == 'bj_double':
            # Check if user can afford double
            current_balance = get_balance(user.id)
            if current_balance < original_bet:
                await query.message.reply_text(f"❌ Need {original_bet:,} more to double!")
                return
            # Deduct additional bet
            update_balance(user.id, -original_bet, 'bet', 'blackjack')
            card = game.double_down()
        
        # Check if game ended
        if game.state == GameState.FINISHED:
            # Process payout
            if game.payout > 0:
                update_balance(user.id, game.payout, 'win', 'blackjack')
                profit = game.payout - game.bet_amount
                if profit > 0:
                    update_biggest_win(user.id, profit)
            
            del active_games[user.id]
            new_balance = get_balance(user.id)
            
            msg = format_blackjack_state(game, show_dealer_hole=True)
            msg += f"\n\nBalance: **{new_balance:,}** {CURRENCY}"
            
            await query.edit_message_text(msg, parse_mode='Markdown')
        else:
            # Still player's turn
            msg = format_blackjack_state(game)
            buttons = get_action_buttons(game)
            keyboard = [[InlineKeyboardButton(text, callback_data=cb) for text, cb in buttons]]
            
            await query.edit_message_text(msg, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))


# ============================================================
# MAIN
# ============================================================

def main() -> None:
    """Start the bot."""
    print("🎰 Initializing Casino Bot...")
    
    # Initialize database
    init_database()
    
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("balance", balance_command))
    application.add_handler(CommandHandler("daily", daily_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("leaderboard", leaderboard_command))
    application.add_handler(CommandHandler("dice", dice_command))
    application.add_handler(CommandHandler("slots", slots_command))
    application.add_handler(CommandHandler("blackjack", blackjack_command))
    
    # Add callback handler for buttons
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Start polling
    print("✅ Casino Bot is running! Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
