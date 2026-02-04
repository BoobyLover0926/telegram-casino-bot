"""
⚙️ Bot Configuration

All configurable settings in one place.
"""

import os

# ============================================================
# TELEGRAM
# ============================================================

BOT_TOKEN = os.getenv('BOT_TOKEN')

# ============================================================
# ECONOMY
# ============================================================

# Starting balance for new users
STARTING_BALANCE = 1000

# Daily bonus amount
DAILY_BONUS = 500

# Minimum bet amount
MIN_BET = 10

# Maximum bet amount
MAX_BET = 10000

# ============================================================
# GAME SETTINGS
# ============================================================

# Dice
DICE_MULTIPLIER = 1.96  # ~2% house edge
DICE_WINNING_THRESHOLD = 50  # Over/under this number

# Slots
SLOTS_HOUSE_EDGE = 0.05  # 5% house edge

# Blackjack
BLACKJACK_DECKS = 6  # Number of decks in shoe
BLACKJACK_PAYOUT = 1.5  # Blackjack pays 3:2

# ============================================================
# PROVABLY FAIR
# ============================================================

# Rotate server seed after this many games
SEED_ROTATION_INTERVAL = 1000

# ============================================================
# ADMIN
# ============================================================

# Telegram user IDs of admins (can use admin commands)
ADMIN_IDS = [
    # Add your Telegram user ID here
]

# ============================================================
# DATABASE
# ============================================================

# SQLite database path (relative to project root)
DATABASE_PATH = "casino.db"

# ============================================================
# DISPLAY
# ============================================================

# Currency symbol/emoji
CURRENCY = "🪙"
CURRENCY_NAME = "coins"

# Animation delays (seconds)
SLOTS_ANIMATION_DELAY = 0.5
DICE_ANIMATION_DELAY = 0.3
