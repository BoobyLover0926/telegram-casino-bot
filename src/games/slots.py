"""
🎰 Slots Game Implementation

Classic 3-reel slot machine with weighted symbols.
"""

import hashlib
import secrets
from dataclasses import dataclass
from typing import Optional


# Symbol definitions: (emoji, weight, payout_multiplier)
# Weights determine probability (higher = more common)
# Total weight = 100
SYMBOLS = [
    ('🍒', 30, 2),     # Cherry - common, low payout
    ('🍋', 25, 3),     # Lemon - common
    ('🍊', 20, 5),     # Orange - medium
    ('🍇', 15, 10),    # Grapes - medium
    ('💎', 8, 25),     # Diamond - rare
    ('7️⃣', 2, 100),    # Seven - very rare, jackpot!
]

TOTAL_WEIGHT = sum(s[1] for s in SYMBOLS)  # Should be 100


@dataclass
class SlotsResult:
    """Result of a slots spin."""
    reels: tuple[str, str, str]
    bet_amount: int
    won: bool
    payout: int
    multiplier: float
    match_type: str  # 'jackpot', 'three', 'two', 'none'
    server_seed: str
    client_seed: str
    nonce: int


class SlotsGame:
    """
    Provably fair slots game.
    
    Each reel is determined by a portion of the hash:
    - Reel 1: hash chars 0-7
    - Reel 2: hash chars 8-15
    - Reel 3: hash chars 16-23
    """
    
    def __init__(self, server_seed: str = None, client_seed: str = "default"):
        self.server_seed = server_seed or secrets.token_hex(32)
        self.client_seed = client_seed
        self.nonce = 0
    
    @property
    def server_seed_hash(self) -> str:
        """Get hash of server seed (shown to player before bet)."""
        return hashlib.sha256(self.server_seed.encode()).hexdigest()
    
    def set_client_seed(self, seed: str) -> None:
        """Allow player to set their own client seed."""
        self.client_seed = seed
    
    def _get_symbol_by_weight(self, value: int) -> str:
        """
        Get symbol based on weighted random value.
        
        Args:
            value: Random value 0-99
        
        Returns:
            Symbol emoji
        """
        cumulative = 0
        for emoji, weight, _ in SYMBOLS:
            cumulative += weight
            if value < cumulative:
                return emoji
        return SYMBOLS[0][0]  # Fallback to cherry
    
    def _generate_reels(self) -> tuple[str, str, str]:
        """
        Generate provably fair reel results.
        
        Each reel uses 8 hex chars from the hash.
        """
        combined = f"{self.server_seed}{self.client_seed}{self.nonce}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        
        # Get values 0-99 for each reel
        reel1_val = int(hash_result[0:8], 16) % TOTAL_WEIGHT
        reel2_val = int(hash_result[8:16], 16) % TOTAL_WEIGHT
        reel3_val = int(hash_result[16:24], 16) % TOTAL_WEIGHT
        
        return (
            self._get_symbol_by_weight(reel1_val),
            self._get_symbol_by_weight(reel2_val),
            self._get_symbol_by_weight(reel3_val)
        )
    
    def _calculate_payout(self, reels: tuple[str, str, str], bet_amount: int) -> tuple[int, float, str]:
        """
        Calculate payout based on reel results.
        
        Returns:
            (payout_amount, multiplier, match_type)
        """
        r1, r2, r3 = reels
        
        # Three of a kind - full payout
        if r1 == r2 == r3:
            for emoji, _, multiplier in SYMBOLS:
                if emoji == r1:
                    match_type = 'jackpot' if emoji == '7️⃣' else 'three'
                    return int(bet_amount * multiplier), multiplier, match_type
        
        # Two of a kind - partial payout
        if r1 == r2 or r2 == r3 or r1 == r3:
            # Find which symbol matched
            if r1 == r2:
                matched = r1
            elif r2 == r3:
                matched = r2
            else:
                matched = r1
            
            # Special case: two 7s
            if matched == '7️⃣':
                return int(bet_amount * 5), 5, 'two'
            
            # Two cherries = return bet
            if matched == '🍒':
                return bet_amount, 1, 'two'
            
            # Other two matches = half bet back
            return int(bet_amount * 0.5), 0.5, 'two'
        
        # No match
        return 0, 0, 'none'
    
    def play(self, bet_amount: int) -> SlotsResult:
        """
        Play a round of slots.
        
        Args:
            bet_amount: Amount wagered
        
        Returns:
            SlotsResult with all game details
        """
        reels = self._generate_reels()
        payout, multiplier, match_type = self._calculate_payout(reels, bet_amount)
        
        result = SlotsResult(
            reels=reels,
            bet_amount=bet_amount,
            won=payout > 0,
            payout=payout,
            multiplier=multiplier,
            match_type=match_type,
            server_seed=self.server_seed,
            client_seed=self.client_seed,
            nonce=self.nonce
        )
        
        self.nonce += 1
        return result
    
    def verify_spin(self, server_seed: str, client_seed: str, nonce: int) -> tuple[str, str, str]:
        """Verify a past spin (for provably fair verification)."""
        combined = f"{server_seed}{client_seed}{nonce}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        
        reel1_val = int(hash_result[0:8], 16) % TOTAL_WEIGHT
        reel2_val = int(hash_result[8:16], 16) % TOTAL_WEIGHT
        reel3_val = int(hash_result[16:24], 16) % TOTAL_WEIGHT
        
        return (
            self._get_symbol_by_weight(reel1_val),
            self._get_symbol_by_weight(reel2_val),
            self._get_symbol_by_weight(reel3_val)
        )
    
    def rotate_seed(self) -> str:
        """Rotate to a new server seed, return old one for verification."""
        old_seed = self.server_seed
        self.server_seed = secrets.token_hex(32)
        self.nonce = 0
        return old_seed


