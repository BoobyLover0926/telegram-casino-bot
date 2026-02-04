# 🎲 Game Specifications

Detailed rules, math, and implementation notes for each game.

---

## 1. 🎲 Dice Game

The simplest game — great starting point.

### Rules
- Player bets an amount and picks a target (e.g., "over 50" or "under 50")
- System rolls 1-100
- Player wins if roll matches their prediction

### Bet Types
| Bet | Condition | Multiplier | House Edge |
|-----|-----------|------------|------------|
| Over 50 | Roll > 50 | 1.96x | 2% |
| Under 50 | Roll < 50 | 1.96x | 2% |
| Exact number | Roll = X | 97x | 3% |
| Range (custom) | Roll in range | Varies | 2% |

### Provably Fair
```
result = hash(server_seed + client_seed + nonce) % 100 + 1
```
- Server seed: generated per session, hash shown before bet
- Client seed: player can set their own
- Nonce: increments each bet
- After game, reveal server seed so player can verify

### Implementation Notes
```python
import hashlib

def roll_dice(server_seed: str, client_seed: str, nonce: int) -> int:
    """Generate provably fair dice roll 1-100"""
    combined = f"{server_seed}{client_seed}{nonce}"
    hash_result = hashlib.sha256(combined.encode()).hexdigest()
    # Take first 8 chars of hash, convert to int, mod 100
    roll = int(hash_result[:8], 16) % 100 + 1
    return roll
```

---

## 2. 🎰 Slots

Classic 3-reel slot machine.

### Symbols & Payouts (3 matching)
| Symbol | Rarity | Payout |
|--------|--------|--------|
| 🍒 Cherry | Common (30%) | 2x |
| 🍋 Lemon | Common (25%) | 3x |
| 🍊 Orange | Medium (20%) | 5x |
| 🍇 Grapes | Medium (15%) | 10x |
| 💎 Diamond | Rare (8%) | 25x |
| 7️⃣ Seven | Rare (2%) | 100x |

### Partial Matches
| Match | Payout |
|-------|--------|
| 2 Cherries | 1x (return bet) |
| 2 Sevens | 5x |
| Any 2 matching | 0.5x |

### House Edge
Target: ~5% house edge (standard for slots)

### Visual Display
```
╔═══════════════╗
║  🍒  🍋  🍊  ║
╚═══════════════╝
```

Animate by editing message:
```
Spinning... 🎰
[ 🍒 | ?? | ?? ]
[ 🍒 | 🍋 | ?? ]
[ 🍒 | 🍋 | 🍊 ]
You lose! Better luck next time.
```

### Implementation Notes
```python
import random

SYMBOLS = [
    ('🍒', 0.30, 2),    # (symbol, probability, payout)
    ('🍋', 0.25, 3),
    ('🍊', 0.20, 5),
    ('🍇', 0.15, 10),
    ('💎', 0.08, 25),
    ('7️⃣', 0.02, 100),
]

def spin_reel() -> str:
    """Spin one reel, return symbol"""
    roll = random.random()
    cumulative = 0
    for symbol, prob, _ in SYMBOLS:
        cumulative += prob
        if roll < cumulative:
            return symbol
    return SYMBOLS[0][0]  # fallback

def spin_slots() -> tuple[str, str, str]:
    """Spin all 3 reels"""
    return (spin_reel(), spin_reel(), spin_reel())

def calculate_payout(reels: tuple, bet: int) -> int:
    """Calculate winnings"""
    if reels[0] == reels[1] == reels[2]:
        # Find payout multiplier
        for symbol, _, payout in SYMBOLS:
            if symbol == reels[0]:
                return bet * payout
    # Add partial match logic here
    return 0
```

---

## 3. 🃏 Blackjack

Classic 21 — player vs dealer.

### Rules
1. Player and dealer get 2 cards each
2. Dealer shows one card face-up
3. Player can: **Hit** (take card), **Stand** (stop), **Double** (2x bet, one card)
4. Goal: Get closer to 21 than dealer without going over
5. Dealer must hit on 16 or less, stand on 17+

### Card Values
| Card | Value |
|------|-------|
| 2-10 | Face value |
| J, Q, K | 10 |
| A | 1 or 11 (player's advantage) |

### Payouts
| Result | Payout |
|--------|--------|
| Win | 1:1 (2x bet) |
| Blackjack (A + 10) | 3:2 (2.5x bet) |
| Push (tie) | Return bet |
| Bust / Lose | Lose bet |

### House Edge
~0.5% with optimal play (lowest of all casino games)

### Deck
Use a virtual 6-deck shoe (standard casino practice):
- 312 cards total
- Reshuffle when ~75% dealt

### Implementation Notes
```python
import random

def create_deck(num_decks: int = 6) -> list:
    """Create shuffled shoe"""
    suits = ['♠', '♥', '♦', '♣']
    ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
    deck = [(rank, suit) for suit in suits for rank in ranks] * num_decks
    random.shuffle(deck)
    return deck

def card_value(card: tuple) -> int:
    """Get card value (Ace = 11, face = 10)"""
    rank = card[0]
    if rank == 'A':
        return 11
    elif rank in ['K', 'Q', 'J']:
        return 10
    else:
        return int(rank)

def hand_value(hand: list) -> int:
    """Calculate hand value, adjusting for aces"""
    value = sum(card_value(c) for c in hand)
    aces = sum(1 for c in hand if c[0] == 'A')
    
    # Adjust aces from 11 to 1 if busting
    while value > 21 and aces > 0:
        value -= 10
        aces -= 1
    
    return value

def format_card(card: tuple) -> str:
    """Display card nicely"""
    return f"{card[0]}{card[1]}"

def format_hand(hand: list) -> str:
    """Display hand"""
    return ' '.join(format_card(c) for c in hand)
```

### Game Flow
```
🃏 BLACKJACK 🃏

Your hand: A♠ 7♥ (18)
Dealer shows: K♦

[Hit] [Stand] [Double]
```

---

## 📊 House Edge Summary

| Game | House Edge | Notes |
|------|------------|-------|
| Dice | 2% | Simple, fast |
| Slots | 5% | Most profitable for house |
| Blackjack | 0.5% | Requires good play |

For a sustainable casino, you want a mix — slots bring profit, blackjack brings players who feel they have an edge.

---

## 🔒 Provably Fair

Key concept for crypto gambling — players can verify results weren't rigged.

### How It Works
1. **Before bet**: Show player hash of server seed
2. **Player bets**: Optionally sets their own client seed
3. **Game plays**: Result determined by combined seeds
4. **After game**: Reveal server seed
5. **Verification**: Player can hash it themselves and confirm

This proves you didn't change the outcome after seeing their bet.

### Implementation
```python
import hashlib
import secrets

class ProvablyFair:
    def __init__(self):
        self.server_seed = secrets.token_hex(32)
        self.client_seed = "default"
        self.nonce = 0
    
    def get_seed_hash(self) -> str:
        """Hash shown to player before bet"""
        return hashlib.sha256(self.server_seed.encode()).hexdigest()
    
    def generate_result(self, max_value: int = 100) -> int:
        """Generate verifiable random number"""
        combined = f"{self.server_seed}{self.client_seed}{self.nonce}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        result = int(hash_result[:8], 16) % max_value
        self.nonce += 1
        return result
    
    def reveal(self) -> str:
        """Reveal server seed for verification"""
        return self.server_seed
```

---

*Next: Let's build these games! 🎮*
