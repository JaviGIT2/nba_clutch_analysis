import pandas as pd
import numpy as np
from nba_api.stats.endpoints import shotchartdetail, playergamelog, leaguedashplayerstats, playbyplay, playbyplayv3
from nba_api.stats.static import players
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
import matplotlib.pyplot as plt
import seaborn as sns
import time
import os
import json

def get_player_id(player_name):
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

def calculate_shooting_zones(df):
    """Calculate shooting performance by court zones"""
    zones = {}
    for zone in df['SHOT_ZONE_BASIC'].unique():
        zone_data = df[df['SHOT_ZONE_BASIC'] == zone]
        zones[zone] = zone_data['SHOT_MADE_FLAG'].mean() if len(zone_data) > 0 else 0
    return zones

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
        def clock_to_seconds(clock_str):
            """Convert PT12M30.50S format to total seconds"""
            import re
            if pd.isna(clock_str) or clock_str == '':
                return 0
            
            pattern = r'PT(\d+)M(\d+\.?\d*)S'
            match = re.match(pattern, str(clock_str))
            
            if match:
                minutes = int(match.group(1))
                seconds = float(match.group(2))
                return minutes * 60 + seconds
            return 0
        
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

def get_shot_data(player_id, season='2023-24'):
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

def clean_shot_data(df):
    df = df.copy()
    df = df[df['SHOT_ZONE_BASIC'] != 'Backcourt']
    df = df[df['SHOT_ATTEMPTED_FLAG'] == 1]  # remove non-attempts
    df = df[['LOC_X', 'LOC_Y', 'SHOT_DISTANCE', 'SHOT_CLOCK', 'PERIOD', 'MINUTES_REMAINING', 
             'SHOT_MADE_FLAG', 'SHOT_ZONE_BASIC', 'SHOT_ZONE_AREA', 'SHOT_ZONE_RANGE',
             'ACTION_TYPE', 'SHOT_TYPE']]
    df.dropna(inplace=True)
    return df

def add_features(df, league_averages, gamelog):
    df = df.copy()
    
    # Existing features
    df['ANGLE'] = np.arctan2(df['LOC_X'], df['LOC_Y']) * (180 / np.pi)
    df['IS_CLUTCH'] = (df['PERIOD'] >= 4) & (df['SHOT_CLOCK'] <= 5)
    df['FINAL_5_MIN'] = (df['PERIOD'] >= 4) & (df['MINUTES_REMAINING'] <= 5)
    
    # Shooting zones features
    df['IS_3PT'] = df['SHOT_TYPE'] == '3PT Field Goal'
    df['IS_PAINT'] = df['SHOT_ZONE_BASIC'] == 'In The Paint (Non-RA)'
    df['IS_RESTRICTED_AREA'] = df['SHOT_ZONE_BASIC'] == 'Restricted Area'
    df['IS_MID_RANGE'] = df['SHOT_ZONE_BASIC'] == 'Mid-Range'
    df['IS_CORNER_3'] = df['SHOT_ZONE_AREA'].str.contains('Corner', na=False)
    
    # Distance-based features
    df['CLOSE_SHOT'] = df['SHOT_DISTANCE'] <= 5
    df['LONG_RANGE'] = df['SHOT_DISTANCE'] >= 25
    
    # Shot clock pressure
    df['LOW_SHOT_CLOCK'] = df['SHOT_CLOCK'] <= 7
    df['VERY_LOW_SHOT_CLOCK'] = df['SHOT_CLOCK'] <= 3
    
    # Shooting splits by zone
    shooting_zones = calculate_shooting_zones(df)
    for zone, avg in shooting_zones.items():
        zone_col = f'ZONE_AVG_{zone.replace(" ", "_").replace("(", "").replace(")", "").upper()}'
        df[zone_col] = avg
    
    # League comparison features
    df['LEAGUE_FG_PCT'] = league_averages['league_fg_pct']
    df['LEAGUE_3PT_PCT'] = league_averages['league_3pt_pct']
    
    # Recent performance momentum (if gamelog available)
    if not gamelog.empty and len(gamelog) >= 5:
        recent_fg_pct = gamelog.head(5)['FG_PCT'].mean()
        recent_3pt_pct = gamelog.head(5)['FG3_PCT'].mean()
        df['RECENT_FG_PCT'] = recent_fg_pct if not pd.isna(recent_fg_pct) else 0.45
        df['RECENT_3PT_PCT'] = recent_3pt_pct if not pd.isna(recent_3pt_pct) else 0.35
    else:
        df['RECENT_FG_PCT'] = 0.45  # Default values
        df['RECENT_3PT_PCT'] = 0.35
    
    return df

