"""
🎮 Casino Games Package

Available games:
- Dice: Simple over/under betting
- Slots: Classic 3-reel slot machine
- Blackjack: 21 vs the dealer
"""

from .dice import DiceGame, DiceResult, BetType, format_dice_result
from .slots import SlotsGame, SlotsResult, format_slots_result
from .blackjack import (
    BlackjackGame, 
    Card, 
    Hand, 
    GameState, 
    GameResult,
    format_blackjack_state,
    get_action_buttons
)

__all__ = [
    # Dice
    'DiceGame',
    'DiceResult', 
    'BetType',
    'format_dice_result',
    
    # Slots
    'SlotsGame',
    'SlotsResult',
    'format_slots_result',
    
    # Blackjack
    'BlackjackGame',
    'Card',
    'Hand',
    'GameState',
    'GameResult',
    'format_blackjack_state',
    'get_action_buttons',
]
