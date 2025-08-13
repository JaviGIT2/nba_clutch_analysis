# NBA Clutch Analysis

A comprehensive toolkit for analyzing NBA player performance in clutch situations using shot data and play-by-play information.

## Project Structure

```
353-final/
├── src/                          # Main source code
│   ├── __init__.py              # Package initialization
│   ├── data_manager.py          # NBA API interactions & data caching
│   ├── shot_processor.py        # Shot data cleaning & feature engineering
│   ├── ml_analyzer.py           # Machine learning for shot quality prediction
│   ├── playbyplay_analyzer.py   # Play-by-play data analysis
│   ├── visualizer.py            # Plotting and visualization utilities
│   └── main.py                  # Command-line interface & workflow
├── run_analysis.py              # Entry point script
├── nba_clutch_analysis.ipynb    # Jupyter notebook version
├── clutch.py                    # Original monolithic script
└── README.md                    # This file
```

## Modules Overview

### 📊 `data_manager.py`
Handles all NBA API interactions and data persistence:
- Player ID lookups
- Shot chart data fetching
- Game logs and league averages
- File-based caching system (saves to `nba_data/` directory)
- Automatic data loading from cache

### 🏀 `shot_processor.py`
Processes and enhances shot data:
- Cleans raw shot data (removes backcourt shots, non-attempts)
- Feature engineering (shooting angles, clutch indicators, zone analysis)
- Distance and location-based features
- Recent performance momentum tracking

### 🤖 `ml_analyzer.py`
Machine learning analysis for shot quality:
- Random Forest model training for shot success prediction
- Expected vs actual field goal percentage calculations
- Feature importance analysis
- Performance evaluation and metrics

### ⏰ `playbyplay_analyzer.py`
Analyzes play-by-play data for clutch situations:
- PlayByPlayV3 API integration
- Clock format conversion (PT12M30.50S → seconds)
- Close game filtering (score differential ≤5 points)
- Clutch time analysis (4th quarter/OT + ≤5 minutes)

### 📈 `visualizer.py`
Comprehensive visualization suite:
- Clutch vs regular performance comparisons
- Feature importance plots
- Shot quality heat maps
- Time-based performance analysis
- Score differential visualizations

### 🎯 `main.py`
Application coordination and user interface:
- Command-line menu system
- Analysis workflow management
- Programmatic analysis functions

## How to Run the Project

### Prerequisites
- Python 3.7+
- Required packages: `nba_api pandas numpy scikit-learn matplotlib seaborn plotly`


### Installation
```bash
# Navigate to project directory
cd c:\Users\javie\OneDrive\Desktop\CMPT353\353-final

# Install dependencies
pip install nba_api pandas numpy scikit-learn matplotlib seaborn plotly

# OR if using conda:
conda install pandas numpy scikit-learn matplotlib seaborn
pip install nba_api plotly
```

**Python Version:** Python 3.8+ recommended (3.7+ minimum)

### Running the Analysis

#### Option 1: Simple Player Analysis (Recommended)
```bash
py analyze_player.py "LeBron James"
py analyze_player.py "Stephen Curry" "2022-23"
```

#### Option 2: Demo Script with Examples
```bash
py run_analysis.py
```
This runs predefined examples for Stephen Curry, LeBron James, and Damian Lillard.

#### Option 3: Interactive Jupyter Notebook
```bash
# Start Jupyter
jupyter notebook

# Open nba_clutch_analysis.ipynb
# Change PLAYER_NAME variable in the notebook
# Run all cells
```


#### Option 4: Python Import (Programmatic)
```python
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.main import analyze_clutch_shot_quality

# Analyze any player
result = analyze_clutch_shot_quality("Nikola Jokic", "2023-24")
```

### Data Storage
- First run downloads and caches data to `nba_data/` directory
- Subsequent runs use cached data (much faster)
- Delete `nba_data/` folder to refresh data

## Usage

### Command Line Interface
```bash
python run_analysis.py
```


### Programmatic Usage
```python
from src.main import analyze_player_complete
from src.visualizer import create_performance_comparison

# Complete analysis
results = analyze_player_complete("LeBron James", "2023-24")

# Individual components
from src.ml_analyzer import analyze_player_shots
shot_df, model, importance = analyze_player_shots("Stephen Curry")

# Visualizations
create_performance_comparison(shot_df, "Stephen Curry")
```

### Quick Analysis with Visualizations
```python
from run_analysis import quick_analysis

# Automatically runs all analyses and shows plots
results = quick_analysis("Nikola Jokic", "2023-24")
```


### Jupyter Notebook
Open `nba_clutch_analysis.ipynb` for an interactive, visualized analysis experience.

**Note:** The notebook leverages all modules in `src/` for a fully modular, reproducible analysis. All updates to the codebase are automatically reflected in the notebook workflow.

## Analysis Types

1. **Shot Quality Analysis**: Machine learning-based prediction of shot success
2. **Clutch Situations**: Performance in high-pressure moments (4th/OT, low shot clock)
3. **Close Game Analysis**: Performance when score differential ≤5 points
4. **Feature Importance**: Understanding factors that influence shot success

## Key Features

- **Data Persistence**: Automatic caching prevents repeated API calls
- **Rate Limiting**: Built-in delays to respect NBA API limits
- **Comprehensive Metrics**: Multiple performance indicators and comparisons
- **Rich Visualizations**: Professional charts and graphs
- **Modular Design**: Easy to extend and modify individual components
- **Error Handling**: Robust error handling and fallback values

## Dependencies

```python
pandas>=1.3.0
numpy>=1.21.0
matplotlib>=3.4.0
seaborn>=0.11.0
scikit-learn>=1.0.0
nba_api>=1.1.0
```

## Data Sources

- **NBA API**: Official NBA statistics and play-by-play data
- **Shot Charts**: Detailed shot location and outcome data
- **Game Logs**: Recent performance for momentum features
- **League Averages**: Contextual comparison data

## Output

The analysis generates:
- Performance summaries and statistics
- Feature importance rankings
- Multiple visualization charts
- Cached data files for future analysis
- Detailed clutch performance breakdowns

## Examples

Analyze LeBron James' clutch performance:
```python
results = quick_analysis("LeBron James", "2023-24")
# Generates shot quality analysis, clutch performance comparison,
# feature importance plots, and close game analysis
```

Compare clutch vs regular performance:
```python
from src.ml_analyzer import analyze_player_shots
shot_df, model, importance = analyze_player_shots("Damian Lillard")

clutch_fg = shot_df[shot_df['FINAL_5_MIN']]['SHOT_MADE_FLAG'].mean()
regular_fg = shot_df[~shot_df['FINAL_5_MIN']]['SHOT_MADE_FLAG'].mean()
print(f"Clutch FG%: {clutch_fg:.3f}, Regular FG%: {regular_fg:.3f}")
```
