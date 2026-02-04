"""
💾 Database Models & Management

Using SQLite for development, easy to migrate to PostgreSQL later.
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

# Database file location
DB_PATH = Path(__file__).parent.parent / "casino.db"


def get_connection() -> sqlite3.Connection:
    """Get database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Access columns by name
    return conn


def init_database() -> None:
    """Create tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            first_name TEXT,
            balance INTEGER DEFAULT 1000,
            total_wagered INTEGER DEFAULT 0,
            total_won INTEGER DEFAULT 0,
            total_lost INTEGER DEFAULT 0,
            games_played INTEGER DEFAULT 0,
            biggest_win INTEGER DEFAULT 0,
            last_daily TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Transactions table (for history)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            type TEXT NOT NULL,  -- 'bet', 'win', 'daily', 'bonus'
            game TEXT,           -- 'dice', 'slots', 'blackjack', null for non-game
            amount INTEGER NOT NULL,
            balance_after INTEGER NOT NULL,
            details TEXT,        -- JSON for game details
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Game sessions (for blackjack mid-game state)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_sessions (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            game TEXT NOT NULL,
            state TEXT NOT NULL,  -- JSON game state
            bet INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Provably fair seeds
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS seeds (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            server_seed TEXT NOT NULL,
            server_seed_hash TEXT NOT NULL,
            client_seed TEXT DEFAULT 'default',
            nonce INTEGER DEFAULT 0,
            revealed BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized!")


# ============================================================
# USER OPERATIONS
# ============================================================

def get_or_create_user(telegram_id: int, username: str = None, first_name: str = None) -> dict:
    """Get user or create if doesn't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Try to get existing user
    cursor.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,))
    row = cursor.fetchone()
    
    if row:
        user = dict(row)
    else:
        # Create new user
        cursor.execute('''
            INSERT INTO users (telegram_id, username, first_name)
            VALUES (?, ?, ?)
        ''', (telegram_id, username, first_name))
        conn.commit()
        
        cursor.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,))
        user = dict(cursor.fetchone())
        print(f"✨ New user created: {first_name} ({telegram_id})")
    
    conn.close()
    return user


def get_balance(telegram_id: int) -> int:
    """Get user's current balance."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT balance FROM users WHERE telegram_id = ?', (telegram_id,))
    row = cursor.fetchone()
    conn.close()
    return row['balance'] if row else 0


def update_balance(telegram_id: int, amount: int, transaction_type: str, game: str = None, details: str = None) -> int:
    """
    Update user balance and log transaction.
    
    Args:
        telegram_id: User's Telegram ID
        amount: Change in balance (positive or negative)
        transaction_type: 'bet', 'win', 'daily', 'bonus'
        game: Game name if applicable
        details: JSON string with game details
    
    Returns:
        New balance
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Update balance
    cursor.execute('''
        UPDATE users 
        SET balance = balance + ?,
            total_wagered = total_wagered + CASE WHEN ? < 0 THEN ABS(?) ELSE 0 END,
            total_won = total_won + CASE WHEN ? > 0 AND ? IN ('win') THEN ? ELSE 0 END,
            total_lost = total_lost + CASE WHEN ? < 0 THEN ABS(?) ELSE 0 END,
            games_played = games_played + CASE WHEN ? = 'bet' THEN 1 ELSE 0 END
        WHERE telegram_id = ?
    ''', (amount, amount, amount, amount, transaction_type, amount, amount, amount, transaction_type, telegram_id))
    
    # Get new balance
    cursor.execute('SELECT id, balance FROM users WHERE telegram_id = ?', (telegram_id,))
    row = cursor.fetchone()
    user_id, new_balance = row['id'], row['balance']
    
    # Log transaction
    cursor.execute('''
        INSERT INTO transactions (user_id, type, game, amount, balance_after, details)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, transaction_type, game, amount, new_balance, details))
    
    conn.commit()
    conn.close()
    
    return new_balance


def claim_daily(telegram_id: int) -> tuple[bool, int, Optional[int]]:
    """
    Attempt to claim daily bonus.
    
    Returns:
        (success, bonus_amount, hours_until_available)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, last_daily FROM users WHERE telegram_id = ?', (telegram_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return False, 0, None
    
    user_id = row['id']
    last_daily = row['last_daily']
    
    # Check if 24 hours have passed
    if last_daily:
        last_claim = datetime.fromisoformat(last_daily)
        next_claim = last_claim + timedelta(hours=24)
        now = datetime.now()
        
        if now < next_claim:
            hours_left = int((next_claim - now).total_seconds() / 3600) + 1
            conn.close()
            return False, 0, hours_left
    
    # Grant daily bonus
    bonus = 500
    cursor.execute('''
        UPDATE users 
        SET balance = balance + ?, last_daily = ?
        WHERE telegram_id = ?
    ''', (bonus, datetime.now().isoformat(), telegram_id))
    
    # Log transaction
    cursor.execute('SELECT balance FROM users WHERE telegram_id = ?', (telegram_id,))
    new_balance = cursor.fetchone()['balance']
    
    cursor.execute('''
        INSERT INTO transactions (user_id, type, amount, balance_after)
        VALUES (?, 'daily', ?, ?)
    ''', (user_id, bonus, new_balance))
    
    conn.commit()
    conn.close()
    
    return True, bonus, None


def get_user_stats(telegram_id: int) -> Optional[dict]:
    """Get user statistics."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT balance, total_wagered, total_won, total_lost, games_played, biggest_win, created_at
        FROM users WHERE telegram_id = ?
    ''', (telegram_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_leaderboard(limit: int = 10) -> list[dict]:
    """Get top players by balance."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT telegram_id, username, first_name, balance, games_played
        FROM users
        ORDER BY balance DESC
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_biggest_win(telegram_id: int, win_amount: int) -> None:
    """Update biggest win if this is larger."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE users 
        SET biggest_win = MAX(biggest_win, ?)
        WHERE telegram_id = ?
    ''', (win_amount, telegram_id))
    conn.commit()
    conn.close()


# ============================================================
# INITIALIZATION
# ============================================================

if __name__ == '__main__':
    # Run directly to initialize database
    init_database()
    print(f"Database created at: {DB_PATH}")
