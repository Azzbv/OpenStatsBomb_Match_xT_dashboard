import streamlit as st
import pandas as pd
import numpy as np
import pandera as pa

if not hasattr(pa, "SchemaModel") and hasattr(pa, "DataFrameModel"):
    pa.SchemaModel = pa.DataFrameModel

_original_field = pa.Field
def _patched_field(*args, **kwargs):
    if 'allow_duplicates' in kwargs:
        kwargs['unique'] = not kwargs.pop('allow_duplicates')
    return _original_field(*args, **kwargs)

if not hasattr(pa.Field, '_is_patched'):
    _patched_field._is_patched = True
    pa.Field = _patched_field

import socceraction.spadl.statsbomb as sb_spadl
import socceraction.xthreat as xthreat
import socceraction.spadl.config as spadlconfig

XT_GRID = np.array([
    [0.00638303, 0.00779606, 0.00841528, 0.00943387, 0.01059327, 0.01214719, 0.01477451, 0.01745104, 0.02122151, 0.02756312, 0.03485185, 0.03794226],
    [0.00750111, 0.00848618, 0.00924933, 0.01029013, 0.01153463, 0.01353031, 0.01604621, 0.01910039, 0.02416034, 0.03120927, 0.04145112, 0.04516602],
    [0.0088796 , 0.00977745, 0.01076518, 0.0121559 , 0.01451313, 0.01637346, 0.01915805, 0.02333509, 0.03030547, 0.04096112, 0.05738018, 0.06456345],
    [0.00941056, 0.01082722, 0.01216549, 0.01461328, 0.01746443, 0.02022437, 0.02456463, 0.03189191, 0.04511528, 0.06371199, 0.09114621, 0.10314614],
    [0.00941056, 0.01082722, 0.01216549, 0.01461328, 0.01746443, 0.02022437, 0.02456463, 0.03189191, 0.04511528, 0.06371199, 0.09114621, 0.10314614],
    [0.0088796 , 0.00977745, 0.01076518, 0.0121559 , 0.01451313, 0.01637346, 0.01915805, 0.02333509, 0.03030547, 0.04096112, 0.05738018, 0.06456345],
    [0.00750111, 0.00848618, 0.00924933, 0.01029013, 0.01153463, 0.01353031, 0.01604621, 0.01910039, 0.02416034, 0.03120927, 0.04145112, 0.04516602],
    [0.00638303, 0.00779606, 0.00841528, 0.00943387, 0.01059327, 0.01214719, 0.01477451, 0.01745104, 0.02122151, 0.02756312, 0.03485185, 0.03794226]
])

@st.cache_data
def process_match_actions(match_id, _events_list, home_team_id):
    if not _events_list: return pd.DataFrame()

    processed = []
    for e in _events_list:
        extra = {}
        for key in ['pass', 'shot', 'carry', 'dribble', 'duel', 'interception', 'foul_committed', 'goalkeeper']:
            if key in e and isinstance(e[key], dict):
                extra[key] = e[key]
        
        processed.append({
            'event_id': str(e.get('id', '')),
            'game_id': int(match_id),
            'period_id': int(e.get('period', 0)),
            'minute': int(e.get('minute', 0)),
            'second': int(e.get('second', 0)),
            'team_id': int(e.get('team', {}).get('id', 0)) if isinstance(e.get('team'), dict) else int(e.get('team_id', 0)),
            'team_name': str(e.get('team', {}).get('name', '')) if isinstance(e.get('team'), dict) else str(e.get('team', '')),
            'player_id': float(e.get('player', {}).get('id', np.nan)) if isinstance(e.get('player'), dict) else float(e.get('player_id', np.nan)),
            'player_name': str(e.get('player', {}).get('name', '')) if isinstance(e.get('player'), dict) else str(e.get('player', '')),
            'type_name': str(e.get('type', {}).get('name', '')) if isinstance(e.get('type'), dict) else str(e.get('type', '')),
            'location': e.get('location'),
            'extra': extra
        })
    
    df_events = pd.DataFrame(processed)

    try:
        actions = sb_spadl.convert_to_actions(df_events, home_team_id=home_team_id)
        if not actions.empty:
            metadata = df_events[['event_id', 'team_name', 'player_name', 'minute', 'second']].rename(columns={'event_id': 'original_event_id'})
            actions = actions.merge(metadata, on='original_event_id', how='left')
            actions['time_seconds'] = ((actions['period_id'] - 1) * 2700) + (actions['minute'] * 60) + actions['second']
    except Exception as e:
        st.error(f"Error converting to SPADL: {e}")
        return pd.DataFrame()

    x_bins, y_bins = 12, 8
    def get_xt_val(x, y):
        xb = min(int(x / (105/x_bins)), x_bins-1)
        yb = min(int(y / (68/y_bins)), y_bins-1)
        return XT_GRID[yb, xb]

    actions['start_xt'] = actions.apply(lambda r: get_xt_val(r.start_x, r.start_y), axis=1)
    actions['end_xt'] = actions.apply(lambda r: get_xt_val(r.end_x, r.end_y), axis=1)
    actions['xt_added'] = actions['end_xt'] - actions['start_xt']
    
    actions['match_id'] = match_id
    action_types = spadlconfig.actiontypes
    actions['action_type'] = actions['type_id'].apply(lambda x: action_types[x] if 0 <= x < len(action_types) else 'unknown')
    
    actions['start_zone_x'] = (actions['start_x'] / (105/x_bins)).astype(int).clip(0, x_bins-1)
    actions['start_zone_y'] = (actions['start_y'] / (68/y_bins)).astype(int).clip(0, y_bins-1)
    
    return actions

@st.cache_data
def get_player_match_stats(_events_list, _lineups_dict, match_id):
    if not _events_list: return pd.DataFrame()
    
    p_data = []
    for e in _events_list:
        p_id = e.get('player', {}).get('id') if isinstance(e.get('player'), dict) else e.get('player_id')
        p_name = e.get('player', {}).get('name') if isinstance(e.get('player'), dict) else e.get('player')
        t_name = e.get('team', {}).get('name') if isinstance(e.get('team'), dict) else e.get('team')
        
        if p_id:
            p_data.append({
                'player_id': p_id,
                'player_name': p_name,
                'team_name': t_name,
                'type': e.get('type', {}).get('name') if isinstance(e.get('type'), dict) else e.get('type')
            })

    if not p_data: return pd.DataFrame()

    df = pd.DataFrame(p_data)
    p_stats = df.groupby(['player_id', 'player_name', 'team_name']).agg(
        event_count=('type', 'count'),
        goals=('type', lambda x: (x == 'Shot').sum()),
    ).reset_index()
    
    minutes_map = {}
    if _lineups_dict:
        for team, lineup_df in _lineups_dict.items():
            for _, row in lineup_df.iterrows():
                p_id = row['player_id']
                total_min = 0
                if 'positions' in row and isinstance(row['positions'], list):
                    for pos in row['positions']:
                        try:
                            start_str = pos.get('from', '00:00')
                            end_str = pos.get('to', '90:00')
                            start_m = int(start_str.split(':')[0])
                            end_m = int(end_str.split(':')[0])
                            total_min += (end_m - start_m)
                        except: total_min += 0
                minutes_map[p_id] = max(total_min, 1)

    p_stats['minutes_played'] = p_stats['player_id'].map(minutes_map).fillna(90)
    p_stats['match_id'] = match_id
    return p_stats
