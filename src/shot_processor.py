"""
Shot data processing and feature engineering module.

This module handles:
- Shot data cleaning and filtering
- Feature engineering for machine learning
- Shooting zone calculations
- Clutch time indicators
- Distance and angle calculations
- Recent performance momentum features
"""

import pandas as pd
import numpy as np


def calculate_shooting_zones(df):
    """Calculate shooting performance by court zones"""
    zones = {}
    for zone in df['SHOT_ZONE_BASIC'].unique():
        zone_data = df[df['SHOT_ZONE_BASIC'] == zone]
        zones[zone] = zone_data['SHOT_MADE_FLAG'].mean() if len(zone_data) > 0 else 0
    return zones


def clean_shot_data(df):
    """Clean and filter shot data"""
    df = df.copy()
    df = df[df['SHOT_ZONE_BASIC'] != 'Backcourt']
    df = df[df['SHOT_ATTEMPTED_FLAG'] == 1]  # remove non-attempts
    df = df[['LOC_X', 'LOC_Y', 'SHOT_DISTANCE', 'PERIOD', 'MINUTES_REMAINING', 
             'SHOT_MADE_FLAG', 'SHOT_ZONE_BASIC', 'SHOT_ZONE_AREA', 'SHOT_ZONE_RANGE',
             'ACTION_TYPE', 'SHOT_TYPE']]
    df.dropna(inplace=True)
    return df


def add_features(df, league_averages, gamelog):
    """Add engineered features for machine learning analysis"""
    df = df.copy()
    
    # Basic geometric features
    df['ANGLE'] = np.arctan2(df['LOC_X'], df['LOC_Y']) * (180 / np.pi)
    
    # Clutch time indicators
    df['IS_CLUTCH'] = (df['PERIOD'] >= 4) & (df['MINUTES_REMAINING'] <= 5)
    df['FINAL_5_MIN'] = (df['PERIOD'] >= 4) & (df['MINUTES_REMAINING'] <= 5)
    
    # Shooting zones features
    df['IS_3PT'] = df['SHOT_TYPE'] == '3PT Field Goal'
    df['IS_PAINT'] = df['SHOT_ZONE_BASIC'] == 'In The Paint (Non-RA)'
    df['IS_RESTRICTED_AREA'] = df['SHOT_ZONE_BASIC'] == 'Restricted Area'
    df['IS_MID_RANGE'] = df['SHOT_ZONE_BASIC'] == 'Mid-Range'
    df['IS_CORNER_3'] = df['SHOT_ZONE_AREA'].str.contains('Corner', na=False)
    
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
