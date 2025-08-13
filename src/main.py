"""
Main application module for NBA clutch analysis.

This module provides:
- Command-line interface for the analysis tool
- User input handling and validation
- Analysis workflow coordination
- Menu system for different analysis types
"""

import os
import sys
from contextlib import redirect_stdout
from io import StringIO

try:
    from .ml_analyzer import analyze_player_shots
    from .playbyplay_analyzer import analyze_clutch_situations, analyze_close_game_situations
    from .visualizer import create_clutch_quality_visualization
except ImportError:
    # Fallback for direct execution
    from ml_analyzer import analyze_player_shots
    from playbyplay_analyzer import analyze_clutch_situations, analyze_close_game_situations
    from visualizer import create_clutch_quality_visualization


def save_analysis_output(player_name, output_content):
    """Save analysis text output to player_output folder"""
    output_dir = "player_output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    filename = f"{player_name.replace(' ', '_')}_analysis_report.txt"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(output_content)
    
    print(f"Analysis report saved to: {filepath}")
    return filepath


def analyze_clutch_shot_quality(player_name, season='2023-24'):
    """
    Comprehensive clutch shot quality analysis combining shot difficulty (xFG%) 
    with clutch performance to reveal true clutch ability.
    
    This analysis shows:
    - Shot quality (expected FG%) in clutch vs regular situations
    - Actual FG% vs expected FG% in clutch moments
    - Difficulty of shots taken in pressure situations
    - Whether a player is truly clutch or just takes easier shots
    """
    # Capture all print output
    output_buffer = StringIO()
    
    def print_and_capture(*args, **kwargs):
        """Print to console and capture to buffer"""
        print(*args, **kwargs)
        print(*args, **kwargs, file=output_buffer)
    
    print_and_capture(f"\n{'='*60}")
    print_and_capture(f"CLUTCH SHOT QUALITY ANALYSIS: {player_name.upper()}")
    print_and_capture(f"{'='*60}")
    
    # Get shot quality analysis with xFG model
    shot_result = analyze_player_shots(player_name, season)
    
    if shot_result is None:
        return None
    
    shot_df, model, feature_importance = shot_result
    
    # Analyze clutch vs regular performance with shot quality
    print_and_capture(f"\nAnalyzed {len(shot_df)} total shots")
    
    # Define clutch situations
    clutch_shots = shot_df[shot_df['IS_CLUTCH'] | shot_df['FINAL_5_MIN']].copy()
    regular_shots = shot_df[~(shot_df['IS_CLUTCH'] | shot_df['FINAL_5_MIN'])].copy()
    
    print_and_capture(f"Clutch shots (4th/OT + ≤5 min or ≤5 shot clock): {len(clutch_shots)}")
    print_and_capture(f"Regular shots: {len(regular_shots)}")
    
    if len(clutch_shots) == 0:
        print_and_capture("No clutch shots found for analysis.")
        return None
    
    # Calculate key metrics
    clutch_actual_fg = clutch_shots['SHOT_MADE_FLAG'].mean()
    clutch_expected_fg = clutch_shots['xFG'].mean()
    clutch_performance = clutch_actual_fg - clutch_expected_fg
    
    regular_actual_fg = regular_shots['SHOT_MADE_FLAG'].mean()
    regular_expected_fg = regular_shots['xFG'].mean()
    regular_performance = regular_actual_fg - regular_expected_fg
    
    # Shot difficulty comparison
    clutch_difficulty = clutch_expected_fg
    regular_difficulty = regular_expected_fg
    difficulty_difference = clutch_difficulty - regular_difficulty
    
    print_and_capture(f"\n{'='*50}")
    print_and_capture("CLUTCH PERFORMANCE SUMMARY")
    print_and_capture(f"{'='*50}")
    
    print_and_capture(f"\n📊 FIELD GOAL PERCENTAGES:")
    print_and_capture(f"   Clutch Actual FG%:    {clutch_actual_fg:.3f} ({clutch_actual_fg*100:.1f}%)")
    print_and_capture(f"   Clutch Expected FG%:  {clutch_expected_fg:.3f} ({clutch_expected_fg*100:.1f}%)")
    print_and_capture(f"   Regular Actual FG%:   {regular_actual_fg:.3f} ({regular_actual_fg*100:.1f}%)")
    print_and_capture(f"   Regular Expected FG%: {regular_expected_fg:.3f} ({regular_expected_fg*100:.1f}%)")
    
    print_and_capture(f"\n🎯 PERFORMANCE vs EXPECTED:")
    print_and_capture(f"   Clutch Performance:   {clutch_performance:+.3f}")
    print_and_capture(f"   Regular Performance:  {regular_performance:+.3f}")
    print_and_capture(f"   Clutch Advantage:     {(clutch_performance - regular_performance):+.3f}")
    
    print_and_capture(f"\n🏀 SHOT DIFFICULTY:")
    print_and_capture(f"   Clutch Shot Quality:  {clutch_difficulty:.3f} (higher = easier shots)")
    print_and_capture(f"   Regular Shot Quality: {regular_difficulty:.3f}")
    print_and_capture(f"   Difficulty Change:    {difficulty_difference:+.3f}")
    
    # Interpretation
    print_and_capture(f"\n🔍 CLUTCH ANALYSIS:")
    
    if clutch_performance > 0.02:
        clutch_rating = "🔥 ELITE CLUTCH"
        clutch_desc = "Significantly outperforms shot quality in pressure"
    elif clutch_performance > 0.01:
        clutch_rating = "👍 GOOD CLUTCH"
        clutch_desc = "Performs above expected in pressure situations"
    elif clutch_performance > -0.01:
        clutch_rating = "⚖️  NEUTRAL CLUTCH"
        clutch_desc = "Performs as expected based on shot quality"
    elif clutch_performance > -0.02:
        clutch_rating = "⚠️  BELOW AVERAGE CLUTCH"
        clutch_desc = "Slightly underperforms in pressure situations"
    else:
        clutch_rating = "❌ POOR CLUTCH"
        clutch_desc = "Significantly underperforms in pressure"
    
    print_and_capture(f"   Rating: {clutch_rating}")
    print_and_capture(f"   Analysis: {clutch_desc}")
    
    # Shot selection analysis
    if difficulty_difference > 0.02:
        selection_analysis = "Takes EASIER shots in clutch time"
    elif difficulty_difference > -0.02:
        selection_analysis = "Takes SIMILAR difficulty shots in clutch time"
    else:
        selection_analysis = "Takes HARDER shots in clutch time"
    
    print_and_capture(f"\n📈 SHOT SELECTION:")
    print_and_capture(f"   {selection_analysis}")
    
    # Create comprehensive visualization
    create_clutch_quality_visualization(shot_df, clutch_shots, regular_shots, player_name)
    
    # Save the captured output
    output_content = output_buffer.getvalue()
    save_analysis_output(player_name, output_content)
    
    # Return analysis results
    return {
        'shot_data': shot_df,
        'clutch_shots': clutch_shots,
        'regular_shots': regular_shots,
        'clutch_actual_fg': clutch_actual_fg,
        'clutch_expected_fg': clutch_expected_fg,
        'clutch_performance': clutch_performance,
        'regular_performance': regular_performance,
        'difficulty_difference': difficulty_difference,
        'model': model,
        'feature_importance': feature_importance
    }