def format_slots_result(result: SlotsResult, animated: bool = False) -> str:
    """Format slots result for Telegram message."""
    
    r1, r2, r3 = result.reels
    
    # Slot machine display
    machine = f"""
╔═══════════════╗
║  {r1}  {r2}  {r3}  ║
╚═══════════════╝"""
    
    # Determine outcome message
    if result.match_type == 'jackpot':
        outcome = "🎉🎉🎉 **JACKPOT!!!** 🎉🎉🎉"
        profit = result.payout - result.bet_amount
        money_line = f"+{profit:,} coins! 💰💰💰"
    elif result.match_type == 'three':
        outcome = "🎉 **THREE OF A KIND!** 🎉"
        profit = result.payout - result.bet_amount
        money_line = f"+{profit:,} coins! 💰"
    elif result.match_type == 'two':
        if result.multiplier >= 1:
            outcome = "✨ **Two matching!**"
            if result.payout > result.bet_amount:
                profit = result.payout - result.bet_amount
                money_line = f"+{profit:,} coins!"
            else:
                money_line = "Bet returned!"
        else:
            outcome = "😐 **Two matching**"
            loss = result.bet_amount - result.payout
            money_line = f"-{loss:,} coins (partial refund)"
    else:
        outcome = "😔 **No match**"
        money_line = f"-{result.bet_amount:,} coins"
    
    return f"""
🎰 **SLOTS** 🎰
{machine}

{outcome}
{money_line}
""".strip()


def get_spinning_frames() -> list[str]:
    """Get animation frames for slot machine spin."""
    import random
    
    frames = []
    all_symbols = [s[0] for s in SYMBOLS]
    
    # Frame 1: All spinning
    for _ in range(3):
        s1 = random.choice(all_symbols)
        s2 = random.choice(all_symbols)
        s3 = random.choice(all_symbols)
        frames.append(f"[ {s1} | {s2} | {s3} ]")
    
    return frames


# ============================================================
# EXAMPLE USAGE
# ============================================================

if __name__ == '__main__':
    print("🎰 Slots Game Demo\n")
    
    game = SlotsGame()
    print(f"Server seed hash: {game.server_seed_hash[:32]}...")
    
    # Play 10 rounds
    total_bet = 0
    total_won = 0
    
    for i in range(10):
        bet = 100
        result = game.play(bet)
        total_bet += bet
        total_won += result.payout
        
        status = "WIN" if result.won else "LOSE"
        print(f"Spin {i+1}: {result.reels} - {result.match_type} - {status} (Payout: {result.payout})")
    
    print(f"\nTotal bet: {total_bet}")
    print(f"Total won: {total_won}")
    print(f"Net: {total_won - total_bet}")
    print(f"Return: {(total_won/total_bet)*100:.1f}%")
