# Expected Threat (xT) Explorer | StatsBomb Open Data

Streamlit application for analyzing football match events using Expected Threat (xT), powered by StatsBomb Open Data.

## Features
- **Real xT Model**: Uses a 12x8 grid derived from Karun Singh's framework to quantify possession value.
- **Robust Minute Tracking**: Calculates actual player time-on-pitch from match lineups (StatsBomb position timestamps).
- **SPADL Integration**: Transforms raw events to SPADL actions for standardized analysis.
- **On-Demand Loading**: Fetches and processes data from StatsBomb API with intelligent caching.

## Project Structure
- `app.py`: Main entry point and UI logic.
- `src/loaders.py`: StatsBomb API wrappers with `st.cache_resource`.
- `src/processing.py`: SPADL conversion, xT grid application, and minute tracking.
- `src/metrics.py`: Data aggregation (per-90 stats, spatial bins, temporal flow).
- `src/visuals.py`: Heatmaps and pitch visualizations using `mplsoccer`.
- `src/glossary.py`: Documentation of metrics and methodology.

## Setup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the app:
   ```bash
   streamlit run app.py
   ```