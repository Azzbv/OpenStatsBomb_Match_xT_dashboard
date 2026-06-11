import streamlit as st

def get_glossary_data():
    """Return hardcoded glossary data (replacing DB)."""
    return [
        {
            'display_name': 'Expected Threat',
            'metric_name': 'xT',
            'short_definition': 'Probability of a goal being scored in the next N actions from a specific location.',
            'why_it_matters': 'Rewards players for moving the ball into more dangerous positions, even if they don\'t get an assist.',
            'calculation_method': 'Difference between start and end zone xT values (from a pre-trained grid).'
        },
        {
            'display_name': 'xT by Pass',
            'metric_name': 'xT_pass',
            'short_definition': 'xT accumulated specifically through successful passes.',
            'why_it_matters': 'Identifies playmakers and creative distributors.',
            'calculation_method': 'Sum of xT added for all actions of type "pass".'
        },
        {
            'display_name': 'xT by Carry',
            'metric_name': 'xT_carry',
            'short_definition': 'xT accumulated through successful ball carries.',
            'why_it_matters': 'Highlights vertical threats and progressive runners.',
            'calculation_method': 'Sum of xT added for all actions of type "carry".'
        },
        {
            'display_name': 'xT Flow',
            'metric_name': 'xT_flow',
            'short_definition': 'The progression of binned xT over match time.',
            'why_it_matters': 'Visualizes momentum and periods of sustained pressure.',
            'calculation_method': 'Aggregated xT in 15-minute intervals.'
        },
        {
            'display_name': 'Corridor Threat',
            'metric_name': 'corridor_threat',
            'short_definition': 'xT distribution across Left, Center, and Right channels.',
            'why_it_matters': 'Reveals a team\'s tactical bias (e.g., wing-heavy play).',
            'calculation_method': 'Sum of xT by start_y coordinates mapped to corridors.'
        }
    ]

def show_glossary():
    st.subheader("Metric Glossary")
    glossary = get_glossary_data()
    
    for item in glossary:
        with st.expander(f"{item['display_name']} ({item['metric_name']})"):
            st.write(f"**Definition:** {item['short_definition']}")
            st.write(f"**Why it matters:** {item['why_it_matters']}")
            st.write(f"**Calculation:** {item['calculation_method']}")
