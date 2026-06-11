import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

import streamlit as st
import pandas as pd
import pandera as pa
import numpy as np
import plotly.express as px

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

from src.loaders import load_competitions, load_matches, load_events, load_lineups
from src.processing import process_match_actions, get_player_match_stats
from src.metrics import (
    get_player_xt_summary, get_team_xt_by_match, 
    get_spatial_xt, get_temporal_xt, get_top_threat_actions
)
from src.visuals import (
    plot_xt_heatmap, plot_corridor_comparison, 
    plot_xt_flow, plot_action_type_comparison, plot_top_actions_pitch
)
from src.glossary import show_glossary

st.set_page_config(page_title="xT Explorer | StatsBomb Open Data", layout="wide", page_icon="⚽")

st.markdown("""
    <style>
    .main { background-color: #ffffff; color: #1a1c24; }
    .stMetric { background-color: #f8f9fb; padding: 15px; border-radius: 10px; border: 1px solid #e6e9ef; }
    [data-testid="stMetricValue"] { color: #0e1117 !important; }
    [data-testid="stMetricLabel"] { color: #5e6772 !important; }
    .insight-box { 
        background-color: #f1f3f6; 
        color: #1a1c24;
        padding: 20px; 
        border-radius: 10px; 
        border-left: 8px solid #00ff41;
        margin-bottom: 25px;
        line-height: 1.6;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .insight-box b { color: #d32f2f; font-weight: 700; }
    .insight-box h4 { margin-top: 0; color: #0e1117; }
    h1, h2, h3, h4, p { color: #0e1117 !important; }
    </style>
    """, unsafe_allow_html=True)

st.sidebar.title("Expected Threat Explorer")
mode = st.sidebar.radio("Dashboard View", 
    ["Match Overview", "Team Threat Profiles", "Player Contributions", "Spatial Analysis", "Top Actions", "Glossary"])

comps = load_competitions()

