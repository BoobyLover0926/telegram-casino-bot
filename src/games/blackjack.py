"""
🃏 Blackjack Game Implementation

Classic 21 vs dealer with proper casino rules.
"""

import hashlib
import secrets
import json
from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum


# Card suits and ranks
SUITS = ['♠', '♥', '♦', '♣']
RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']


class GameState(Enum):
    BETTING = "betting"
    PLAYER_TURN = "player_turn"
    DEALER_TURN = "dealer_turn"
    FINISHED = "finished"


class GameResult(Enum):
    PLAYER_BLACKJACK = "player_blackjack"  # 3:2 payout
    PLAYER_WIN = "player_win"              # 1:1 payout
    DEALER_WIN = "dealer_win"              # Lose bet
    PUSH = "push"                          # Return bet
    PLAYER_BUST = "player_bust"            # Lose bet
    DEALER_BUST = "dealer_bust"            # 1:1 payout


@dataclass
class Card:
    rank: str
    suit: str
    
    def __str__(self) -> str:
        return f"{self.rank}{self.suit}"
    
    @property
    def value(self) -> int:
        """Get card value (Ace = 11, face cards = 10)."""
        if self.rank == 'A':
            return 11
        elif self.rank in ['K', 'Q', 'J']:
            return 10
        else:
            return int(self.rank)
    
    def to_dict(self) -> dict:
        return {'rank': self.rank, 'suit': self.suit}
    
    @classmethod
    def from_dict(cls, d: dict) -> 'Card':
        return cls(d['rank'], d['suit'])


@dataclass
class Hand:
    cards: list[Card] = field(default_factory=list)
    
    def add_card(self, card: Card) -> None:
        self.cards.append(card)
    
    @property
    def value(self) -> int:
        """Calculate hand value, adjusting aces as needed."""
        total = sum(c.value for c in self.cards)
        aces = sum(1 for c in self.cards if c.rank == 'A')
        
        # Adjust aces from 11 to 1 if busting
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        
        return total
    
    @property
    def is_blackjack(self) -> bool:
        """Natural blackjack = 2 cards totaling 21."""
        return len(self.cards) == 2 and self.value == 21
    
    @property
    def is_bust(self) -> bool:
        return self.value > 21
    
    def __str__(self) -> str:
        return ' '.join(str(c) for c in self.cards)
    
    def to_list(self) -> list[dict]:
        return [c.to_dict() for c in self.cards]
    
    @classmethod
    def from_list(cls, cards: list[dict]) -> 'Hand':
        hand = cls()
        for c in cards:
            hand.add_card(Card.from_dict(c))
        return hand


