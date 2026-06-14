from mplsoccer import Pitch
import matplotlib.pyplot as plt
import plotly.express as px
import numpy as np

# Chart tokens mirror src/style.py (see STYLEGUIDE.md §2/§6); keep in lockstep:
# COLOR_HOME == ACCENT, PLOT_FONT == MUTED, BODY_FONT == BODY.
COLOR_HOME = "#2563eb"
COLOR_AWAY = "#475569"
PITCH_LINE = "#dfe5ee"
PITCH_BG = "none"
PLOT_FONT = "#64748b"
BODY_FONT = "#334155"
GRID = "#eef2f7"

FONT_FAMILY = (
    "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
    "Helvetica, Arial, sans-serif"
)


def _pitch(figsize=(10, 7)):
    """Return (pitch, fig, ax) with a transparent figure + axes and hairline
    markings. Every matplotlib pitch must go through this for consistency."""
    pitch = Pitch(
        pitch_type='statsbomb',
        line_color=PITCH_LINE,
        pitch_color=PITCH_BG,
        goal_type='box',
    )
    fig, ax = pitch.draw(figsize=figsize)
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)
    return pitch, fig, ax


def _style_plotly(fig, height=None):
    """Apply the shared Plotly chrome: transparent backgrounds, Inter font,
    slim margins, horizontal top-left legend, faint y-grid only."""
    fig.update_layout(
        template='plotly_white',
        font=dict(family=FONT_FAMILY, color=BODY_FONT, size=12),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=8, r=8, t=28, b=8),
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='left', x=0),
        title=None,
    )
    if height is not None:
        fig.update_layout(height=height)
    fig.update_xaxes(showgrid=False, color=PLOT_FONT)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, color=PLOT_FONT)
    return fig


def plot_xt_heatmap(zone_xt_df):
    pitch, fig, ax = _pitch(figsize=(12, 8))

    heatmap_data = np.zeros((8, 12))
    for _, row in zone_xt_df.iterrows():
        x, y = int(row['start_zone_x']), int(row['start_zone_y'])
        if 0 <= x < 12 and 0 <= y < 8:
            heatmap_data[y, x] = row['total_xt']

    # Zone bins are SPADL (105x68) indices drawn across the 120x80 statsbomb
    # pitch; cells map by proportion, so the relative pattern is preserved.
    bin_statistic = {'statistic': heatmap_data, 'x_grid': np.linspace(0, 120, 13), 'y_grid': np.linspace(0, 80, 9)}
    pitch.heatmap(bin_statistic, ax=ax, cmap='Blues', edgecolors='white', linewidth=1.5, alpha=0.85)

    return fig


def plot_corridor_comparison(corridor_df):
    fig = px.bar(corridor_df, x='corridor', y='total_xt',
                 labels={'total_xt': 'Total xT', 'corridor': 'Corridor'},
                 color_discrete_sequence=[COLOR_HOME])
    fig = _style_plotly(fig, height=300)
    fig.update_layout(showlegend=False)
    return fig


def plot_xt_flow(segment_df):
    fig = px.line(segment_df, x='time_bin', y='total_xt', markers=True,
                  labels={'time_bin': 'Match Minute', 'total_xt': 'Total xT'})
    fig.update_traces(line_color=COLOR_HOME, marker_color=COLOR_HOME)
    fig = _style_plotly(fig, height=300)
    return fig


def plot_action_type_comparison(player_summary_df):
    cols = [c for c in ['pass', 'carry'] if c in player_summary_df.columns]
    if not cols:
        return None

    top_players = player_summary_df.head(10)
    fig = px.bar(top_players, x='player_name', y=cols, barmode='group',
                 color_discrete_sequence=[COLOR_HOME, COLOR_AWAY])
    fig = _style_plotly(fig, height=360)
    fig.update_layout(legend_title_text='', xaxis_title='', yaxis_title='xT')
    return fig


def plot_top_actions_pitch(top_actions_df):
    pitch, fig, ax = _pitch(figsize=(10, 7))

    teams = top_actions_df['team_name'].unique()
    colors = [COLOR_HOME, COLOR_AWAY] if len(teams) > 1 else [COLOR_HOME]
    team_color_map = {team: colors[i % len(colors)] for i, team in enumerate(teams)}

    for _, row in top_actions_df.iterrows():
        color = team_color_map.get(row['team_name'], COLOR_HOME)
        pitch.arrows(row.start_x, row.start_y, row.end_x, row.end_y,
                     width=3, headwidth=6, headlength=6, color=color, ax=ax, alpha=0.85)

        label = f"{row['player_name']}\n{row['action_type']}\n(+{row['xt_added']:.3f})"
        ax.text(row.start_x, row.start_y, label, color='white', fontsize=7,
                bbox=dict(facecolor=BODY_FONT, alpha=0.85, edgecolor='none', boxstyle='round,pad=0.2'))

    return fig
