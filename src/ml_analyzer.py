"""
Machine learning analysis module for shot quality prediction.

This module handles:
- Random Forest model training for shot success prediction
- Feature importance analysis
- Expected vs actual field goal percentage calculations
- Model evaluation and performance metrics
- Shot quality visualization
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error

try:
    from .data_manager import get_or_load_player_data
    from .shot_processor import clean_shot_data, add_features
except ImportError:
    from data_manager import get_or_load_player_data
    from shot_processor import clean_shot_data, add_features


def train_shot_quality_model(shot_df, features):
    """Train a Random Forest model to predict shot success"""
    X = shot_df[features]
    y = shot_df['SHOT_MADE_FLAG']
    
    # Train the model
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Adjust model parameters to reduce overfitting to geometric features
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=10,  # Limit depth to reduce geometric overfitting
        min_samples_split=20,  # Require more samples for splits
        min_samples_leaf=10,   # Require more samples in leaves
        max_features='sqrt',   # Use fewer features per tree
        random_state=42
    )
    model.fit(X_train, y_train)
    
    # Evaluate the model
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    
    return model, mse, X_train, X_test, y_train, y_test


def calculate_feature_importance(model, features):
    """Calculate and return feature importance DataFrame"""
    feature_importance = pd.DataFrame({
        'feature': features,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    return feature_importance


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
    
    # Select features ordered by basketball importance for clutch situations
    features = [
        # Pressure/situation features (most important for clutch analysis)
        'IS_CLUTCH', 'FINAL_5_MIN',
        
        # Recent performance momentum (very important for clutch)
        'RECENT_FG_PCT', 'RECENT_3PT_PCT',
        
        # Shot difficulty and type (core basketball factors)
        'SHOT_DISTANCE', 'IS_3PT', 'IS_MID_RANGE', 'IS_PAINT', 'IS_RESTRICTED_AREA',
        
        # Location specifics (secondary importance)
        'IS_CORNER_3'
    ]
    
    # Add zone averages that were created
    zone_features = [col for col in shot_df.columns if col.startswith('ZONE_AVG_')]
    features.extend(zone_features)
    
    # Explicitly exclude ANGLE to prevent geometric overfitting
    # (ANGLE is too dominant and not meaningful for clutch performance)
    available_features = [f for f in features if f in shot_df.columns]
    print(f"Using {len(available_features)} features for clutch shot quality model")
    
    # Train the model
    model, mse, X_train, X_test, y_train, y_test = train_shot_quality_model(shot_df, available_features)
    
    print(f"MSE: {mse:.4f}")
    
    # Feature importance analysis
    feature_importance = calculate_feature_importance(model, available_features)
    
    print("\nTop 10 Most Important Features:")
    print(feature_importance.head(10))
    
    # Generate expected field goal percentages
    shot_df['xFG'] = model.predict(shot_df[available_features])
    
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


def generate_performance_summary(shot_df, player_name):
    """Generate a comprehensive performance summary"""
    if shot_df is None or shot_df.empty:
        return None
    
    summary = {}
    
    # Overall performance
    summary['overall_fg'] = shot_df['SHOT_MADE_FLAG'].mean()
    summary['total_shots'] = len(shot_df)
    
    # Clutch performance
    clutch_shots = shot_df[shot_df['IS_CLUTCH']]
    if len(clutch_shots) > 0:
        summary['clutch_fg'] = clutch_shots['SHOT_MADE_FLAG'].mean()
        summary['clutch_shots'] = len(clutch_shots)
    else:
        summary['clutch_fg'] = 0
        summary['clutch_shots'] = 0
    
    # Final 5 minutes performance
    final5_shots = shot_df[shot_df['FINAL_5_MIN']]
    if len(final5_shots) > 0:
        summary['final5_fg'] = final5_shots['SHOT_MADE_FLAG'].mean()
        summary['final5_shots'] = len(final5_shots)
    else:
        summary['final5_fg'] = 0
        summary['final5_shots'] = 0
    
    # Expected vs actual performance
    if 'xFG' in shot_df.columns:
        summary['expected_fg'] = shot_df['xFG'].mean()
        summary['performance_vs_expected'] = summary['overall_fg'] - summary['expected_fg']
        
        if len(final5_shots) > 0 and 'xFG' in final5_shots.columns:
            summary['final5_expected'] = final5_shots['xFG'].mean()
            summary['final5_performance_vs_expected'] = summary['final5_fg'] - summary['final5_expected']
    
    return summary
