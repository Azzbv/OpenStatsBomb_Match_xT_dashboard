import streamlit as st
from statsbombpy import sb
import pandas as pd

@st.cache_resource
def load_competitions():
    return sb.competitions()

@st.cache_resource
def load_matches(competition_id, season_id):
    return sb.matches(competition_id=competition_id, season_id=season_id)

@st.cache_resource
def load_events(match_id):
    events_dict = sb.events(match_id=match_id, fmt='dict')
    return list(events_dict.values())

@st.cache_resource
def load_lineups(match_id):
    return sb.lineups(match_id=match_id)

@st.cache_resource
def load_three_sixty(match_id):
    try:
        return sb.frames(match_id=match_id)
    except Exception:
        return pd.DataFrame()