if not comps.empty:
    laliga_idx = 0
    if 'La Liga' in comps['competition_name'].values:
        laliga_idx = int(comps['competition_name'].unique().tolist().index('La Liga'))
    
    selected_comp = st.sidebar.selectbox("Competition", comps['competition_name'].unique(), index=laliga_idx)
    c_row = comps[comps['competition_name'] == selected_comp].iloc[0]
    comp_id = c_row['competition_id']
    
    available_seasons = comps[comps['competition_name'] == selected_comp]['season_name'].unique()
    season_idx = 0
    if '2015/2016' in available_seasons:
        season_idx = int(available_seasons.tolist().index('2015/2016'))
        
    selected_season = st.sidebar.selectbox("Season", available_seasons, index=season_idx)
    season_id = comps[(comps['competition_name'] == selected_comp) & (comps['season_name'] == selected_season)]['season_id'].iloc[0]
    
    matches = load_matches(comp_id, season_id)
    
    if not matches.empty:
        match_options = {f"{r['home_team']} vs {r['away_team']} ({r['match_date']})": r['match_id'] for _, r in matches.iterrows()}
        selected_match_name = st.sidebar.selectbox("Select Match", list(match_options.keys()))
        match_id = match_options[selected_match_name]
        
        st.sidebar.markdown("---")
        st.sidebar.subheader("Global Filters")
        
        period_filter = st.sidebar.selectbox("Match Period", ["All Match", "1st Half", "2nd Half"])
        
        match_info = matches[matches['match_id'] == match_id].iloc[0]
        teams_in_match = [match_info['home_team'], match_info['away_team']]
        team_filter = st.sidebar.selectbox("Filter by Team", ["Both Teams"] + teams_in_match)

        with st.spinner("Processing match events..."):
            raw_events = load_events(match_id)
            lineups = load_lineups(match_id)
            home_team_id = match_info['home_team_id']
            xt_actions = process_match_actions(match_id, raw_events, home_team_id)
            player_stats = get_player_match_stats(raw_events, lineups, match_id)
        
        if not xt_actions.empty:
            filtered_actions = xt_actions.copy()
            
            if period_filter == "1st Half":
                filtered_actions = filtered_actions[filtered_actions['period_id'] == 1]
            elif period_filter == "2nd Half":
                filtered_actions = filtered_actions[filtered_actions['period_id'] == 2]
                
            if team_filter != "Both Teams":
                filtered_actions = filtered_actions[filtered_actions['team_name'] == team_filter]

            if mode == "Match Overview":
                st.header(f"Match Analysis: {selected_match_name}")
                
                st.markdown(f"""
                <div class="insight-box">
                <h4>What is Expected Threat (xT)?</h4>
                xT is a 'possession-value' metric. It divides the pitch into a grid and assigns a scoring probability to each cell based on historical data. 
                When a player moves the ball from a cell with low scoring probability to one with higher probability, they 'add' xT.
                <ul>
                    <li><b>Positive xT (+):</b> Moving the ball into more dangerous areas (e.g., a progressive pass into the final third).</li>
                    <li><b>Negative xT (-):</b> Moving the ball backwards or away from the goal. This isn't necessarily a mistake—it often helps maintain possession—but it reduces the immediate probability of scoring from that specific sequence.</li>
                </ul>
                This match saw <b>{filtered_actions['xt_added'].sum():.2f} xT</b> added in total.
                </div>
                """, unsafe_allow_html=True)

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Match xT", f"{filtered_actions['xt_added'].sum():.2f}")
                with col2:
                    home_team = match_info['home_team']
                    home_xt = filtered_actions[filtered_actions['team_name'] == home_team]['xt_added'].sum()
                    st.metric(f"{home_team} xT", f"{home_xt:.2f}")
                with col3:
                    away_team = match_info['away_team']
                    away_xt = filtered_actions[filtered_actions['team_name'] == away_team]['xt_added'].sum()
                    st.metric(f"{away_team} xT", f"{away_xt:.2f}")
                
                st.subheader("xT Flow Over Time")
                st.markdown("This chart tracks the cumulative threat created by each team in 15-minute intervals. Spikes indicate periods of heavy pressure or successful counter-attacks.")
                _, segment_xt = get_temporal_xt(filtered_actions)
                st.plotly_chart(plot_xt_flow(segment_xt), use_container_width=True)

            elif mode == "Team Threat Profiles":
                st.header("Team Threat Profiling")
                
                st.markdown("""
                <div class="insight-box">
                <h4>Analyzing Team Efficiency vs. Volume</h4>
                These charts explain <b>how</b> teams create danger.
                <ul>
                    <li><b>Action Efficiency (Avg xT):</b> Measures the 'risk/reward' of typical actions. A high average for 'Pass' suggests a team that looks for line-breaking balls rather than safe sideways passes.</li>
                    <li><b>Total Threat Volume:</b> Measures the total cumulative impact. A team might have low efficiency but high volume if they dominate the ball and constantly recycle attacks.</li>
                </ul>
                <b>Tip:</b> If a team has high <i>Carry</i> efficiency but low <i>Pass</i> efficiency, they rely on individual dribbling to progress rather than collective passing sequences.
                </div>
                """, unsafe_allow_html=True)

                team_xt = get_team_xt_by_match(filtered_actions)
                st.subheader("Match Summary Table")
                st.dataframe(team_xt, hide_index=True, use_container_width=True)
                
                st.markdown("---")
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("Action Efficiency (Avg xT)")
                    avg_eff = filtered_actions.groupby(['team_name', 'action_type'])['xt_added'].mean().reset_index()
                    fig_avg = px.bar(avg_eff, x='action_type', y='xt_added', color='team_name', 
                                   barmode='group', template='plotly_white',
                                   labels={'xt_added': 'Avg xT', 'action_type': 'Action'},
                                   color_discrete_sequence=['#00ff41', '#ff4b4b'])
                    fig_avg.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                    st.plotly_chart(fig_avg, use_container_width=True)
                    
                with col2:
                    st.subheader("Total Threat Volume")
                    sum_eff = filtered_actions.groupby(['team_name', 'action_type'])['xt_added'].sum().reset_index()
                    fig_sum = px.bar(sum_eff, x='action_type', y='xt_added', color='team_name', 
                                   barmode='group', template='plotly_white',
                                   labels={'xt_added': 'Total xT', 'action_type': 'Action'},
                                   color_discrete_sequence=['#00ff41', '#ff4b4b'])
                    fig_sum.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                    st.plotly_chart(fig_sum, use_container_width=True)

            elif mode == "Player Contributions":
                st.header("Player-Level xT Contribution")
                
                st.markdown("""
                <div class="insight-box">
                <h4>The Unsung Heroes of Attack</h4>
                Traditional stats (goals/assists) miss the 2-3 passes <i>before</i> the shot. xT captures this. 
                Players at the top of this list are the ones moving the team from the middle third into the box.
                <br><br>
                <b>Total xT:</b> Cumulative value of all actions.<br>
                <b>Avg xT:</b> How dangerous the player's <i>average</i> action is. High Avg xT suggests a vertical, progressive player.
                </div>
                """, unsafe_allow_html=True)

                summary = get_player_xt_summary(filtered_actions, player_stats)
                st.dataframe(summary.style.highlight_max(axis=0, subset=['total_xt']), hide_index=True, use_container_width=True)
                st.plotly_chart(plot_action_type_comparison(summary), use_container_width=True)

            elif mode == "Spatial Analysis":
                st.header("Spatial Threat Distribution")
                
                st.markdown("""
                <div class="insight-box">
                <h4>Where is the Danger Coming From?</h4>
                The pitch is divided into a 12x8 grid. The <b>Heatmap</b> shows the origin of the most threatening actions.
                <br><br>
                <b>Vertical Corridors:</b>
                <ul>
                    <li><b>Left/Right:</b> High values here indicate a team that uses wingers and overlaps.</li>
                    <li><b>Center:</b> Indicates a team that plays through the '10' or looks for direct balls to the striker.</li>
                </ul>
                </div>
                """, unsafe_allow_html=True)

                corridor_xt, zone_xt = get_spatial_xt(filtered_actions)
                
                col1, col2 = st.columns([2, 1])
                with col1:
                    st.pyplot(plot_xt_heatmap(zone_xt))
                with col2:
                    st.plotly_chart(plot_corridor_comparison(corridor_xt), use_container_width=True)

            elif mode == "Top Actions":
                st.header("High-Impact Threat Actions")
                
                st.markdown("""
                <div class="insight-box">
                <h4>Momentum Shifters</h4>
                These are the single most progressive actions of the match. 
                <b>Arrows</b> show the start and end points of the ball movement. Longer arrows often represent switches of play or deep carries.
                <br><br>
                <b>Green:</b> Home Team | <b>Red:</b> Away Team (when viewing both).
                </div>
                """, unsafe_allow_html=True)

                top_n = st.slider("Number of actions to display", 5, 20, 10)
                top_actions = get_top_threat_actions(filtered_actions, limit=top_n)
                
                st.pyplot(plot_top_actions_pitch(top_actions))
                
                st.subheader("Action Details")
                st.table(top_actions[['player_name', 'team_name', 'action_type', 'xt_added']].style.format({'xt_added': '{:.4f}'}))

            elif mode == "Glossary":
                show_glossary()
        else:
            st.warning("Could not process xT for this match. SPADL conversion might have failed.")
    else:
        st.info("No matches found for this selection.")
else:
    st.error("Could not load competitions from StatsBomb Open Data.")
