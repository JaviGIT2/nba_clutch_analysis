"""
Entry point for the NBA Clutch Analysis application.

This script allows you to run the analysis from the command line:
    python run_analysis.py

Or import and use programmatically:
    from run_analysis import quick_analysis
    results = quick_analysis("LeBron James")
"""

import sys
import os

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Import directly from modules
from main import analyze_clutch_shot_quality, analyze_player_complete


def quick_analysis(player_name, season='2023-24'):
    """
    Quick function to run the complete clutch shot quality analysis
    
    This analysis reveals:
    1. Whether a player is truly "clutch" (performs above expected)
    2. Shot difficulty in clutch situations (easier/harder shots)
    3. Shot selection patterns under pressure
    4. Visual breakdown of clutch performance
    """
    print(f"🏀 NBA CLUTCH SHOT QUALITY ANALYSIS")
    print(f"Player: {player_name}")
    print(f"Season: {season}")
    print("-" * 50)
    
    result = analyze_clutch_shot_quality(player_name, season)
    
    if result:
        print(f"\n✅ Analysis completed successfully!")
        print(f"📊 Key insights:")
        
        clutch_performance = result['clutch_performance']
        difficulty_diff = result['difficulty_difference']
        
        if clutch_performance > 0.01:
            print(f"   🔥 {player_name} is CLUTCH - performs above expected!")
        elif clutch_performance > -0.01:
            print(f"   ⚖️  {player_name} performs as expected in clutch time")
        else:
            print(f"   ⚠️  {player_name} underperforms in clutch situations")
        
        if difficulty_diff > 0.02:
            print(f"   📈 Takes EASIER shots in clutch time")
        elif difficulty_diff < -0.02:
            print(f"   📉 Takes HARDER shots in clutch time")
        else:
            print(f"   ➡️  Shot selection remains similar in clutch time")
    
    return result

def compare_players(players_list, season='2023-24'):
    """
    Compare multiple players' clutch shot quality
    """
    print(f"\n🔄 COMPARING CLUTCH PERFORMANCE:")
    print("=" * 60)
    
    results = {}
    for player in players_list:
        print(f"\nAnalyzing {player}...")
        try:
            result = analyze_clutch_shot_quality(player, season)
            if result:
                results[player] = {
                    'clutch_actual': result['clutch_actual_fg'],
                    'clutch_expected': result['clutch_expected_fg'],
                    'clutch_performance': result['clutch_performance'],
                    'difficulty_change': result['difficulty_difference']
                }
        except Exception as e:
            print(f"Error analyzing {player}: {e}")
    
    # Summary comparison
    if results:
        print(f"\n📊 CLUTCH PERFORMANCE COMPARISON:")
        print("-" * 60)
        print(f"{'Player':<20} {'Clutch FG%':<12} {'vs Expected':<12} {'Difficulty':<12}")
        print("-" * 60)
        
        for player, data in results.items():
            performance = data['clutch_performance']
            difficulty = data['difficulty_change']
            
            perf_symbol = "🔥" if performance > 0.01 else "⚠️" if performance < -0.01 else "⚖️"
            diff_symbol = "📈" if difficulty > 0.02 else "📉" if difficulty < -0.02 else "➡️"
            
            print(f"{player:<20} {data['clutch_actual']:.3f} {perf_symbol}     {performance:+.3f} {perf_symbol}      {difficulty:+.3f} {diff_symbol}")
    
    return results

if __name__ == "__main__":
    # Example 1: Single player analysis
    print("Example 1: Single Player Analysis")
    print("=" * 50)
    
    # Analyze Stephen Curry's clutch shot quality
    curry_result = quick_analysis("Stephen Curry", "2023-24")
    
    print("\n" + "=" * 80)
    
    '''# Example 2: Compare multiple players
    print("\nExample 2: Multi-Player Comparison")
    print("=" * 50)
    
    clutch_players = [
        "Stephen Curry",
        "Damian Lillard", 
        "LeBron James",
        "Kevin Durant"
    ]
    
    comparison = compare_players(clutch_players, "2023-24")
    '''
    print(f"\n🎯 This analysis reveals who is truly clutch vs who just takes easier shots!")
    print(f"📊 Use the visualizations to see detailed shot location and quality patterns.")
