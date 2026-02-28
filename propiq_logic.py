"""
PropIQ Analyst - EV, Kelly, outlier logic.
Standalone so Streamlit runs without full propiq backend path.
Optional: use propiq PropIQEngine when available for full audit.
"""
import math
from typing import Optional, Tuple


# American odds to implied probability
def implied_prob(odds: int) -> float:
    if odds < 0:
        return abs(odds) / (abs(odds) + 100)
    return 100 / (odds + 100)


def ev_pct(model_prob_pct: float, odds: int) -> float:
    """EV% = Model Prob - Book Implied (as percentage)."""
    model_prob = model_prob_pct / 100.0
    book = implied_prob(odds)
    return (model_prob - book) * 100


def kelly_fraction(prob_win: float, odds: int, fraction: float = 0.5, cap: float = 0.05) -> float:
    """Fractional Kelly. prob_win 0-1, returns fraction of bankroll."""
    if prob_win <= 0 or prob_win >= 1:
        return 0.0
    if odds > 0:
        b = odds / 100.0
    else:
        b = 100.0 / abs(odds)
    q = 1.0 - prob_win
    full_kelly = (b * prob_win - q) / b
    fractional = full_kelly * fraction
    return max(0.0, min(cap, fractional))


def kelly_stake_dollars(bankroll: float, prob_win_pct: float, odds: int, fraction: float = 0.5) -> float:
    """Recommended stake in dollars (half-Kelly, cap 5%)."""
    prob = prob_win_pct / 100.0
    frac = kelly_fraction(prob, odds, fraction=fraction, cap=0.05)
    return round(bankroll * frac, 2)


def outlier_z_score(value: float, mean: float, std: float) -> float:
    """Z-score; >2 is outlier."""
    if std is None or std <= 0:
        return 0.0
    return (value - mean) / std


def is_outlier(value: float, mean: float, std: float, threshold: float = 2.0) -> bool:
    return abs(outlier_z_score(value, mean, std)) > threshold


def analyze_prop(
    confidence_pct: float,
    line: float,
    stake: float,
    odds: int = -110,
    bankroll: float = 47000.0,
) -> dict:
    """Returns EV%, Kelly stake, and recommendation."""
    ev = ev_pct(confidence_pct, odds)
    prob = confidence_pct / 100.0
    kelly_frac = kelly_fraction(prob, odds, fraction=0.5, cap=0.05)
    kelly_dollars = round(bankroll * kelly_frac, 2)
    return {
        "ev_pct": round(ev, 2),
        "kelly_stake": kelly_dollars,
        "kelly_fraction": round(kelly_frac * 100, 2),
        "implied_prob": round(implied_prob(odds) * 100, 1),
    }