def analyze_player_shots(player_name, season='2023-24'):
    """Complete analysis pipeline for a player's shot data"""
    # Get or load player data
    shot_df, league_averages, gamelog, player_id = get_or_load_player_data(player_name, season)
    
    if shot_df is None:
        return None
    
    # Clean the shot data
    shot_df = clean_shot_data(shot_df)
    
    # Add features for machine learning
    shot_df = add_features(shot_df, league_averages, gamelog)
    
    # Select key features for the model
    features = ['SHOT_DISTANCE', 'SHOT_CLOCK', 'ANGLE', 'IS_CLUTCH', 'FINAL_5_MIN',
               'IS_3PT', 'IS_PAINT', 'IS_RESTRICTED_AREA', 'IS_MID_RANGE', 'IS_CORNER_3',
               'CLOSE_SHOT', 'LONG_RANGE', 'LOW_SHOT_CLOCK', 'VERY_LOW_SHOT_CLOCK',
               'RECENT_FG_PCT', 'RECENT_3PT_PCT']
    
    # Add zone averages that were created
    zone_features = [col for col in shot_df.columns if col.startswith('ZONE_AVG_')]
    features.extend(zone_features)
    
    X = shot_df[features]
    y = shot_df['SHOT_MADE_FLAG']
    
    # Train the model
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    
    # Evaluate the model
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    print(f"MSE: {mse:.4f}")
    
    # Feature importance analysis
    feature_importance = pd.DataFrame({
        'feature': features,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\nTop 10 Most Important Features:")
    print(feature_importance.head(10))
    
    # Generate expected field goal percentages
    shot_df['xFG'] = model.predict(X)
    
    # Summary by period
    summary = shot_df.groupby('PERIOD').agg(
        actual_fg=('SHOT_MADE_FLAG', 'mean'),
        expected_fg=('xFG', 'mean'),
        shots=('xFG', 'count')
    ).reset_index()
    
    print("\nShooting Performance by Period:")
    print(summary)
    
    # Create visualization
    plt.figure(figsize=(10, 6))
    sns.scatterplot(data=shot_df, x='xFG', y='SHOT_MADE_FLAG', alpha=0.4)
    plt.xlabel('Expected FG%')
    plt.ylabel('Actual Shot Result (0=Miss, 1=Make)')
    plt.title(f'{player_name} - Shot Results vs Shot Quality')
    plt.show()
    
    return shot_df, model, feature_importance

def main():
    """Main function to run the NBA shot analysis"""
    print("NBA Shot Quality Analysis Tool")
    print("=" * 40)
    
    # Get player name from user input
    player_name = input("Enter player name (FirstName LastName): ")
    
    # Optional: get season input
    season_input = input("Enter season (e.g., '2023-24') or press Enter for default 2023-24: ")
    season = season_input.strip() if season_input.strip() else '2023-24'
    
    # Ask what type of analysis to run
    print("\nSelect analysis type:")
    print("1. Shot Quality Analysis (default)")
    print("2. Clutch Situations Analysis (play-by-play)")
    print("3. Close Game Analysis (PlayByPlayV3 - score diff ≤5)")
    print("4. All analyses")
    
    analysis_choice = input("Enter choice (1, 2, 3, or 4): ").strip()
    if not analysis_choice:
        analysis_choice = "1"
    
    print(f"\nAnalyzing {player_name} for {season} season...")
    
    # Run shot quality analysis
    if analysis_choice in ["1", "4"]:
        print("\n" + "="*50)
        print("SHOT QUALITY ANALYSIS")
        print("="*50)
        result = analyze_player_shots(player_name, season)
        
        if result is not None:
            shot_df, model, feature_importance = result
            print(f"\nShot Quality Analysis complete! Analyzed {len(shot_df)} shots.")
            print("Check the visualization window for the shot quality plot.")
        else:
            print("Shot Quality Analysis failed. Please check the player name and try again.")
    
    # Run clutch situations analysis
    if analysis_choice in ["2", "4"]:
        print("\n" + "="*50)
        print("CLUTCH SITUATIONS ANALYSIS")
        print("="*50)
        clutch_result = analyze_clutch_situations(player_name, season)
        
        if clutch_result is not None:
            clutch_plays, low_shotclock_plays = clutch_result
            print(f"\nClutch Analysis complete!")
        else:
            print("Clutch Analysis failed. Please check the player name and try again.")
    
    # Run close game analysis with PlayByPlayV3
    if analysis_choice in ["3", "4"]:
        print("\n" + "="*50)
        print("CLOSE GAME ANALYSIS (PlayByPlayV3)")
        print("="*50)
        close_game_result = analyze_close_game_situations(player_name, season)
        
        if close_game_result is not None:
            close_game_plays, clock_info = close_game_result
            print(f"\nClose Game Analysis complete!")
        else:
            print("Close Game Analysis failed. Please check the player name and try again.")

if __name__ == "__main__":
    main()
