import streamlit as st
import pandas as pd
import numpy as np

import src.compat  # noqa: F401  -- must precede socceraction import (pandera shim)

import socceraction.spadl.statsbomb as sb_spadl
import socceraction.spadl.config as spadlconfig

# SPADL normalises coordinates to a 105x68 m pitch, not StatsBomb's raw 120x80.
PITCH_LENGTH = spadlconfig.field_length
PITCH_WIDTH = spadlconfig.field_width
X_BINS, Y_BINS = 12, 8

SUCCESS_RESULT_ID = spadlconfig.results.index("success")

MOVE_ACTION_TYPES = {
    "pass", "cross", "throw_in",
    "freekick_crossed", "freekick_short",
    "corner_crossed", "corner_short",
    "take_on", "dribble", "goalkick",
}
MOVE_TYPE_IDS = {
    spadlconfig.actiontypes.index(t)
    for t in MOVE_ACTION_TYPES
    if t in spadlconfig.actiontypes
}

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

    def to_bins(coord, pitch, n_bins):
        idx = np.floor(np.asarray(coord, dtype=float) / (pitch / n_bins))
        return np.clip(np.nan_to_num(idx, nan=0.0), 0, n_bins - 1).astype(int)

    start_xb = to_bins(actions['start_x'], PITCH_LENGTH, X_BINS)
    start_yb = to_bins(actions['start_y'], PITCH_WIDTH, Y_BINS)
    end_xb = to_bins(actions['end_x'], PITCH_LENGTH, X_BINS)
    end_yb = to_bins(actions['end_y'], PITCH_WIDTH, Y_BINS)

    actions['start_xt'] = XT_GRID[start_yb, start_xb]
    actions['end_xt'] = XT_GRID[end_yb, end_xb]

    # xT is only credited to successful ball-progression moves; failed,
    # defensive and terminal actions must not accrue threat.
    is_move = actions['type_id'].isin(MOVE_TYPE_IDS)
    is_success = actions['result_id'] == SUCCESS_RESULT_ID
    actions['xt_added'] = np.where(
        is_move & is_success,
        actions['end_xt'] - actions['start_xt'],
        0.0,
    )

    actions['match_id'] = match_id
    action_types = spadlconfig.actiontypes
    actions['action_type'] = actions['type_id'].apply(
        lambda x: action_types[x] if 0 <= x < len(action_types) else 'unknown'
    )

    actions['start_zone_x'] = start_xb
    actions['start_zone_y'] = start_yb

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
    
    # Derive match end from the latest event so late subs aren't hardcoded to 90.
    match_end_min = 90
    minutes_seen = [e.get('minute') for e in _events_list if isinstance(e.get('minute'), (int, float))]
    if minutes_seen:
        match_end_min = max(90, int(max(minutes_seen)) + 1)

    def parse_clock(value, default_min):
        """Parse a 'MM:SS' (or 'HH:MM:SS') StatsBomb clock string to float minutes."""
        if not isinstance(value, str):
            return float(default_min)
        try:
            parts = [int(p) for p in value.split(':')]
        except (ValueError, TypeError):
            return float(default_min)
        if len(parts) == 2:
            return parts[0] + parts[1] / 60.0
        if len(parts) == 3:
            return parts[0] * 60 + parts[1] + parts[2] / 60.0
        return float(default_min)

    minutes_map = {}
    if _lineups_dict:
        for team, lineup_df in _lineups_dict.items():
            for _, row in lineup_df.iterrows():
                p_id = row['player_id']
                total_min = 0.0
                positions = row['positions'] if 'positions' in row else None
                if isinstance(positions, list):
                    for pos in positions:
                        start_m = parse_clock(pos.get('from'), 0)
                        end_m = parse_clock(pos.get('to'), match_end_min)
                        total_min += max(end_m - start_m, 0.0)
                minutes_map[p_id] = max(total_min, 1.0)

    p_stats['minutes_played'] = p_stats['player_id'].map(minutes_map).fillna(float(match_end_min))
    p_stats['match_id'] = match_id
    return p_stats
