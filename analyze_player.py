"""
Simple entry point for NBA Clutch Analysis

Usage:
    python analyze_player.py "LeBron James"
    python analyze_player.py "Stephen Curry" "2022-23"
"""

import sys
import os

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from main import analyze_clutch_shot_quality

def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_player.py \"Player Name\" [season]")
        print("Example: python analyze_player.py \"LeBron James\"")
        print("Example: python analyze_player.py \"Stephen Curry\" \"2022-23\"")
        sys.exit(1)
    
    player_name = sys.argv[1]
    season = sys.argv[2] if len(sys.argv) > 2 else "2023-24"
    
    print(f"🏀 NBA CLUTCH ANALYSIS")
    print(f"Player: {player_name}")
    print(f"Season: {season}")
    print("=" * 50)
    
    result = analyze_clutch_shot_quality(player_name, season)
    
    if result:
        print(f"\n✅ Analysis completed for {player_name}!")
    else:
        print(f"\n❌ Analysis failed for {player_name}")
        print("Please check the player name spelling and try again.")

if __name__ == "__main__":
    main()
