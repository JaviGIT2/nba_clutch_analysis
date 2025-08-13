"""
NBA Clutch Analysis Package

A comprehensive toolkit for analyzing NBA player performance in clutch situations.

Modules:
- data_manager: NBA API interactions and data caching
- shot_processor: Shot data cleaning and feature engineering  
- ml_analyzer: Machine learning for shot quality prediction
- playbyplay_analyzer: Play-by-play data analysis for clutch situations
- visualizer: Plotting and visualization utilities
- main: Command-line interface and workflow coordination

Usage:
    from src.main import main
    main()
    
    # Or for programmatic use:
    from src.main import analyze_player_complete
    results = analyze_player_complete("LeBron James", "2023-24")
"""

__version__ = "1.0.0"
__author__ = "NBA Analysis Team"

# Don't import everything automatically to avoid circular import issues
# Users can import what they need directly from modules
