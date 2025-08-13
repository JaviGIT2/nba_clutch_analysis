"""
Play-by-play analysis module for clutch situations and close games.

This module handles:
- PlayByPlayV3 API interactions
- Clock format conversion (PT12M30.50S to seconds)
- Close game filtering (score differential ≤5)
- Clutch time analysis (4th quarter/OT + ≤5 minutes)
- Player-specific play filtering
"""

import pandas as pd
import time
import re
from nba_api.stats.endpoints import playbyplayv3

try:
    from .data_manager import get_player_id, get_player_gamelog
except ImportError:
    from data_manager import get_player_id, get_player_gamelog


def clock_to_seconds(clock_str):
    """Convert PT12M30.50S format to total seconds"""
    if pd.isna(clock_str) or clock_str == '':
        return 0
    
    pattern = r'PT(\d+)M(\d+\.?\d*)S'
    match = re.match(pattern, str(clock_str))
    
    if match:
        minutes = int(match.group(1))
        seconds = float(match.group(2))
        return minutes * 60 + seconds
    return 0


def get_clutch_playbyplay_v3_data(game_id, season='2023-24'):
    """Get play-by-play V3 data for clutch situations with clock, period, and score differential"""
    try:
        # Use PlayByPlayV3 endpoint for more detailed data
        response = playbyplayv3.PlayByPlayV3(game_id=game_id)
        time.sleep(1)  # Rate limiting
        pbp_data = response.get_data_frames()[0]
        
        print(f"Available columns in PlayByPlayV3: {pbp_data.columns.tolist()}")
        
        # Calculate score differential if score columns exist
        if 'scoreHome' in pbp_data.columns and 'scoreAway' in pbp_data.columns:
            # Convert scores to numeric, handling empty strings
            pbp_data['scoreHome_num'] = pd.to_numeric(pbp_data['scoreHome'], errors='coerce')
            pbp_data['scoreAway_num'] = pd.to_numeric(pbp_data['scoreAway'], errors='coerce')
            
            # Calculate score differential only where both scores are available
            pbp_data['SCORE_DIFF'] = abs(pbp_data['scoreHome_num'] - pbp_data['scoreAway_num'])
            
            # Filter for close games (score differential <= 5)
            close_game_plays = pbp_data[pbp_data['SCORE_DIFF'] <= 5].copy()
        else:
            # Fallback if score columns don't exist
            close_game_plays = pbp_data.copy()
            close_game_plays['SCORE_DIFF'] = 0
        
        # Filter for clutch time situations (4th quarter/OT + ≤5 minutes remaining)
        clutch_plays = close_game_plays[close_game_plays['period'] >= 4].copy()
        
        # Convert clock format to seconds for filtering
        clutch_plays['clock_seconds'] = clutch_plays['clock'].apply(clock_to_seconds)
        
        # Filter for ≤5 minutes remaining (300 seconds)
        clutch_plays = clutch_plays[clutch_plays['clock_seconds'] <= 300].copy()
        
        # Get additional clock and period information
        clock_info = clutch_plays[['period', 'clock', 'clock_seconds', 'SCORE_DIFF', 
                                  'scoreHome_num', 'scoreAway_num']].copy() if 'scoreHome_num' in clutch_plays.columns else clutch_plays[['period', 'clock', 'clock_seconds', 'SCORE_DIFF']].copy()
        
        return clutch_plays, clock_info
        
    except Exception as e:
        print(f"Error getting PlayByPlayV3 data for game {game_id}: {e}")
        return pd.DataFrame(), pd.DataFrame()


