"""
Data management module for NBA API interactions and file operations.

This module handles:
- Player ID lookups
- NBA API data fetching (shots, game logs, league averages)
- File-based caching system
- Data loading and saving operations
"""

import pandas as pd
import time
import os
import json
from nba_api.stats.endpoints import shotchartdetail, playergamelog, leaguedashplayerstats
from nba_api.stats.static import players


def get_player_id(player_name):
    """Get NBA player ID from player name"""
    player_dict = players.find_players_by_full_name(player_name)
    return player_dict[0]['id'] if player_dict else None


def get_league_averages(season='2023-24'):
    """Get league shooting averages for comparison"""
    try:
        response = leaguedashplayerstats.LeagueDashPlayerStats(
            season=season,
            season_type_all_star='Regular Season'
        )
        time.sleep(1)
        data = response.get_data_frames()[0]
        league_avg_fg = data['FG_PCT'].mean()
        league_avg_3pt = data['FG3_PCT'].mean()
        return {'league_fg_pct': league_avg_fg, 'league_3pt_pct': league_avg_3pt}
    except:
        # Fallback values if API fails
        return {'league_fg_pct': 0.456, 'league_3pt_pct': 0.349}


def get_player_gamelog(player_id, season='2023-24'):
    """Get player's recent game performance for momentum features"""
    try:
        response = playergamelog.PlayerGameLog(
            player_id=player_id,
            season=season,
            season_type_all_star='Regular Season'
        )
        time.sleep(1)
        gamelog = response.get_data_frames()[0]
        return gamelog
    except:
        return pd.DataFrame()


def get_shot_data(player_id, season='2023-24'):
    """Get player shot chart data from NBA API"""
    response = shotchartdetail.ShotChartDetail(
        team_id=0,  # 0 = all teams
        player_id=player_id,
        season_type_all_star='Regular Season',
        season_nullable=season,
        context_measure_simple='FGA'
    )
    time.sleep(1)  # avoid rate-limiting
    data = response.get_data_frames()[0]
    return data


def save_data_to_files(player_name, shot_df, league_averages, gamelog, season='2023-24'):
    """Save all data to files for future use"""
    # Create a data directory if it doesn't exist
    data_dir = 'nba_data'
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
    
    # Clean player name for filename
    clean_name = player_name.replace(' ', '_').replace('.', '')
    
    # Save shot data
    shot_filename = f"{data_dir}/{clean_name}_{season}_shots.csv"
    shot_df.to_csv(shot_filename, index=False)
    print(f"Shot data saved to {shot_filename}")
    
    # Save league averages
    league_filename = f"{data_dir}/league_averages_{season}.json"
    with open(league_filename, 'w') as f:
        json.dump(league_averages, f)
    print(f"League averages saved to {league_filename}")
    
    # Save game log if available
    if not gamelog.empty:
        gamelog_filename = f"{data_dir}/{clean_name}_{season}_gamelog.csv"
        gamelog.to_csv(gamelog_filename, index=False)
        print(f"Game log saved to {gamelog_filename}")


def load_data_from_files(player_name, season='2023-24'):
    """Load data from files if they exist"""
    data_dir = 'nba_data'
    clean_name = player_name.replace(' ', '_').replace('.', '')
    
    shot_filename = f"{data_dir}/{clean_name}_{season}_shots.csv"
    league_filename = f"{data_dir}/league_averages_{season}.json"
    gamelog_filename = f"{data_dir}/{clean_name}_{season}_gamelog.csv"
    
    shot_df = None
    league_averages = None
    gamelog = pd.DataFrame()
    
    try:
        if os.path.exists(shot_filename):
            shot_df = pd.read_csv(shot_filename)
            print(f"Loaded shot data from {shot_filename}")
        
        if os.path.exists(league_filename):
            with open(league_filename, 'r') as f:
                league_averages = json.load(f)
            print(f"Loaded league averages from {league_filename}")
        
        if os.path.exists(gamelog_filename):
            gamelog = pd.read_csv(gamelog_filename)
            print(f"Loaded game log from {gamelog_filename}")
            
    except Exception as e:
        print(f"Error loading data: {e}")
        return None, None, pd.DataFrame()
    
    return shot_df, league_averages, gamelog


def get_or_load_player_data(player_name, season='2023-24'):
    """Get player data either from files or API"""
    player_id = get_player_id(player_name)
    
    if player_id is None:
        print(f"Player '{player_name}' not found. Please check the spelling and try again.")
        return None, None, None, None
    
    # Try to load data from files first
    print(f"Checking for existing data for {player_name}...")
    shot_df, league_averages, gamelog = load_data_from_files(player_name, season)
    
    # If data doesn't exist, fetch from API and save
    if shot_df is None or league_averages is None:
        print(f"Getting data from NBA API for {player_name}...")
        shot_df = get_shot_data(player_id, season)
        league_averages = get_league_averages(season)
        gamelog = get_player_gamelog(player_id, season)
        
        # Save the data for future use
        save_data_to_files(player_name, shot_df, league_averages, gamelog, season)
    else:
        print(f"Using existing data for {player_name}")
    
    print(f"Working with {len(shot_df)} shots")
    return shot_df, league_averages, gamelog, player_id
