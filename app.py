import src.compat  # noqa: F401  -- pandera shim; must run before socceraction imports

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from src.loaders import load_competitions, load_matches, load_events, load_lineups
from src.processing import process_match_actions, get_player_match_stats
from src.metrics import (
    get_player_xt_summary, get_team_xt_by_match, 
    get_spatial_xt, get_temporal_xt, get_top_threat_actions
)
from src.visuals import (
    plot_xt_heatmap, plot_corridor_comparison,
    plot_xt_flow, plot_action_type_comparison, plot_top_actions_pitch,
    COLOR_HOME, COLOR_AWAY, _style_plotly
)
from src.style import apply_custom_style, render_match_header, format_insight
from src.glossary import show_glossary

st.set_page_config(page_title="xT Explorer | StatsBomb Open Data", layout="wide", page_icon="⚽")

apply_custom_style()


def render_insight_card(title, body):
    """Render a styled insight chip with a bold title and escaped body HTML."""
    st.markdown(format_insight(f"**{title}** {body}"), unsafe_allow_html=True)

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
                render_match_header(
                    match_info['home_team'], match_info['away_team'],
                    f"{match_info['match_date']} · {selected_match_name}"
                )

                render_insight_card(
                    "What is Expected Threat (xT)?",
                    "A possession-value metric. The pitch is split into a grid with a "
                    "scoring probability per cell; moving the ball to a more dangerous "
                    "cell adds xT, moving it back subtracts. Positive xT means progression "
                    "into danger; negative xT (often safe recycling) lowers the immediate "
                    f"scoring chance. This match saw {filtered_actions['xt_added'].sum():.2f} xT added in total."
                )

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
                
                st.markdown("#### xT Flow Over Time")
                st.markdown("Cumulative threat created in 15-minute intervals. Spikes mark periods of heavy pressure or successful counter-attacks.")
                _, segment_xt = get_temporal_xt(filtered_actions)
                st.plotly_chart(plot_xt_flow(segment_xt), use_container_width=True)

            elif mode == "Team Threat Profiles":
                st.header("Team Threat Profiling")

                render_insight_card(
                    "Efficiency vs. Volume",
                    "Action Efficiency (Avg xT) measures the risk/reward of a typical action — "
                    "a high pass average means a team looks for line-breaking balls. Total Threat "
                    "Volume measures cumulative impact. High carry efficiency with low pass "
                    "efficiency points to individual dribbling over collective passing."
                )

                team_xt = get_team_xt_by_match(filtered_actions)
                st.markdown("#### Match Summary")
                st.dataframe(team_xt, hide_index=True, use_container_width=True)

                st.divider()
                team_colors = [COLOR_HOME, COLOR_AWAY]
                col1, col2 = st.columns([2.2, 1], gap="large")

                with col1:
                    st.markdown("#### Action Efficiency (Avg xT)")
                    avg_eff = filtered_actions.groupby(['team_name', 'action_type'])['xt_added'].mean().reset_index()
                    fig_avg = px.bar(avg_eff, x='action_type', y='xt_added', color='team_name',
                                   barmode='group',
                                   labels={'xt_added': 'Avg xT', 'action_type': 'Action'},
                                   color_discrete_sequence=team_colors)
                    fig_avg = _style_plotly(fig_avg, height=260)
                    fig_avg.update_layout(legend_title_text='')
                    st.plotly_chart(fig_avg, use_container_width=True)

                with col2:
                    st.markdown("#### Total Threat Volume")
                    sum_eff = filtered_actions.groupby(['team_name', 'action_type'])['xt_added'].sum().reset_index()
                    fig_sum = px.bar(sum_eff, x='action_type', y='xt_added', color='team_name',
                                   barmode='group',
                                   labels={'xt_added': 'Total xT', 'action_type': 'Action'},
                                   color_discrete_sequence=team_colors)
                    fig_sum = _style_plotly(fig_sum, height=260)
                    fig_sum.update_layout(legend_title_text='')
                    st.plotly_chart(fig_sum, use_container_width=True)

            elif mode == "Player Contributions":
                st.header("Player-Level xT Contribution")

                render_insight_card(
                    "The Unsung Heroes of Attack",
                    "Goals and assists miss the 2–3 passes before the shot — xT captures them. "
                    "Total xT is the cumulative value of all actions; Avg xT is how dangerous "
                    "the player's typical action is, with high values flagging vertical, "
                    "progressive players."
                )

                summary = get_player_xt_summary(filtered_actions, player_stats)
                col1, col2 = st.columns([2.2, 1], gap="large")
                with col1:
                    st.markdown("#### Pass xT vs Carry xT")
                    st.plotly_chart(plot_action_type_comparison(summary), use_container_width=True)
                with col2:
                    st.markdown("#### Player Summary")
                    st.dataframe(summary, hide_index=True, use_container_width=True)

            elif mode == "Spatial Analysis":
                st.header("Spatial Threat Distribution")

                render_insight_card(
                    "Where is the Danger Coming From?",
                    "The pitch is split into a 12×8 grid; the heatmap shows where the most "
                    "threatening actions originate. Across vertical corridors, high left/right "
                    "values indicate wingers and overlaps, while a strong centre points to play "
                    "through the 10 or direct balls to the striker."
                )

                corridor_xt, zone_xt = get_spatial_xt(filtered_actions)

                col1, col2 = st.columns([2.2, 1], gap="large")
                with col1:
                    st.markdown("#### Threat Origin Heatmap")
                    st.pyplot(plot_xt_heatmap(zone_xt))
                with col2:
                    st.markdown("#### xT by Corridor")
                    st.plotly_chart(plot_corridor_comparison(corridor_xt), use_container_width=True)

            elif mode == "Top Actions":
                st.header("High-Impact Threat Actions")

                render_insight_card(
                    "Momentum Shifters",
                    "The single most progressive actions of the match. Arrows show the start "
                    "and end of the ball movement — longer arrows often mark switches of play "
                    "or deep carries. Blue is the home team, slate the away team."
                )

                top_n = st.slider("Number of actions to display", 5, 20, 10)
                top_actions = get_top_threat_actions(filtered_actions, limit=top_n)

                col1, col2 = st.columns([2.2, 1], gap="large")
                with col1:
                    st.markdown("#### Threat Actions")
                    st.pyplot(plot_top_actions_pitch(top_actions))
                with col2:
                    st.markdown("#### Action Details")
                    st.table(top_actions[['player_name', 'team_name', 'action_type', 'xt_added']].style.format({'xt_added': '{:.4f}'}))

            elif mode == "Glossary":
                show_glossary()
        else:
            st.warning("Could not process xT for this match. SPADL conversion might have failed.")
    else:
        st.info("No matches found for this selection.")
else:
    st.error("Could not load competitions from StatsBomb Open Data.")
