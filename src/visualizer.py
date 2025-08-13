"""
Data visualization module for NBA clutch analysis.

This module provides:
- Shot chart visualizations with NBA court drawing
- Clutch performance comparison charts
- Shot quality distribution plots
- Performance metrics visualization
"""

import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import os
from matplotlib.patches import Arc


def draw_court(ax=None, color='black', lw=2, outer_lines=False):
    """Draw NBA basketball court lines"""
    if ax is None:
        ax = plt.gca()
    
    # Create the basketball hoop
    hoop = plt.Circle((0, 0), radius=7.5, linewidth=lw, color=color, fill=False)
    
    # Create backboard
    backboard = plt.Rectangle((-30, -7.5), 60, -1, linewidth=lw, color=color)
    
    # The paint
    outer_box = plt.Rectangle((-80, -47.5), 160, 190, linewidth=lw, color=color, fill=False)
    inner_box = plt.Rectangle((-60, -47.5), 120, 190, linewidth=lw, color=color, fill=False)
    
    # Create free throw arcs
    top_free_throw = Arc((0, 142.5), 120, 120, theta1=0, theta2=180,
                       linewidth=lw, color=color, fill=False)
    bottom_free_throw = Arc((0, 142.5), 120, 120, theta1=180, theta2=0,
                          linewidth=lw, color=color, linestyle='dashed')
    
    # Restricted Zone
    restricted = Arc((0, 0), 80, 80, theta1=0, theta2=180,
                    linewidth=lw, color=color)
    
    # Three point line
    corner_three_a = plt.Rectangle((-220, -47.5), 0, 140, linewidth=lw, color=color)
    corner_three_b = plt.Rectangle((220, -47.5), 0, 140, linewidth=lw, color=color)
    three_arc = Arc((0, 0), 475, 475, theta1=22, theta2=158,
                   linewidth=lw, color=color)
    
    # Center Court
    center_outer_arc = Arc((0, 422.5), 120, 120, theta1=180, theta2=0,
                         linewidth=lw, color=color)
    center_inner_arc = Arc((0, 422.5), 40, 40, theta1=180, theta2=0,
                         linewidth=lw, color=color)
    
    # List of court elements
    court_elements = [hoop, backboard, outer_box, inner_box, top_free_throw,
                     bottom_free_throw, restricted, corner_three_a,
                     corner_three_b, three_arc, center_outer_arc,
                     center_inner_arc]
    
    if outer_lines:
        outer_lines = plt.Rectangle((-250, -47.5), 500, 470, linewidth=lw,
                                  color=color, fill=False)
        court_elements.append(outer_lines)
    
    for element in court_elements:
        ax.add_patch(element)
    
    return ax


