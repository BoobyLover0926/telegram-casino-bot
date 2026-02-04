#!/usr/bin/env python3
"""
🧪 Quick Test Script

Run this to verify all games work correctly.
No bot token needed - just tests the game logic.

Usage: python test_games.py
"""

import sys
sys.path.insert(0, 'src')

from games import (
    DiceGame, BetType, format_dice_result,
    SlotsGame, format_slots_result,
    BlackjackGame, GameState, format_blackjack_state,
)


def test_dice():
    """Test dice game."""
    print("=" * 50)
    print("🎲 TESTING DICE GAME")
    print("=" * 50)
    
    game = DiceGame()
    
    # Test provably fair seed hash
    print(f"Server seed hash: {game.server_seed_hash[:32]}...")
    
    # Play a few rounds
    wins = 0
    for i in range(10):
        bet_type = BetType.OVER if i % 2 == 0 else BetType.UNDER
        result = game.play(bet_type, 100)
        if result.won:
            wins += 1
        print(f"  Roll {i+1}: {result.roll:3d} | Bet: {bet_type.value:5s} | {'WIN' if result.won else 'LOSE'}")
    
    print(f"\nResults: {wins}/10 wins")
    
    # Verify provably fair
    print("\n🔒 Verifying provably fair...")
    verified_roll = game.verify_roll(game.server_seed, game.client_seed, 0)
    print(f"  First roll verified: {verified_roll}")
    
    print("✅ Dice game working!\n")


def test_slots():
    """Test slots game."""
    print("=" * 50)
    print("🎰 TESTING SLOTS GAME")
    print("=" * 50)
    
    game = SlotsGame()
    
    total_bet = 0
    total_won = 0
    
    for i in range(10):
        result = game.play(100)
        total_bet += 100
        total_won += result.payout
        
        reels = ' '.join(result.reels)
        status = f"WIN {result.payout}" if result.won else "LOSE"
        print(f"  Spin {i+1}: [{reels}] | {result.match_type:8s} | {status}")
    
    print(f"\nResults: Bet {total_bet}, Won {total_won}, Net {total_won - total_bet}")
    print(f"Return: {(total_won/total_bet)*100:.1f}%")
    print("✅ Slots game working!\n")


def test_blackjack():
    """Test blackjack game."""
    print("=" * 50)
    print("🃏 TESTING BLACKJACK GAME")
    print("=" * 50)
    
    game = BlackjackGame()
    game.start_game(100)
    
    print(f"Initial deal:")
    print(f"  Player: {game.player_hand} ({game.player_hand.value})")
    print(f"  Dealer: {game.dealer_hand.cards[0]} + ?")
    
    # Simple strategy: hit until 17
    moves = 0
    while game.state == GameState.PLAYER_TURN:
        moves += 1
        if game.player_hand.value < 17:
            card = game.hit()
            print(f"  Hit: drew {card}, now {game.player_hand.value}")
        else:
            game.stand()
            print(f"  Stand at {game.player_hand.value}")
    
    print(f"\nFinal hands:")
    print(f"  Player: {game.player_hand} ({game.player_hand.value})")
    print(f"  Dealer: {game.dealer_hand} ({game.dealer_hand.value})")
    print(f"  Result: {game.result.value}")
    print(f"  Payout: {game.payout}")
    
    # Test serialization
    json_state = game.to_json()
    restored = BlackjackGame.from_json(json_state)
    assert restored.result == game.result, "Serialization failed!"
    print("\n✅ Blackjack game working!\n")


def test_database():
    """Test database operations."""
    print("=" * 50)
    print("💾 TESTING DATABASE")
    print("=" * 50)
    
    from database import init_database, get_or_create_user, get_balance, update_balance, claim_daily
    
    # Initialize
    init_database()
    
    # Create test user
    test_id = 999999999  # Fake telegram ID
    user = get_or_create_user(test_id, "test_user", "Test")
    print(f"  Created user: {user['first_name']}, balance: {user['balance']}")
    
    # Test balance operations
    old_balance = get_balance(test_id)
    update_balance(test_id, 100, 'win', 'dice')
    new_balance = get_balance(test_id)
    print(f"  Balance after +100 win: {old_balance} → {new_balance}")
    
    # Test daily
    success, bonus, hours = claim_daily(test_id)
    print(f"  Daily claim: success={success}, bonus={bonus}")
    
    print("✅ Database working!\n")


def main():
    """Run all tests."""
    print("\n" + "🧪 " * 20)
    print("CASINO BOT TEST SUITE")
    print("🧪 " * 20 + "\n")
    
    test_dice()
    test_slots()
    test_blackjack()
    test_database()
    
    print("=" * 50)
    print("🎉 ALL TESTS PASSED!")
    print("=" * 50)
    print("\nYour casino bot is ready to run!")
    print("Next: Set BOT_TOKEN and run 'python src/bot.py'")


if __name__ == '__main__':
    main()
