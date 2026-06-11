import pandas as pd
import numpy as np

def generate_match_insights(xt_actions_df):
    """Generate concise, rule-based notes for a match."""
    if xt_actions_df.empty:
        return ["No xT data available for insights."]
    
    df = xt_actions_df.copy()
    insights = []
    
    # 1. Top Player Contribution
    player_xt = df.groupby('player_name')['xt_added'].sum()
    top_player = player_xt.idxmax()
    top_val = player_xt.max()
    insights.append(f"**Top Threat:** {top_player} led the match with {top_val:.2f} total xT added.")

    # 2. Corridor Analysis
    df['corridor'] = pd.cut(df['start_y'], bins=[0, 26.6, 53.3, 80], labels=['Left', 'Center', 'Right'])
    corridor_xt = df.groupby('corridor', observed=False)['xt_added'].sum()
    dominant_corridor = corridor_xt.idxmax()
    insights.append(f"**Primary Route:** Most danger was created through the {dominant_corridor} corridor.")

    # 3. Progression Mode (Pass vs Carry)
    type_xt = df.groupby('action_type')['xt_added'].sum()
    p_xt = type_xt.get('pass', 0)
    c_xt = type_xt.get('carry', 0)
    if p_xt > c_xt * 2:
        insights.append("**Progression Style:** Threat was heavily pass-dominant (high volume of ball movement).")
    elif c_xt > p_xt * 0.5:
        insights.append("**Progression Style:** Significant threat created via ball carrying and progressive runs.")

    # 4. Temporal Shifts
    df['half'] = np.where(df['time_seconds'] <= 2700, 1, 2)
    half_xt = df.groupby('half')['xt_added'].sum()
    if len(half_xt) == 2:
        diff = ((half_xt[2] / half_xt[1]) - 1) * 100
        trend = "increased" if diff > 0 else "decreased"
        insights.append(f"**Intensity:** Threat creation {trend} by {abs(diff):.1f}% in the second half.")

    # 5. Efficiency
    avg_xt = df['xt_added'].mean()
    insights.append(f"**Efficiency:** Average threat added per action was {avg_xt:.3f} xT.")

    return insights

def get_stalled_zones(xt_actions_df, threshold=-0.01):
    """Identify zones where actions resulted in negative xT (stalled progression)."""
    stalled = xt_actions_df[xt_actions_df['xt_added'] < threshold]
    if stalled.empty:
        return "No significant progression stalling detected."
    
    top_stalled_zone = stalled.groupby(['start_zone_x', 'start_zone_y']).size().idxmax()
    return f"**Stall Alert:** Progression repeatedly stalled in zone {top_stalled_zone} (back-passing or loss of territory)."