def create_clutch_quality_visualization(shot_df, clutch_shots, regular_shots, player_name):
    """Create comprehensive visualization for clutch shot quality analysis"""
    
    # Create player_output directory if it doesn't exist
    output_dir = "player_output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle(f'{player_name} - Clutch Shot Quality Analysis', fontsize=16, fontweight='bold')
    
    # 1. Actual vs Expected FG% Comparison
    situations = ['Regular Time', 'Clutch Time']
    actual_fg = [regular_shots['SHOT_MADE_FLAG'].mean(), clutch_shots['SHOT_MADE_FLAG'].mean()]
    expected_fg = [regular_shots['xFG'].mean(), clutch_shots['xFG'].mean()]
    
    # Calculate performance vs expected for display
    performance_diff = [
        regular_shots['SHOT_MADE_FLAG'].mean() - regular_shots['xFG'].mean(),
        clutch_shots['SHOT_MADE_FLAG'].mean() - clutch_shots['xFG'].mean()
    ]
    
    x = np.arange(len(situations))
    width = 0.35
    
    bars1 = ax1.bar(x - width/2, actual_fg, width, label='Actual FG%', alpha=0.8, color='darkblue')
    bars2 = ax1.bar(x + width/2, expected_fg, width, label='Expected FG%', alpha=0.8, color='orange')
    
    ax1.set_ylabel('Field Goal Percentage')
    ax1.set_title('Actual vs Expected FG%', fontweight='bold')
    ax1.set_xticks(x)
    
    # Create enhanced x-axis labels with performance values
    enhanced_labels = []
    for i, situation in enumerate(situations):
        perf_val = performance_diff[i]
        color = 'green' if perf_val >= 0 else 'red'
        enhanced_labels.append(f'{situation}\n({perf_val:+.3f})')
    
    ax1.set_xticklabels(enhanced_labels)
    # Color the x-tick labels based on performance
    for i, tick_label in enumerate(ax1.get_xticklabels()):
        color = 'green' if performance_diff[i] >= 0 else 'red'
        tick_label.set_color(color)
        tick_label.set_fontweight('bold')
    
    ax1.legend()
    ax1.set_ylim(0, max(max(actual_fg), max(expected_fg)) * 1.1)
    
    # Add value labels
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                    f'{height:.3f}', ha='center', va='bottom', fontweight='bold')
    
    # 2. Performance vs Expected (Over/Under performance)
    # Use the same performance_diff calculated above for consistency
    colors = ['green' if x >= 0 else 'red' for x in performance_diff]
    bars = ax2.bar(situations, performance_diff, color=colors, alpha=0.7)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)
    ax2.set_ylabel('Performance vs Expected (Actual - xFG%)')
    ax2.set_title('Over/Under Performance vs Expected', fontweight='bold')
    
    # 3. Shot Quality Distribution
    ax3.hist([regular_shots['xFG'], clutch_shots['xFG']], bins=20, alpha=0.7, 
             label=['Regular Time', 'Clutch Time'], color=['lightblue', 'red'])
    ax3.set_xlabel('Expected FG% (Shot Quality)')
    ax3.set_ylabel('Number of Shots')
    ax3.set_title('Shot Quality Distribution', fontweight='bold')
    ax3.legend()
    
    # 4. NBA Shot Chart with Court
    # Create shot chart
    ax4 = draw_court(ax4, outer_lines=True)
    
    if len(clutch_shots) > 0:
        # Plot makes and misses with different colors
        makes = clutch_shots[clutch_shots['SHOT_MADE_FLAG'] == 1]
        misses = clutch_shots[clutch_shots['SHOT_MADE_FLAG'] == 0]
        
        # Plot misses first (so makes appear on top)
        if len(misses) > 0:
            ax4.scatter(misses['LOC_X'], misses['LOC_Y'], 
                       c='red', s=50, alpha=0.6, marker='x', linewidths=2, label='Miss')
        
        # Plot makes
        if len(makes) > 0:
            ax4.scatter(makes['LOC_X'], makes['LOC_Y'], 
                       c='green', s=50, alpha=0.8, marker='o', label='Make')
        
        ax4.legend(loc='upper right')
    
    # Set court dimensions and appearance
    ax4.set_xlim(-250, 250)
    ax4.set_ylim(-47.5, 422.5)
    ax4.set_aspect('equal')
    ax4.set_title(f'{player_name} - Clutch Shot Chart (Final 5 Minutes)', fontweight='bold')
    ax4.tick_params(labelbottom=False, labelleft=False)
    ax4.set_facecolor('#f0f0f0')
    
    plt.tight_layout()
    
    # Save the visualization
    filename = f"{player_name.replace(' ', '_')}_clutch_analysis.png"
    filepath = os.path.join(output_dir, filename)
    plt.savefig(filepath, dpi=300, bbox_inches='tight')
    print(f"Visualization saved to: {filepath}")
    
    plt.show()
    
    # Print detailed breakdown
    print(f"\n{'='*50}")
    print("DETAILED BREAKDOWN")
    print(f"{'='*50}")
    
    if len(clutch_shots) > 0:
        print(f"\nClutch Shot Types:")
        clutch_zones = clutch_shots['SHOT_ZONE_BASIC'].value_counts()
        for zone, count in clutch_zones.items():
            zone_fg = clutch_shots[clutch_shots['SHOT_ZONE_BASIC'] == zone]['SHOT_MADE_FLAG'].mean()
            zone_xfg = clutch_shots[clutch_shots['SHOT_ZONE_BASIC'] == zone]['xFG'].mean()
            print(f"  {zone}: {count} shots, {zone_fg:.3f} FG%, {zone_xfg:.3f} xFG%")
    
    print(f"\n{'='*50}")