@dataclass
class BlackjackGame:
    """
    A single blackjack game session.
    
    Supports saving/loading state for database persistence.
    """
    bet_amount: int = 0
    player_hand: Hand = field(default_factory=Hand)
    dealer_hand: Hand = field(default_factory=Hand)
    deck: list[Card] = field(default_factory=list)
    state: GameState = GameState.BETTING
    result: Optional[GameResult] = None
    payout: int = 0
    
    # Provably fair
    server_seed: str = ""
    client_seed: str = "default"
    nonce: int = 0
    
    def __post_init__(self):
        if not self.server_seed:
            self.server_seed = secrets.token_hex(32)
    
    @property
    def server_seed_hash(self) -> str:
        return hashlib.sha256(self.server_seed.encode()).hexdigest()
    
    def _create_deck(self, num_decks: int = 6) -> list[Card]:
        """Create and shuffle a shoe of cards."""
        deck = []
        for _ in range(num_decks):
            for suit in SUITS:
                for rank in RANKS:
                    deck.append(Card(rank, suit))
        
        # Provably fair shuffle using server seed
        combined = f"{self.server_seed}{self.client_seed}{self.nonce}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        
        # Fisher-Yates shuffle with deterministic random
        for i in range(len(deck) - 1, 0, -1):
            # Use hash to determine swap position
            hash_segment = hash_result[(i * 2) % 60: (i * 2) % 60 + 4]
            if len(hash_segment) < 4:
                hash_segment = hash_result[:4]
            j = int(hash_segment, 16) % (i + 1)
            deck[i], deck[j] = deck[j], deck[i]
        
        return deck
    
    def start_game(self, bet_amount: int) -> None:
        """Start a new game with the given bet."""
        self.bet_amount = bet_amount
        self.deck = self._create_deck()
        self.player_hand = Hand()
        self.dealer_hand = Hand()
        
        # Deal initial cards: player, dealer, player, dealer
        self.player_hand.add_card(self.deck.pop())
        self.dealer_hand.add_card(self.deck.pop())
        self.player_hand.add_card(self.deck.pop())
        self.dealer_hand.add_card(self.deck.pop())  # This one is "face down"
        
        # Check for player blackjack
        if self.player_hand.is_blackjack:
            if self.dealer_hand.is_blackjack:
                # Both have blackjack = push
                self.state = GameState.FINISHED
                self.result = GameResult.PUSH
                self.payout = self.bet_amount
            else:
                # Player blackjack wins 3:2
                self.state = GameState.FINISHED
                self.result = GameResult.PLAYER_BLACKJACK
                self.payout = int(self.bet_amount * 2.5)
        else:
            self.state = GameState.PLAYER_TURN
    
    def hit(self) -> Card:
        """Player takes another card."""
        if self.state != GameState.PLAYER_TURN:
            raise ValueError("Cannot hit - not player's turn")
        
        card = self.deck.pop()
        self.player_hand.add_card(card)
        
        if self.player_hand.is_bust:
            self.state = GameState.FINISHED
            self.result = GameResult.PLAYER_BUST
            self.payout = 0
        
        return card
    
    def stand(self) -> None:
        """Player stands - dealer plays."""
        if self.state != GameState.PLAYER_TURN:
            raise ValueError("Cannot stand - not player's turn")
        
        self.state = GameState.DEALER_TURN
        self._dealer_play()
    
    def double_down(self) -> Card:
        """
        Double the bet, take exactly one card, then stand.
        Only allowed on first action (2 cards).
        """
        if self.state != GameState.PLAYER_TURN:
            raise ValueError("Cannot double - not player's turn")
        if len(self.player_hand.cards) != 2:
            raise ValueError("Can only double on first action")
        
        self.bet_amount *= 2
        card = self.deck.pop()
        self.player_hand.add_card(card)
        
        if self.player_hand.is_bust:
            self.state = GameState.FINISHED
            self.result = GameResult.PLAYER_BUST
            self.payout = 0
        else:
            self.state = GameState.DEALER_TURN
            self._dealer_play()
        
        return card
    
    def _dealer_play(self) -> None:
        """Dealer plays according to house rules (hit on 16, stand on 17+)."""
        while self.dealer_hand.value < 17:
            self.dealer_hand.add_card(self.deck.pop())
        
        # Determine winner
        self.state = GameState.FINISHED
        
        if self.dealer_hand.is_bust:
            self.result = GameResult.DEALER_BUST
            self.payout = self.bet_amount * 2
        elif self.dealer_hand.value > self.player_hand.value:
            self.result = GameResult.DEALER_WIN
            self.payout = 0
        elif self.player_hand.value > self.dealer_hand.value:
            self.result = GameResult.PLAYER_WIN
            self.payout = self.bet_amount * 2
        else:
            self.result = GameResult.PUSH
            self.payout = self.bet_amount
    
    def to_json(self) -> str:
        """Serialize game state for database storage."""
        data = {
            'bet_amount': self.bet_amount,
            'player_hand': self.player_hand.to_list(),
            'dealer_hand': self.dealer_hand.to_list(),
            'deck': [c.to_dict() for c in self.deck],
            'state': self.state.value,
            'result': self.result.value if self.result else None,
            'payout': self.payout,
            'server_seed': self.server_seed,
            'client_seed': self.client_seed,
            'nonce': self.nonce,
        }
        return json.dumps(data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'BlackjackGame':
        """Deserialize game state from database."""
        data = json.loads(json_str)
        
        game = cls()
        game.bet_amount = data['bet_amount']
        game.player_hand = Hand.from_list(data['player_hand'])
        game.dealer_hand = Hand.from_list(data['dealer_hand'])
        game.deck = [Card.from_dict(c) for c in data['deck']]
        game.state = GameState(data['state'])
        game.result = GameResult(data['result']) if data['result'] else None
        game.payout = data['payout']
        game.server_seed = data['server_seed']
        game.client_seed = data['client_seed']
        game.nonce = data['nonce']
        
        return game


def format_blackjack_state(game: BlackjackGame, show_dealer_hole: bool = False) -> str:
    """Format blackjack game state for Telegram message."""
    
    # Dealer hand display
    if show_dealer_hole or game.state == GameState.FINISHED:
        dealer_display = str(game.dealer_hand)
        dealer_value = f"({game.dealer_hand.value})"
    else:
        # Hide hole card
        dealer_display = f"{game.dealer_hand.cards[0]} 🂠"
        dealer_value = f"({game.dealer_hand.cards[0].value}+?)"
    
    # Player hand display
    player_display = str(game.player_hand)
    player_value = f"({game.player_hand.value})"
    
    msg = f"""
🃏 **BLACKJACK** 🃏

**Dealer:** {dealer_display} {dealer_value}

**You:** {player_display} {player_value}
"""
    
    # Add game result if finished
    if game.state == GameState.FINISHED:
        result_text = {
            GameResult.PLAYER_BLACKJACK: "🎉 **BLACKJACK!** 🎉\n+{} coins!",
            GameResult.PLAYER_WIN: "🎉 **You win!** 🎉\n+{} coins!",
            GameResult.DEALER_WIN: "😔 **Dealer wins**\n-{} coins",
            GameResult.PUSH: "🤝 **Push** (tie)\nBet returned",
            GameResult.PLAYER_BUST: "💥 **BUST!**\n-{} coins",
            GameResult.DEALER_BUST: "🎉 **Dealer busts! You win!** 🎉\n+{} coins!",
        }
        
        profit = game.payout - game.bet_amount
        if game.result in [GameResult.DEALER_WIN, GameResult.PLAYER_BUST]:
            msg += "\n" + result_text[game.result].format(game.bet_amount)
        elif game.result == GameResult.PUSH:
            msg += "\n" + result_text[game.result]
        else:
            msg += "\n" + result_text[game.result].format(profit)
    
    return msg.strip()


def get_action_buttons(game: BlackjackGame) -> list[tuple[str, str]]:
    """Get available action buttons based on game state."""
    if game.state != GameState.PLAYER_TURN:
        return []
    
    buttons = [
        ("🃏 Hit", "bj_hit"),
        ("✋ Stand", "bj_stand"),
    ]
    
    # Double only available on first action
    if len(game.player_hand.cards) == 2:
        buttons.insert(1, ("⏫ Double", "bj_double"))
    
    return buttons


# ============================================================
# EXAMPLE USAGE
# ============================================================

if __name__ == '__main__':
    print("🃏 Blackjack Demo\n")
    
    game = BlackjackGame()
    game.start_game(100)
    
    print(format_blackjack_state(game))
    print("\nAvailable actions:", [b[0] for b in get_action_buttons(game)])
    
    # Simulate some play
    while game.state == GameState.PLAYER_TURN:
        if game.player_hand.value < 17:
            card = game.hit()
            print(f"\nHit! Drew {card}")
            print(format_blackjack_state(game))
        else:
            game.stand()
            print("\nStand!")
            print(format_blackjack_state(game, show_dealer_hole=True))
    
    # Test serialization
    json_state = game.to_json()
    print(f"\nSerialized state length: {len(json_state)} chars")
    
    restored = BlackjackGame.from_json(json_state)
    print(f"Restored game result: {restored.result}")
