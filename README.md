# Expected Threat (xT) Explorer | StatsBomb Open Data

Streamlit application for analyzing a single football match through the Expected
Threat (xT) lens, powered by StatsBomb Open Data fetched on demand via
`statsbombpy`.

## What it does

Pick a competition, season, and match, then explore the match across several
views: Match Overview, Team Threat Profiles, Player Contributions, Spatial
Analysis, Top Actions, and a metric Glossary. Results can be filtered by half
and by team.

## How xT is calculated

- Raw StatsBomb events are converted to SPADL actions via `socceraction`. SPADL
  normalizes coordinates to a 105x68 m pitch.
- The pitch is divided into a 12x8 grid (values from Karun Singh's xT
  framework). Each action's xT is the grid value of its end cell minus the grid
  value of its start cell.
- xT is credited only to successful ball-progression moves (passes, crosses,
  set-piece deliveries, take-ons, dribbles, goal kicks, throw-ins). Failed,
  defensive, and terminal actions add zero, so totals reflect threat genuinely
  created rather than raw positional differences.

## Other features

- Minute tracking from match lineups, parsing the full `MM:SS` position
  timestamps and deriving the actual match end so late substitutes are not
  hardcoded to 90 minutes. Used for per-90 stats.
- Heatmaps and pitch visualizations via `mplsoccer`; interactive charts via
  `plotly`.
- StatsBomb API calls are cached with `st.cache_data` and degrade gracefully
  (an empty result with a surfaced error) on network failure.
- A single design system shared across HTML chrome and charts. Color, type,
  and layout tokens are defined once and reused; see `STYLEGUIDE.md`.

## Project structure

- `app.py`: Entry point, UI, and filtering logic.
- `src/compat.py`: Pandera compatibility shim; must be imported before
  `socceraction`.
- `src/loaders.py`: Cached StatsBomb API wrappers.
- `src/processing.py`: SPADL conversion, xT grid application, and minute
  tracking.
- `src/metrics.py`: Aggregation (per-90 stats, spatial bins, temporal flow).
- `src/visuals.py`: Pitch and Plotly chart builders plus their shared
  styling helpers (`_pitch`, `_style_plotly`) and chart color tokens.
- `src/style.py`: Color tokens, global CSS, and the match-header and
  insight-chip components.
- `src/insights.py`: Rule-based match notes.
- `src/glossary.py`: Metric definitions and methodology.
- `src/xt_model.py`: Standalone grid helpers (reference; not wired into the app).

## Styling

The visual system is documented in `STYLEGUIDE.md`. Color, typography, and
layout tokens are defined once in `src/style.py` (chrome) and mirrored in
`src/visuals.py` (charts); add new elements by reusing those tokens rather
than hardcoding values.

## Setup

1. Install dependencies (versions are pinned; `socceraction` and `pandera` are
   kept in lockstep with the shim in `src/compat.py`):
   ```bash
   pip install -r requirements.txt
   ```
2. Run the app:
   ```bash
   streamlit run app.py
   ```