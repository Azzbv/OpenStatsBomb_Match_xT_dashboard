from mplsoccer import Pitch
import matplotlib.pyplot as plt
import plotly.express as px
import numpy as np

def plot_xt_heatmap(zone_xt_df):
    pitch = Pitch(pitch_type='statsbomb', line_color='#7c7c7c', pitch_color='#ffffff', goal_type='box')
    fig, ax = pitch.draw(figsize=(12, 8))

    heatmap_data = np.zeros((8, 12))
    for _, row in zone_xt_df.iterrows():
        x, y = int(row['start_zone_x']), int(row['start_zone_y'])
        if 0 <= x < 12 and 0 <= y < 8:
            heatmap_data[y, x] = row['total_xt']

    # Zone bins are SPADL (105x68) indices drawn across the 120x80 statsbomb
    # pitch; cells map by proportion, so the relative pattern is preserved.
    bin_statistic = {'statistic': heatmap_data, 'x_grid': np.linspace(0, 120, 13), 'y_grid': np.linspace(0, 80, 9)}
    pcm = pitch.heatmap(bin_statistic, ax=ax, cmap='YlOrRd', edgecolors='#e6e9ef', alpha=0.85)
    
    cbar = plt.colorbar(pcm, ax=ax, shrink=0.6, label='Total xT Added')
    cbar.outline.set_edgecolor('#7c7c7c')
    
    ax.set_title("Expected Threat (xT) Distribution", color='#0e1117', fontsize=18, pad=20)
    return fig

def plot_corridor_comparison(corridor_df):
    return px.bar(corridor_df, x='corridor', y='total_xt', 
                  color='corridor', title='xT by Vertical Corridor',
                  template='plotly_white', color_discrete_sequence=['#ff4b4b', '#2ecc71', '#3399ff'])

def plot_xt_flow(segment_df):
    fig = px.line(segment_df, x='time_bin', y='total_xt', markers=True,
                  title='xT Creation Flow (15-min segments)',
                  labels={'time_bin': 'Match Minute', 'total_xt': 'Total xT'},
                  template='plotly_white')
    fig.update_traces(line_color='#2ecc71')
    return fig

def plot_action_type_comparison(player_summary_df):
    cols = [c for c in ['pass', 'carry'] if c in player_summary_df.columns]
    if not cols: return None
        
    top_players = player_summary_df.head(10)
    return px.bar(top_players, x='player_name', y=cols,
                  title='Pass xT vs Carry xT (Top 10 Players)',
                  barmode='group', template='plotly_white')

def plot_top_actions_pitch(top_actions_df):
    pitch = Pitch(pitch_type='statsbomb', line_color='#7c7c7c', pitch_color='#f8f9fb', goal_type='box')
    fig, ax = pitch.draw(figsize=(12, 8))
    
    teams = top_actions_df['team_name'].unique()
    colors = ['#1a9e1c', '#d32f2f'] if len(teams) > 1 else ['#1a9e1c']
    team_color_map = {team: colors[i % len(colors)] for i, team in enumerate(teams)}
    
    for _, row in top_actions_df.iterrows():
        color = team_color_map.get(row['team_name'], '#1a9e1c')
        pitch.arrows(row.start_x, row.start_y, row.end_x, row.end_y, 
                     width=3, headwidth=6, headlength=6, color=color, ax=ax, alpha=0.8)
        
        label = f"{row['player_name']}\n{row['action_type']}\n(+{row['xt_added']:.3f})"
        ax.text(row.start_x, row.start_y, label, color='white', fontsize=7, 
                bbox=dict(facecolor='#333333', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.2'))
        
    ax.set_title(f"Top {len(top_actions_df)} Threat-Generating Actions", color='#0e1117', fontsize=18, pad=20)
    return fig
