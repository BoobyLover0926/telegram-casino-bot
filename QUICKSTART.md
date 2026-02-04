# 🚀 Quick Start Guide

Get the bot running in 5 minutes!

---

## Step 1: Get a Bot Token

1. Open Telegram and search for **@BotFather**
2. Send `/newbot`
3. Follow prompts to name your bot
4. Copy the token (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

---

## Step 2: Set Up Python

Make sure you have Python 3.10+ installed.

```bash
# Check your Python version
python --version  # or python3 --version
```

If you don't have Python: https://www.python.org/downloads/

---

## Step 3: Install Dependencies

```bash
# Navigate to project
cd gambling-bot-project

# Create virtual environment (keeps things clean)
python -m venv venv

# Activate it
# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

---

## Step 4: Set Your Token

```bash
# On Mac/Linux:
export BOT_TOKEN="your-token-here"

# On Windows (Command Prompt):
set BOT_TOKEN=your-token-here

# On Windows (PowerShell):
$env:BOT_TOKEN="your-token-here"
```

---

## Step 5: Run the Bot!

```bash
cd src
python bot.py
```

You should see:
```
🎰 Initializing Casino Bot...
✅ Database initialized!
✅ Casino Bot is running! Press Ctrl+C to stop.
```

---

## Step 6: Test It

1. Open Telegram
2. Find your bot (search for the name you gave it)
3. Send `/start`
4. Try `/dice 100 over` or `/slots 50`!

---

## Troubleshooting

### "BOT_TOKEN not set"
→ Make sure you exported the token (Step 4)

### "ModuleNotFoundError: No module named 'telegram'"
→ Run `pip install python-telegram-bot`

### "python: command not found"
→ Try `python3` instead of `python`

### Bot doesn't respond
→ Make sure you're messaging YOUR bot, not someone else's
→ Check the terminal for error messages

---

## What's Next?

Once it's running:
1. Play around with the games
2. Check `docs/GAMES.md` to understand the math
3. Look at `src/bot.py` to see how commands work
4. Try modifying something small!

---

**Need help?** Just ask! 🛠️