def analyze_close_game_situations(player_name, season='2023-24', max_games=10):
    """Analyze close game situations using PlayByPlayV3 with clock, period, and score data"""
    print(f"Analyzing close game situations for {player_name}...")
    
    # Get player's game log to find game IDs
    player_id = get_player_id(player_name)
    if not player_id:
        print(f"Player {player_name} not found")
        return None
    
    gamelog = get_player_gamelog(player_id, season)
    if gamelog.empty:
        print("No game log data available")
        return None
    
    # Limit to recent games to avoid too many API calls
    recent_games = gamelog.head(max_games)
    
    all_clutch_plays = []
    all_clock_info = []
    
    print(f"Analyzing {len(recent_games)} recent games for close game situations...")
    
    for idx, game in recent_games.iterrows():
        game_id = game['Game_ID']
        print(f"Processing game {game_id}...")
        
        clutch_plays, clock_info = get_clutch_playbyplay_v3_data(game_id, season)
        
        if not clutch_plays.empty:
            # Filter for plays involving our player
            if 'playerName' in clutch_plays.columns:
                player_clutch = clutch_plays[
                    clutch_plays['playerName'].str.contains(player_name, na=False)
                ]
            elif 'PLAYER1_NAME' in clutch_plays.columns:
                player_clutch = clutch_plays[
                    (clutch_plays['PLAYER1_NAME'] == player_name) |
                    (clutch_plays['PLAYER2_NAME'] == player_name) |
                    (clutch_plays['PLAYER3_NAME'] == player_name)
                ]
            else:
                # Fallback to checking description columns
                player_clutch = clutch_plays[
                    clutch_plays['description'].str.contains(player_name, na=False)
                ]
            
            if not player_clutch.empty:
                all_clutch_plays.append(player_clutch)
                all_clock_info.append(clock_info)
    
    # Combine all plays
    if all_clutch_plays:
        combined_clutch = pd.concat(all_clutch_plays, ignore_index=True)
        combined_clock_info = pd.concat(all_clock_info, ignore_index=True)
    else:
        combined_clutch = pd.DataFrame()
        combined_clock_info = pd.DataFrame()
    
    # Analyze the results
    print(f"\nClose Game Analysis Results for {player_name}:")
    print(f"Total clutch plays in close games (≤5 point diff): {len(combined_clutch)}")
    
    if not combined_clock_info.empty:
        print(f"\nClock and Score Analysis:")
        print(f"Average score differential: {combined_clock_info['SCORE_DIFF'].mean():.1f}")
        print(f"Games with score diff ≤ 3: {len(combined_clock_info[combined_clock_info['SCORE_DIFF'] <= 3])}")
        print(f"Games with score diff ≤ 1: {len(combined_clock_info[combined_clock_info['SCORE_DIFF'] <= 1])}")
        
        # Period breakdown
        period_breakdown = combined_clock_info['period'].value_counts().sort_index()
        print(f"\nPeriod breakdown:")
        for period, count in period_breakdown.items():
            period_name = f"Period {period}" if period <= 4 else f"OT{period-4}"
            print(f"{period_name}: {count} plays")
        
        # Time remaining analysis
        time_bins = pd.cut(combined_clock_info['clock_seconds'], 
                          bins=[0, 60, 120, 180, 240, 300], 
                          labels=['0-1 min', '1-2 min', '2-3 min', '3-4 min', '4-5 min'])
        time_breakdown = time_bins.value_counts().sort_index()
        print(f"\nTime remaining breakdown:")
        for time_range, count in time_breakdown.items():
            print(f"{time_range}: {count} plays")
    
    return combined_clutch, combined_clock_info


def analyze_clutch_situations(player_name, season='2023-24', max_games=10):
    """Analyze clutch situations from play-by-play data (legacy function)"""
    print(f"Analyzing clutch situations for {player_name}...")
    
    # Get player's game log to find game IDs
    player_id = get_player_id(player_name)
    if not player_id:
        print(f"Player {player_name} not found")
        return None
    
    gamelog = get_player_gamelog(player_id, season)
    if gamelog.empty:
        print("No game log data available")
        return None
    
    # Limit to recent games to avoid too many API calls
    recent_games = gamelog.head(max_games)
    
    all_clutch_plays = []
    
    print(f"Analyzing {len(recent_games)} recent games...")
    
    for idx, game in recent_games.iterrows():
        game_id = game['Game_ID']
        print(f"Processing game {game_id}...")
        
        # Use the new V3 function instead
        clutch_plays, clock_info = get_clutch_playbyplay_v3_data(game_id, season)
        
        if not clutch_plays.empty:
            # Filter for plays involving our player
            if 'playerName' in clutch_plays.columns:
                player_clutch = clutch_plays[
                    clutch_plays['playerName'].str.contains(player_name, na=False)
                ]
            elif 'PLAYER1_NAME' in clutch_plays.columns:
                player_clutch = clutch_plays[
                    (clutch_plays['PLAYER1_NAME'] == player_name) |
                    (clutch_plays['PLAYER2_NAME'] == player_name) |
                    (clutch_plays['PLAYER3_NAME'] == player_name)
                ]
            else:
                player_clutch = clutch_plays[
                    clutch_plays['description'].str.contains(player_name, na=False)
                ]
            all_clutch_plays.append(player_clutch)
    
    # Combine all plays
    if all_clutch_plays:
        combined_clutch = pd.concat(all_clutch_plays, ignore_index=True)
    else:
        combined_clutch = pd.DataFrame()
    
    # Analyze the results
    print(f"\nClutch Analysis Results for {player_name}:")
    print(f"Total clutch time plays (4th/OT, <5 min): {len(combined_clutch)}")
    
    if not combined_clutch.empty:
        # Analyze types of plays in clutch time
        if 'actionType' in combined_clutch.columns:
            event_types = combined_clutch['actionType'].value_counts()
            print("\nClutch time event types:")
            print(event_types.head())
        elif 'EVENTMSGTYPE' in combined_clutch.columns:
            event_types = combined_clutch['EVENTMSGTYPE'].value_counts()
            print("\nClutch time event types:")
            print(event_types.head())
    
    return combined_clutch, pd.DataFrame()