def create_shot_chart(shot_df, player_name, title_suffix=""):
    """Create NBA shot chart for a player"""
    fig, ax = plt.subplots(figsize=(12, 11))
    
    # Draw court
    ax = draw_court(ax, outer_lines=True)
    
    if len(shot_df) > 0:
        # Plot makes and misses
        makes = shot_df[shot_df['SHOT_MADE_FLAG'] == 1]
        misses = shot_df[shot_df['SHOT_MADE_FLAG'] == 0]
        
        # Plot misses first
        if len(misses) > 0:
            ax.scatter(misses['LOC_X'], misses['LOC_Y'], 
                      c='red', s=50, alpha=0.6, marker='x', linewidths=2, label='Miss')
        
        # Plot makes
        if len(makes) > 0:
            ax.scatter(makes['LOC_X'], makes['LOC_Y'], 
                      c='green', s=50, alpha=0.8, marker='o', label='Make')
        
        ax.legend(loc='upper right')
    
    # Set court dimensions and appearance
    ax.set_xlim(-250, 250)
    ax.set_ylim(-47.5, 422.5)
    ax.set_aspect('equal')
    ax.set_title(f'{player_name} - Shot Chart{title_suffix}', fontweight='bold', fontsize=14)
    ax.tick_params(labelbottom=False, labelleft=False)
    ax.set_facecolor('#f0f0f0')
    
    plt.tight_layout()
    
    # Create player_output directory if it doesn't exist
    output_dir = "player_output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Save the shot chart
    suffix = title_suffix.replace(" - ", "_").replace(" ", "_").lower() if title_suffix else "shot_chart"
    filename = f"{player_name.replace(' ', '_')}_{suffix}.png"
    filepath = os.path.join(output_dir, filename)
    plt.savefig(filepath, dpi=300, bbox_inches='tight')
    print(f"Shot chart saved to: {filepath}")
    
    plt.show()


def create_performance_comparison(results_dict, title="Player Performance Comparison"):
    """Create a comparison chart for multiple players"""
    if not results_dict:
        print("No data to compare")
        return
    
    players = list(results_dict.keys())
    clutch_performance = [results_dict[p]['clutch_performance'] for p in players]
    difficulty_change = [results_dict[p]['difficulty_change'] for p in players]
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(title, fontsize=16, fontweight='bold')
    
    # Clutch Performance Chart
    colors1 = ['green' if x > 0.01 else 'red' if x < -0.01 else 'orange' for x in clutch_performance]
    bars1 = ax1.bar(players, clutch_performance, color=colors1, alpha=0.7)
    ax1.axhline(y=0, color='black', linestyle='-', linewidth=1)
    ax1.set_ylabel('Performance vs Expected (Actual - xFG%)')
    ax1.set_title('Clutch Performance vs Expected', fontweight='bold')
    ax1.tick_params(axis='x', rotation=45)
    
    # Add value labels
    for bar, value in zip(bars1, clutch_performance):
        ax1.text(bar.get_x() + bar.get_width()/2, 
                bar.get_height() + (0.005 if value >= 0 else -0.015),
                f'{value:+.3f}', ha='center', 
                va='bottom' if value >= 0 else 'top', fontweight='bold')
    
    # Shot Difficulty Change Chart
    colors2 = ['blue' if x > 0.02 else 'red' if x < -0.02 else 'gray' for x in difficulty_change]
    bars2 = ax2.bar(players, difficulty_change, color=colors2, alpha=0.7)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)
    ax2.set_ylabel('Shot Difficulty Change (Clutch - Regular)')
    ax2.set_title('Shot Selection in Clutch Time', fontweight='bold')
    ax2.tick_params(axis='x', rotation=45)
    
    # Add value labels
    for bar, value in zip(bars2, difficulty_change):
        ax2.text(bar.get_x() + bar.get_width()/2, 
                bar.get_height() + (0.005 if value >= 0 else -0.015),
                f'{value:+.3f}', ha='center', 
                va='bottom' if value >= 0 else 'top', fontweight='bold')
    
    plt.tight_layout()
    
    # Create player_output directory if it doesn't exist
    output_dir = "player_output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Save the comparison chart
    filename = f"player_comparison_{len(results_dict)}_players.png"
    filepath = os.path.join(output_dir, filename)
    plt.savefig(filepath, dpi=300, bbox_inches='tight')
    print(f"Comparison chart saved to: {filepath}")
    
    plt.show()
