# 🎰 Telegram Gambling Bot — Learning Project

A play-money gambling bot for Telegram featuring slots, blackjack, and dice. Built as a learning project to understand bot development, game logic, and eventually cryptocurrency integration.

## 🎯 Project Goals

1. **Learn Telegram bot development** from scratch
2. **Understand game mechanics** — probability, house edge, provably fair systems
3. **Build real software** — databases, user accounts, transactions
4. **Prepare for production** — if you decide to go legit later, you'll know what you're building

---

## 📋 Project Phases

### Phase 1: Foundation ✅ (Current)
- [x] Project structure
- [ ] Basic Telegram bot that responds to commands
- [ ] User registration system
- [ ] Virtual currency (play money) system

### Phase 2: Games 🎮
- [ ] Dice game (simplest — roll and bet)
- [ ] Slots (reels, symbols, paylines)
- [ ] Blackjack (card logic, dealer AI)

### Phase 3: Economy 💰
- [ ] User balances & transactions
- [ ] Daily bonuses / faucet
- [ ] Leaderboards
- [ ] Transaction history

### Phase 4: Polish ✨
- [ ] Inline buttons & smooth UX
- [ ] Game animations (emoji sequences)
- [ ] Statistics & user profiles
- [ ] Admin commands

### Phase 5: Real Money (Future/Optional) 🔐
- [ ] Solana wallet integration
- [ ] Deposit/withdrawal system
- [ ] Provably fair verification
- [ ] Legal compliance (if pursuing)

---

## 🛠️ Tech Stack

| Component | Technology | Why |
|-----------|------------|-----|
| Language | **Python** | Beginner-friendly, great Telegram libraries |
| Bot Framework | **python-telegram-bot** | Well-documented, active community |
| Database | **SQLite** (dev) → **PostgreSQL** (prod) | Start simple, scale later |
| Crypto (later) | **solana-py** | Python SDK for Solana |

---

## 📁 Project Structure

```
gambling-bot-project/
├── README.md           # This file
├── docs/               # Documentation & specs
│   ├── ROADMAP.md      # Detailed development plan
│   ├── GAMES.md        # Game rules & math
│   └── ARCHITECTURE.md # System design
├── src/                # Source code
│   ├── bot.py          # Main bot entry point
│   ├── config.py       # Configuration
│   ├── database.py     # Database models
│   └── games/          # Game implementations
│       ├── dice.py
│       ├── slots.py
│       └── blackjack.py
└── games/              # Game logic specs (for reference)
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- A Telegram account
- A bot token from [@BotFather](https://t.me/BotFather)

### Setup (we'll do this together)
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install python-telegram-bot

# Set your bot token
export BOT_TOKEN="your-token-here"

# Run the bot
python src/bot.py
```

---

## 📚 Learning Resources

- [python-telegram-bot docs](https://docs.python-telegram-bot.org/)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [Solana Python SDK](https://github.com/michaelhly/solana-py) (for later)

---

## ⚠️ Legal Disclaimer

This is a **learning project** using play money. If you want to operate a real-money gambling service, you need proper licensing, legal advice, and compliance with local regulations.

---

*Built with 🛠️ by Tony & Simon*
