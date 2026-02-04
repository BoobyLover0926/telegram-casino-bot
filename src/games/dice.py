"""
🎲 Dice Game Implementation

Simple over/under game with provably fair results.
"""

import hashlib
import secrets
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class BetType(Enum):
    OVER = "over"    # Roll > 50
    UNDER = "under"  # Roll < 50


@dataclass
class DiceResult:
    """Result of a dice roll."""
    roll: int
    bet_type: BetType
    bet_amount: int
    won: bool
    payout: int
    multiplier: float
    server_seed: str
    client_seed: str
    nonce: int


class DiceGame:
    """
    Provably fair dice game.
    
    The result is determined by:
        hash(server_seed + client_seed + nonce)
    
    Before betting, player sees hash of server_seed.
    After game, server_seed is revealed so they can verify.
    """
    
    # Multiplier for winning bets (includes house edge)
    # True odds would be 2.0x, but with 2% house edge it's 1.96x
    MULTIPLIER = 1.96
    HOUSE_EDGE = 0.02  # 2%
    
    def __init__(self, server_seed: str = None, client_seed: str = "default"):
        """
        Initialize dice game.
        
        Args:
            server_seed: Server's secret seed (generated if not provided)
            client_seed: Client's seed (can be set by player)
        """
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
    
    def _generate_roll(self) -> int:
        """
        Generate provably fair roll 1-100.
        
        The result can be verified by:
        1. Combining server_seed + client_seed + nonce
        2. SHA256 hashing the combination
        3. Taking first 8 hex chars, converting to int
        4. Modulo 100, add 1 for range 1-100
        """
        combined = f"{self.server_seed}{self.client_seed}{self.nonce}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        roll = int(hash_result[:8], 16) % 100 + 1
        return roll
    
    def play(self, bet_type: BetType, bet_amount: int) -> DiceResult:
        """
        Play a round of dice.
        
        Args:
            bet_type: OVER (>50) or UNDER (<50)
            bet_amount: Amount wagered
        
        Returns:
            DiceResult with all game details
        """
        roll = self._generate_roll()
        
        # Determine win condition
        if bet_type == BetType.OVER:
            won = roll > 50
        else:  # UNDER
            won = roll < 50
        # Note: roll == 50 is a loss for both (this is the house edge)
        
        # Calculate payout
        payout = int(bet_amount * self.MULTIPLIER) if won else 0
        
        result = DiceResult(
            roll=roll,
            bet_type=bet_type,
            bet_amount=bet_amount,
            won=won,
            payout=payout,
            multiplier=self.MULTIPLIER if won else 0,
            server_seed=self.server_seed,
            client_seed=self.client_seed,
            nonce=self.nonce
        )
        
        # Increment nonce for next roll
        self.nonce += 1
        
        return result
    
    def verify_roll(self, server_seed: str, client_seed: str, nonce: int) -> int:
        """
        Verify a past roll (for provably fair verification).
        
        Anyone can call this to verify a roll was fair.
        """
        combined = f"{server_seed}{client_seed}{nonce}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        return int(hash_result[:8], 16) % 100 + 1
    
    def rotate_seed(self) -> str:
        """
        Rotate to a new server seed.
        
        Returns the old seed so player can verify past games.
        Call this periodically or when player requests.
        """
        old_seed = self.server_seed
        self.server_seed = secrets.token_hex(32)
        self.nonce = 0
        return old_seed


def format_dice_result(result: DiceResult, include_verification: bool = False) -> str:
    """Format dice result for Telegram message."""
    
    bet_str = "Over 50" if result.bet_type == BetType.OVER else "Under 50"
    
    if result.won:
        outcome = f"🎉 **YOU WIN!** 🎉"
        profit = result.payout - result.bet_amount
        money_line = f"+{profit:,} coins! 💰"
    else:
        outcome = "😔 **You lose**"
        money_line = f"-{result.bet_amount:,} coins"
    
    msg = f"""
🎲 **Dice Roll** 🎲

Roll: **{result.roll}**
Your bet: {bet_str}

{outcome}
{money_line}
"""
    
    if include_verification:
        msg += f"""
---
🔒 **Verify this roll:**
Server Seed: `{result.server_seed[:16]}...`
Client Seed: `{result.client_seed}`
Nonce: `{result.nonce}`
"""
    
    return msg.strip()


# ============================================================
# EXAMPLE USAGE
# ============================================================

if __name__ == '__main__':
    # Demo the dice game
    print("🎲 Dice Game Demo\n")
    
    game = DiceGame()
    print(f"Server seed hash: {game.server_seed_hash[:32]}...")
    print(f"(Show this to player BEFORE they bet)\n")
    
    # Play a few rounds
    for i in range(5):
        bet_type = BetType.OVER if i % 2 == 0 else BetType.UNDER
        result = game.play(bet_type, 100)
        print(f"Round {i+1}: Bet {bet_type.value}, Roll={result.roll}, Won={result.won}")
    
    # Reveal seed for verification
    print(f"\nServer seed revealed: {game.server_seed}")
    print("Player can now verify all rolls were fair!")
    
    # Verify a specific roll
    verified_roll = game.verify_roll(
        game.server_seed,
        game.client_seed,
        0  # First roll
    )
    print(f"Verified roll #0: {verified_roll}")
