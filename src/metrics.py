import pandas as pd
import numpy as np

def get_player_xt_summary(xt_actions_df, match_stats_df=None):
    if xt_actions_df.empty:
        return pd.DataFrame()
        
    summary = xt_actions_df.groupby(['player_id', 'player_name', 'team_name']).agg(
        total_xt=('xt_added', 'sum'),
        action_count=('xt_added', 'count'),
        avg_xt_per_action=('xt_added', 'mean')
    ).reset_index()
    
    type_xt = xt_actions_df.pivot_table(
        index=['player_id'], 
        columns='action_type', 
        values='xt_added', 
        aggfunc='sum', 
        fill_value=0
    ).reset_index()
    
    summary = summary.merge(type_xt, on='player_id', how='left')
    
    if match_stats_df is not None and not match_stats_df.empty:
        minutes = match_stats_df.groupby('player_id')['minutes_played'].sum().reset_index()
        summary = summary.merge(minutes, on='player_id', how='left')
        safe_minutes = summary['minutes_played'].fillna(90).clip(lower=1)
        summary['xt_per_90'] = (summary['total_xt'] / safe_minutes) * 90

    return summary.sort_values('total_xt', ascending=False)

def get_team_xt_by_match(xt_actions_df):
    if xt_actions_df.empty:
        return pd.DataFrame()
    res = xt_actions_df.groupby(['match_id', 'team_id', 'team_name'])['xt_added'].sum().reset_index()
    res.columns = ['match_id', 'team_id', 'team_name', 'total_xt']
    return res

def get_spatial_xt(xt_actions_df):
    if xt_actions_df.empty:
        return pd.DataFrame(), pd.DataFrame()
        
    df = xt_actions_df.copy()
    df['corridor'] = pd.cut(
        df['start_y'], 
        bins=[0, 26.6, 53.3, 80], 
        labels=['Left', 'Center', 'Right']
    )
    
    corridor_xt = df.groupby('corridor', observed=False)['xt_added'].sum().reset_index()
    corridor_xt.columns = ['corridor', 'total_xt']
    
    zone_xt = df.groupby(['start_zone_x', 'start_zone_y'])['xt_added'].sum().reset_index()
    zone_xt.columns = ['start_zone_x', 'start_zone_y', 'total_xt']
    
    return corridor_xt, zone_xt

def get_temporal_xt(xt_actions_df):
    if xt_actions_df.empty:
        return pd.DataFrame(), pd.DataFrame()
        
    df = xt_actions_df.copy()
    # Classify by period_id, not a 45:00 cutoff, so stoppage time isn't misfiled.
    df['half'] = np.where(df['period_id'] <= 1, 1, 2)
    half_xt = df.groupby('half')['xt_added'].sum().reset_index()
    half_xt.columns = ['half', 'total_xt']
    
    df['time_bin'] = (df['time_seconds'] // 900) * 15
    segment_xt = df.groupby('time_bin')['xt_added'].sum().reset_index()
    segment_xt.columns = ['time_bin', 'total_xt']
    
    return half_xt, segment_xt

def get_top_threat_actions(xt_actions_df, limit=10):
    return xt_actions_df.sort_values('xt_added', ascending=False).head(limit)

def get_xt_efficiency_metrics(xt_actions_df):
    return xt_actions_df.groupby('action_type').agg(
        total_xt=('xt_added', 'sum'),
        avg_xt=('xt_added', 'mean'),
        action_count=('xt_added', 'count')
    ).sort_values('total_xt', ascending=False)
