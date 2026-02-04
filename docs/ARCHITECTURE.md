# 🏗️ System Architecture

How all the pieces fit together.

---

## Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        TELEGRAM                             │
│                    (User Interface)                         │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                      bot.py                                 │
│              (Command & Callback Handlers)                  │
│                                                             │
│  /start  /dice  /slots  /blackjack  /balance  /daily       │
└─────────────────────────┬───────────────────────────────────┘
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│   Dice      │  │   Slots     │  │  Blackjack  │
│   Game      │  │   Game      │  │   Game      │
│  (dice.py)  │  │ (slots.py)  │  │(blackjack)  │
└──────┬──────┘  └──────┬──────┘  └──────┬──────┘
       │                │                │
       └────────────────┼────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    database.py                              │
│              (User Data & Transactions)                     │
│                                                             │
│  Users │ Balances │ Stats │ Game Sessions │ Seeds          │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                     SQLite                                  │
│                   (casino.db)                               │
└─────────────────────────────────────────────────────────────┘
```

---

## File Structure

```
gambling-bot-project/
│
├── src/
│   ├── bot.py           # Main entry point, command handlers
│   ├── config.py        # All configuration settings
│   ├── database.py      # User/transaction management
│   │
│   └── games/
│       ├── __init__.py  # Package exports
│       ├── dice.py      # Dice game logic
│       ├── slots.py     # Slots game logic
│       └── blackjack.py # Blackjack game logic
│
├── docs/
│   ├── GAMES.md         # Game rules & math
│   ├── ARCHITECTURE.md  # This file
│   └── ROADMAP.md       # Development plan
│
├── requirements.txt     # Python dependencies
├── README.md           # Project overview
└── casino.db           # SQLite database (created on first run)
```

---

## Data Flow

### 1. User Sends Command

```
User types: /dice 100 over
       │
       ▼
Telegram → bot.py (dice command handler)
       │
       ▼
Parse arguments (amount=100, type=over)
       │
       ▼
database.py: get_or_create_user()
       │
       ▼
Check balance >= 100
       │
       ▼
DiceGame: play(BetType.OVER, 100)
       │
       ▼
database.py: update_balance()
       │
       ▼
Format result message
       │
       ▼
Send reply to Telegram
```

### 2. Blackjack (Multi-Step)

```
/blackjack 100
       │
       ▼
Create BlackjackGame, deal cards
       │
       ▼
Save game state to database
       │
       ▼
Show hand + [Hit] [Stand] [Double] buttons
       │
       ▼
User clicks [Hit]
       │
       ▼
Load game state from database
       │
       ▼
game.hit() → add card
       │
       ▼
Save updated state
       │
       ▼
Show new hand (or result if bust/blackjack)
```

---

## Database Schema

### users
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| telegram_id | INTEGER | Telegram user ID (unique) |
| username | TEXT | @username |
| first_name | TEXT | Display name |
| balance | INTEGER | Current coin balance |
| total_wagered | INTEGER | Lifetime amount bet |
| total_won | INTEGER | Lifetime winnings |
| total_lost | INTEGER | Lifetime losses |
| games_played | INTEGER | Total games |
| biggest_win | INTEGER | Largest single win |
| last_daily | TIMESTAMP | Last daily claim time |
| created_at | TIMESTAMP | Account creation |

### transactions
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| user_id | INTEGER | Foreign key → users |
| type | TEXT | 'bet', 'win', 'daily', 'bonus' |
| game | TEXT | 'dice', 'slots', 'blackjack' |
| amount | INTEGER | Transaction amount (+/-) |
| balance_after | INTEGER | Balance after transaction |
| details | TEXT | JSON with game specifics |
| created_at | TIMESTAMP | Transaction time |

### game_sessions
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| user_id | INTEGER | Foreign key → users |
| game | TEXT | Game type |
| state | TEXT | JSON serialized game state |
| bet | INTEGER | Amount wagered |
| created_at | TIMESTAMP | Session start |

### seeds (Provably Fair)
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| user_id | INTEGER | Foreign key → users |
| server_seed | TEXT | Secret seed |
| server_seed_hash | TEXT | Hash shown to user |
| client_seed | TEXT | User's seed |
| nonce | INTEGER | Current nonce |
| revealed | BOOLEAN | Has seed been revealed |

---

## Provably Fair System

### How It Works

1. **Before game**: Generate server_seed, show hash to player
2. **Player bets**: Can optionally set their own client_seed
3. **Result generated**: `hash(server_seed + client_seed + nonce)`
4. **After game**: Reveal server_seed
5. **Verification**: Player can verify hash matches

### Why It Matters

Traditional online casinos: "Trust us, it's random"  
Provably fair: "Here's the math, verify yourself"

This is essential for crypto gambling — players can mathematically prove the house didn't cheat.

---

## Security Considerations

### Current (Development)
- SQLite database (single file)
- No authentication beyond Telegram
- All data local

### Production Requirements
- PostgreSQL for concurrent access
- Environment variables for secrets
- Rate limiting on bets
- Input validation on all commands
- Proper error handling
- Logging and monitoring

### Crypto Integration (Future)
- Hot wallet for daily operations
- Cold storage for reserves
- Withdrawal limits
- Confirmation requirements
- Transaction signing security

---

## Scaling Path

### Phase 1: Single Bot (Current)
- One bot process
- SQLite database
- ~100 concurrent users

### Phase 2: Production Ready
- PostgreSQL database
- Redis for session cache
- Multiple bot workers
- ~10,000 users

### Phase 3: High Scale
- Microservices architecture
- Separate game servers
- Load balancing
- ~100,000+ users

---

## Next Steps

1. ✅ Core game logic implemented
2. ⏳ Wire games into bot.py
3. ⏳ Connect to database
4. ⏳ Add error handling
5. ⏳ Test thoroughly
6. ⏳ Deploy somewhere

---

*Architecture will evolve as we build. This is the starting point.*
