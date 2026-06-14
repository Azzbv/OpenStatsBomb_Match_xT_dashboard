import streamlit as st
from statsbombpy import sb
import pandas as pd

# cache_data (not cache_resource): each consumer gets its own copy of the data.

@st.cache_data(show_spinner=False)
def load_competitions():
    try:
        return sb.competitions()
    except Exception as exc:
        st.error(f"Failed to load competitions from StatsBomb: {exc}")
        return pd.DataFrame()

@st.cache_data(show_spinner=False)
def load_matches(competition_id, season_id):
    try:
        return sb.matches(competition_id=competition_id, season_id=season_id)
    except Exception as exc:
        st.error(f"Failed to load matches from StatsBomb: {exc}")
        return pd.DataFrame()

@st.cache_data(show_spinner=False)
def load_events(match_id):
    try:
        events_dict = sb.events(match_id=match_id, fmt='dict')
        return list(events_dict.values())
    except Exception as exc:
        st.error(f"Failed to load events from StatsBomb: {exc}")
        return []

@st.cache_data(show_spinner=False)
def load_lineups(match_id):
    try:
        return sb.lineups(match_id=match_id)
    except Exception as exc:
        st.error(f"Failed to load lineups from StatsBomb: {exc}")
        return {}