def main():
    """Main function to run the NBA clutch shot quality analysis"""
    print("NBA Clutch Shot Quality Analysis Tool")
    print("=" * 45)
    print("Analyzes shot difficulty (xFG%) in clutch situations")
    print("Reveals who is truly clutch and how difficult their shots are")
    print("=" * 45)
    
    # Get player name from user input
    player_name = input("Enter player name (FirstName LastName): ")
    
    # Optional: get season input
    season_input = input("Enter season (e.g., '2023-24') or press Enter for default 2023-24: ")
    season = season_input.strip() if season_input.strip() else '2023-24'
    
    print(f"\nAnalyzing clutch shot quality for {player_name} ({season})...")
    
    # Run comprehensive clutch shot quality analysis
    result = analyze_clutch_shot_quality(player_name, season)
    
    if result is not None:
        print(f"\nClutch Shot Quality Analysis complete!")
        print("Check the visualization window for detailed charts.")
    else:
        print("Analysis failed. Please check the player name and try again.")


def analyze_player_complete(player_name, season='2023-24'):
    """
    Complete clutch shot quality analysis function for programmatic use.
    
    Args:
        player_name (str): Full name of the NBA player
        season (str): NBA season in format '2023-24'
        
    Returns:
        dict: Comprehensive clutch shot quality analysis results
    """
    print(f"Running complete clutch shot quality analysis for {player_name} ({season})...")
    
    try:
        result = analyze_clutch_shot_quality(player_name, season)
        return {'clutch_shot_quality_analysis': result}
    except Exception as e:
        print(f"Error in clutch shot quality analysis: {e}")
        return {'clutch_shot_quality_analysis': None}


if __name__ == "__main__":
    main()
