"""
PropIQ Analyst v2.0 - ML ACTIVE
Dark theme, 3-column layout, Vault tracker, Daily Picks, EV/Kelly.
"""
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from propiq_logic import analyze_prop, ev_pct
from complete_apis.clients import get_todays_games_merged
from odds_clients.apify_client import (
    fetch_games_from_run,
    fetch_odds_like_from_run,
    get_apify_token_from_env,
)

# -----------------------------------------------------------------------------
# Constants
# -----------------------------------------------------------------------------
BG = "#0e1117"
CARD_BG = "#1a1d26"
ACCENT = "#00d4aa"
DAILY_EV_TARGET = 912
BANKROLL_DEFAULT = 47000
BOOKS = ["FanDuel", "Underdog", "DraftKings", "ESPN Bet"]
SPORTS = ["Basketball", "Baseball"]

BASKETBALL_PROPS = [
    "Points", "Rebounds", "Assists", "Points+Assists", "Points+Rebounds",
    "Rebounds+Assists", "Points+Rebounds+Assists (PRA)",
]
BASEBALL_PROPS = [
    "Strikeouts", "Hits+Runs+RBIs", "Hits", "Hitter Fantasy Points (Underdog)",
    "Pitching Fantasy Points (Underdog)", "Pitching Outs", "Total Bases",
]

# -----------------------------------------------------------------------------
# Cache: Daily Picks (mock)
# -----------------------------------------------------------------------------
@st.cache_data(ttl=900)
def get_daily_picks():
    return pd.DataFrame([
        {"Player": "Nikola Jokic", "Sport": "NBA", "Prop": "PRA", "Line": 42.5, "Book": "DraftKings", "Confidence": 89, "EV_pct": 9.4, "Direction": "OVER"},
        {"Player": "Gerrit Cole", "Sport": "MLB", "Prop": "Strikeouts", "Line": 8.0, "Book": "Underdog", "Confidence": 87, "EV_pct": 7.8, "Direction": "OVER"},
        {"Player": "RJ Davis", "Sport": "CBB", "Prop": "Points", "Line": 22.5, "Book": "FanDuel", "Confidence": 85, "EV_pct": 8.2, "Direction": "OVER"},
        {"Player": "Shai Gilgeous-Alexander", "Sport": "NBA", "Prop": "Points", "Line": 30.5, "Book": "FanDuel", "Confidence": 88, "EV_pct": 6.1, "Direction": "OVER"},
        {"Player": "Aaron Judge", "Sport": "MLB", "Prop": "Total Bases", "Line": 2.5, "Book": "DraftKings", "Confidence": 84, "EV_pct": 7.2, "Direction": "OVER"},
        {"Player": "Zach Edey", "Sport": "CBB", "Prop": "Rebounds", "Line": 12.5, "Book": "ESPN Bet", "Confidence": 86, "EV_pct": 8.0, "Direction": "OVER"},
        {"Player": "Luka Doncic", "Sport": "NBA", "Prop": "Points+Assists", "Line": 38.5, "Book": "Underdog", "Confidence": 91, "EV_pct": 10.2, "Direction": "OVER"},
        {"Player": "Shohei Ohtani", "Sport": "MLB", "Prop": "Hitter Fantasy Points (Underdog)", "Line": 22.5, "Book": "Underdog", "Confidence": 83, "EV_pct": 6.5, "Direction": "OVER"},
        {"Player": "Jayson Tatum", "Sport": "NBA", "Prop": "Points+Rebounds", "Line": 28.5, "Book": "DraftKings", "Confidence": 82, "EV_pct": 5.8, "Direction": "OVER"},
        {"Player": "Corbin Burnes", "Sport": "MLB", "Prop": "Pitching Outs", "Line": 17.5, "Book": "FanDuel", "Confidence": 85, "EV_pct": 7.0, "Direction": "OVER"},
    ])


@st.cache_data(ttl=900)
def get_apify_games(run_id: str, token: str | None):
    return fetch_games_from_run(run_id, token=token)


@st.cache_data(ttl=900)
def get_complete_apis_games(date_yyyymmdd: str | None = None):
    """Today's games from Complete APIs: ESPN (espn_service or direct) + NCAA (api-1)."""
    return get_todays_games_merged(
        use_espn=True,
        use_espn_service=True,
        use_ncaa=True,
        date_yyyymmdd=date_yyyymmdd,
    )


@st.cache_data(ttl=900)
def get_apify_odds_payloads(run_id: str, token: str | None):
    return fetch_odds_like_from_run(run_id, token=token)


def games_to_caption(games: list[dict]) -> str:
    if not games:
        return "Lakers @ Celtics  |  Duke vs UNC  |  Yankees @ Red Sox  |  Braves @ Mets"
    parts = []
    for g in games[:8]:
        short = g.get("shortName") or g.get("name") or ""
        if short:
            parts.append(short)
    return "  |  ".join(parts) if parts else "Today’s games loaded."


def _pick_key(d: dict, keys: list[str]):
    for k in keys:
        v = d.get(k)
        if v is not None:
            return v
    return None


def extract_book_lines(payloads: dict, player: str, prop_type: str, direction: str) -> pd.DataFrame | None:
    """
    Best-effort extractor for odds datasets.
    Expected row shapes vary by actor; we try common field names.
    Returns df with columns: Book, Line, Odds
    """
    if not payloads:
        return None

    rows = []
    player_l = (player or "").strip().lower()
    prop_l = (prop_type or "").strip().lower()
    dir_l = (direction or "").strip().lower()

    for _, items in payloads.items():
        if not isinstance(items, list):
            continue
        for it in items:
            if not isinstance(it, dict):
                continue

            p = _pick_key(it, ["player", "playerName", "athlete", "name"])
            market = _pick_key(it, ["prop", "market", "marketName", "stat", "statType", "betType"])
            ou = _pick_key(it, ["direction", "side", "overUnder", "ou", "pickType"])
            book = _pick_key(it, ["book", "sportsbook", "bookName", "site", "operator"])
            line = _pick_key(it, ["line", "propLine", "value", "points", "total"])
            odds = _pick_key(it, ["odds", "price", "americanOdds", "american", "oddsAmerican"])

            if not book or line is None or odds is None:
                continue

            if p and player_l and player_l not in str(p).lower():
                continue
            if market and prop_l and prop_l not in str(market).lower():
                continue
            if ou and dir_l and dir_l not in str(ou).lower():
                continue

            try:
                rows.append({"Book": str(book), "Line": float(line), "Odds": int(float(odds))})
            except Exception:
                continue

    if not rows:
        return None

    df = pd.DataFrame(rows)
    # Keep only our supported books if present, otherwise show all.
    if df["Book"].isin(BOOKS).any():
        df = df[df["Book"].isin(BOOKS)]
    # For each book, take the best (highest EV) later; here, just take first per book.
    df = df.sort_values(["Book"]).drop_duplicates(subset=["Book"], keep="first")
    return df[["Book", "Line", "Odds"]]


# -----------------------------------------------------------------------------
# Session state init
# -----------------------------------------------------------------------------
def init_state():
    if "vault" not in st.session_state:
        st.session_state.vault = pd.DataFrame(columns=[
            "Date", "Sport", "Player", "Prop", "Line", "Book", "Confidence", "Stake",
            "Result", "Payout", "Notes", "Prop_Type", "Direction", "Odds"
        ])
    if "bankroll" not in st.session_state:
        st.session_state.bankroll = BANKROLL_DEFAULT
    if "show_vault" not in st.session_state:
        st.session_state.show_vault = True
    if "ml_learner" not in st.session_state:
        from utils.ml_learner import PropIQLearner
        st.session_state.ml_learner = PropIQLearner()
    if "ml_importance" not in st.session_state:
        st.session_state.ml_importance = None


# -----------------------------------------------------------------------------
# CSS
# -----------------------------------------------------------------------------
def inject_css():
    st.markdown(f"""
    <style>
    .stApp {{ background: {BG}; }}
    [data-testid="stHeader"] {{ background: {BG}; }}
    [data-testid="stSidebar"] {{ background: {CARD_BG}; }}
    div[data-testid="stVerticalBlock"] > div {{ background: {CARD_BG}; border-radius: 8px; padding: 1rem; }}
    h1, h2, h3 {{ color: {ACCENT}; }}
    .stSlider label {{ color: #ccc; }}
    .metric-card {{ background: {CARD_BG}; border: 1px solid #2a2d36; border-radius: 8px; padding: 12px; margin: 4px 0; }}
    .conf-80-89 {{ color: #f0c14b; }}
    .conf-90 {{ color: {ACCENT}; }}
    .result-win {{ background: rgba(0, 212, 170, 0.2); color: {ACCENT}; }}
    .result-loss {{ background: rgba(255, 80, 80, 0.25); color: #ff6b6b; }}
    .daily-ev {{ font-size: 1.1rem; color: {ACCENT}; }}
    </style>
    """, unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# Vault helpers
# -----------------------------------------------------------------------------
def add_to_vault(row: dict):
    df = st.session_state.vault
    new = pd.DataFrame([row])
    st.session_state.vault = pd.concat([df, new], ignore_index=True)


def vault_metrics(vault: pd.DataFrame):
    if vault is None or len(vault) == 0:
        return 0, 0.0, 0.0, 0.0
    total_staked = vault["Stake"].fillna(0).sum()
    settled = vault[vault["Result"].isin(["Win", "Loss"])]
    if len(settled) == 0:
        return total_staked, 0.0, 0.0, 0.0
    wins = (settled["Result"] == "Win").sum()
    win_rate = wins / len(settled) * 100
    payouts = settled["Payout"].fillna(0)
    try:
        payouts = payouts.astype(float)
    except Exception:
        payouts = pd.Series([0.0] * len(settled))
    net_pl = payouts.sum()
    roi = (net_pl / total_staked * 100) if total_staked else 0
    return total_staked, win_rate, net_pl, roi


def cumulative_pnl_series(vault: pd.DataFrame):
    if vault is None or len(vault) == 0:
        return pd.Series(dtype=float)
    v = vault.copy()
    v["PayoutNum"] = pd.to_numeric(v["Payout"], errors="coerce").fillna(0)
    v = v.sort_values("Date")
    return v["PayoutNum"].cumsum()


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    st.set_page_config(page_title="PropIQ Analyst", layout="wide", initial_sidebar_state="collapsed")
    init_state()
    inject_css()

    # Sidebar
    with st.sidebar:
        st.title("⚙️ PropIQ")
        st.session_state.show_vault = st.checkbox("💰 Show Vault", value=st.session_state.show_vault)
        st.session_state.bankroll = st.number_input("Bankroll ($)", min_value=1000, value=int(st.session_state.bankroll), step=1000)
        apify_run_id = st.text_input("Apify run id (optional)", value=st.session_state.get("apify_run_id", "Qx1OX4kX9QqT3YtAj"))
        st.session_state.apify_run_id = apify_run_id.strip()
        apify_token = st.text_input("Apify token (optional)", value="", type="password")
        if not apify_token:
            apify_token = st.secrets.get("APIFY_TOKEN", None) if hasattr(st, "secrets") else None
        if not apify_token:
            apify_token = get_apify_token_from_env()
        st.session_state.apify_token_present = bool(apify_token)
        if st.button("🔄 Refresh data"):
            st.cache_data.clear()
            st.rerun()

    # Header
    today = datetime.now().strftime("%Y-%m-%d")
    st.title("⚡ PropIQ Analyst")
    st.caption(f"{today}  |  Daily EV Target: ${DAILY_EV_TARGET:,}")

    # Prop type options by sport
    sport = st.radio("Sport", SPORTS, horizontal=True, key="sport_radio")
    prop_options = BASKETBALL_PROPS if sport == "Basketball" else BASEBALL_PROPS

    # Three columns
    col_left, col_mid, col_right = st.columns([2, 1.5, 1])

    with col_left:
        st.subheader("Prop Input")
        player = st.text_input("Player")
        prop_type = st.selectbox("Prop Type", prop_options)
        direction = st.segmented_control("Direction", options=["OVER", "UNDER"], default="OVER")
        line = st.number_input("Line", min_value=0.0, value=20.5, step=0.5)
        book = st.selectbox("Book", BOOKS)
        odds = st.number_input("Odds (American)", value=-110, step=5)
        confidence = st.slider(
            "Confidence %",
            50,
            100,
            value=st.session_state.get("conf_slider", 75),
            step=5,
            key="conf_slider",
        )
        stake = st.selectbox("Stake ($)", list(range(25, 525, 25)), index=2)
        reasoning = st.text_area("Favorable Reasoning", max_chars=300, height=80, key="reasoning_ta")

        if st.button("Get DeepSeek confidence"):
            if not player or not prop_type:
                st.warning("Enter Player and Prop Type first.")
            else:
                try:
                    from integrations.deepseek_client import get_deepseek_key, deepseek_prop_prediction
                    if not get_deepseek_key():
                        st.warning("Set DEEPSEEK_API_KEY in env or .streamlit/secrets.toml")
                    else:
                        matchup_data = (reasoning or "").strip() or f"Sport: {sport}, Book: {book}, Direction: {direction}"
                        with st.spinner("DeepSeek analyzing prop..."):
                            pct = deepseek_prop_prediction(
                                player=player,
                                prop=f"{prop_type} {direction}",
                                line=line,
                                matchup_data=matchup_data,
                            )
                        st.session_state["conf_slider"] = pct
                        st.success(f"DeepSeek confidence: **{pct}%**")
                        st.rerun()
                except Exception as e:
                    st.warning(f"DeepSeek error: {e}")

        if st.button("Suggest with DeepSeek"):
            if not player or not prop_type:
                st.warning("Enter Player and Prop Type first.")
            else:
                try:
                    from integrations.deepseek_client import get_deepseek_key, suggest_prop_reasoning
                    if not get_deepseek_key():
                        st.warning("Set DEEPSEEK_API_KEY in env or .streamlit/secrets.toml")
                    else:
                        with st.spinner("Asking DeepSeek..."):
                            suggestion = suggest_prop_reasoning(
                                player=player, sport=sport, prop_type=prop_type, line=line,
                                direction=direction, book=book, max_chars=300,
                            )
                        st.session_state["reasoning_ta"] = suggestion
                        st.rerun()
                except Exception as e:
                    st.warning(f"DeepSeek error: {e}")

        analyze_clicked = st.button("Analyze Prop")
        if analyze_clicked and player:
            res = analyze_prop(confidence, line, float(stake), int(odds), st.session_state.bankroll)
            ml_override = None
            learner = st.session_state.ml_learner
            if learner.model is not None:
                ml_override = learner.predict_new_prop({
                    "Confidence": confidence, "Line": line, "Stake": stake,
                    "Sport": sport, "Book": book, "Prop_Type": prop_type,
                })
            st.success(f"**EV%:** {res['ev_pct']}%  |  **Kelly stake:** ${res['kelly_stake']:.2f}")
            if ml_override is not None:
                st.info(f"ML Override: **{ml_override}%** (learned from your vault)")
            st.session_state["last_analysis"] = res
            st.session_state["last_prop_payload"] = {
                "Date": today,
                "Sport": sport,
                "Player": player,
                "Prop": prop_type,
                "Line": line,
                "Book": book,
                "Confidence": confidence,
                "Stake": stake,
                "Result": "Pending",
                "Payout": None,
                "Notes": reasoning or "",
                "Prop_Type": prop_type,
                "Direction": direction,
                "Odds": int(odds),
            }

        if st.session_state.get("last_prop_payload") and st.session_state["last_prop_payload"].get("Player") == player:
            if st.button("➕ Add analyzed to Vault"):
                add_to_vault(st.session_state["last_prop_payload"])
                st.success("Added analyzed prop to Vault.")

        with st.expander("Best book / line (value)"):
            base_df = pd.DataFrame(
                {
                    "Book": BOOKS,
                    "Line": [line] * len(BOOKS),
                    "Odds": [-110] * len(BOOKS),
                }
            )
            table_key = f"lines_{sport}_{prop_type}_{player}".replace(" ", "_")[:200]
            if table_key not in st.session_state:
                st.session_state[table_key] = base_df

            if st.button("Auto-fill lines from Apify (if available)"):
                if not st.session_state.get("apify_run_id"):
                    st.warning("Set an Apify run id in the sidebar first.")
                else:
                    try:
                        payloads = get_apify_odds_payloads(st.session_state.apify_run_id, apify_token)
                        extracted = extract_book_lines(payloads, player=player, prop_type=prop_type, direction=direction)
                        if extracted is None or len(extracted) == 0:
                            st.warning("No odds/props datasets found on this run output (it may be games-only).")
                        else:
                            merged = base_df.merge(extracted, on="Book", how="left", suffixes=("", "_new"))
                            merged["Line"] = merged["Line_new"].fillna(merged["Line"])
                            merged["Odds"] = merged["Odds_new"].fillna(merged["Odds"])
                            merged = merged[["Book", "Line", "Odds"]]
                            st.session_state[table_key] = merged
                            st.success("Loaded lines from Apify.")
                            st.rerun()
                    except Exception as e:
                        st.warning(f"Could not load odds from Apify: {e}")
            edited = st.data_editor(
                st.session_state[table_key],
                key=f"editor_{table_key}",
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Book": st.column_config.TextColumn(disabled=True),
                    "Line": st.column_config.NumberColumn(step=0.5),
                    "Odds": st.column_config.NumberColumn(step=5),
                },
            )
            st.session_state[table_key] = edited

            probs = float(confidence)
            tmp = edited.copy()
            tmp["EV%"] = tmp["Odds"].apply(lambda o: round(ev_pct(probs, int(o)), 2))
            tmp["Best Line?"] = tmp["Line"].apply(
                lambda x: "✅" if (direction == "OVER" and x == tmp["Line"].min()) or (direction == "UNDER" and x == tmp["Line"].max()) else ""
            )
            best_ev_row = tmp.sort_values("EV%", ascending=False).iloc[0]
            st.markdown(
                f"**Most valuable right now:** {best_ev_row['Book']} | {direction} | line **{best_ev_row['Line']}** | odds **{int(best_ev_row['Odds'])}** | EV **{best_ev_row['EV%']}%**"
            )
            st.dataframe(tmp[["Book", "Line", "Odds", "EV%", "Best Line?"]], use_container_width=True, hide_index=True)

    with col_mid:
        st.subheader("⚡ Daily Picks (80%+ Confidence)")
        games_caption = None
        if st.session_state.get("apify_run_id") and apify_token:
            try:
                games = get_apify_games(st.session_state.apify_run_id, apify_token)
                games_caption = games_to_caption(games)
            except Exception:
                games_caption = None
        if not games_caption:
            try:
                merged = get_complete_apis_games(datetime.now().strftime("%Y%m%d"))
                games_caption = merged.get("caption") or games_to_caption([])
                if merged.get("sources"):
                    games_caption += f"  — via {', '.join(merged['sources'])}"
            except Exception:
                games_caption = games_to_caption([])
        st.caption(games_caption)
        picks = get_daily_picks()
        for i, r in picks.iterrows():
            conf_class = "conf-90" if r["Confidence"] >= 90 else "conf-80-89"
            st.markdown(f"**{r['Player']}** | {r['Sport']} | {r['Prop']} {r['Line']} | {r['Book']} | <span class='{conf_class}'>{r['Confidence']}%</span> | {r['EV_pct']}% {r['Direction']}", unsafe_allow_html=True)
            if st.button("➕", key=f"add_pick_{i}"):
                add_to_vault({
                    "Date": today, "Sport": r["Sport"], "Player": r["Player"], "Prop": r["Prop"], "Line": r["Line"],
                    "Book": r["Book"], "Confidence": int(r["Confidence"]), "Stake": 100,
                    "Result": "Pending", "Payout": None, "Notes": "", "Prop_Type": r["Prop"], "Direction": r.get("Direction", "OVER"), "Odds": -110,
                })
                st.rerun()

    with col_right:
        if st.session_state.show_vault:
            st.subheader("💰 Vault")
            vault = st.session_state.vault
            if vault is None or len(vault) == 0:
                st.info("No bets in vault. Add from Prop Input or Daily Picks.")
            else:
                # Summary table with color coding
                display_cols = ["Date", "Sport", "Player", "Prop", "Line", "Book", "Confidence", "Stake", "Result", "Payout", "Notes"]
                show_df = vault[[c for c in display_cols if c in vault.columns]].copy()
                show_df["Payout"] = show_df["Payout"].astype(str).replace("nan", "—")
                st.dataframe(show_df, use_container_width=True, hide_index=True)
                st.caption("Edit rows below.")
                # Editable table via session_state and form/inputs
                for idx in range(len(vault)):
                    with st.expander(f"{vault.iloc[idx]['Player']} — {vault.iloc[idx]['Prop']} {vault.iloc[idx]['Line']}"):
                        res_options = ["Pending", "Win", "Loss", "Push"]
                        current = vault.iloc[idx].get("Result", "Pending")
                        new_result = st.selectbox("Result", res_options, index=res_options.index(current) if current in res_options else 0, key=f"res_{idx}")
                        new_payout = st.text_input("Payout", value=str(vault.iloc[idx].get("Payout") or ""), key=f"pay_{idx}")
                        new_notes = st.text_area("Notes", value=str(vault.iloc[idx].get("Notes") or ""), max_chars=300, key=f"notes_{idx}")
                        if st.button("Update", key=f"upd_{idx}"):
                            vault.at[idx, "Result"] = new_result
                            vault.at[idx, "Payout"] = new_payout if new_payout else None
                            vault.at[idx, "Notes"] = new_notes
                            st.session_state.vault = vault
                            st.rerun()

                total_staked, win_rate, net_pl, roi = vault_metrics(vault)
                st.metric("Total Staked", f"${total_staked:,.0f}")
                st.metric("Win Rate", f"{win_rate:.1f}%")
                st.metric("Net P&L", f"${net_pl:,.2f}")
                st.metric("ROI %", f"{roi:.1f}%")

                # Train ML from vault
                if len(vault) >= 5 and vault["Result"].isin(["Win", "Loss"]).any():
                    if st.button("Train ML from Vault"):
                        importance = st.session_state.ml_learner.learn_from_vault(vault)
                        if importance is not None:
                            st.session_state.ml_importance = importance
                            st.success("Model trained. Top predictor: " + str(importance.iloc[0]["feature"]))
                    if st.session_state.ml_importance is not None:
                        st.dataframe(st.session_state.ml_importance, use_container_width=True, hide_index=True)

                # Export
                csv = vault.to_csv(index=False)
                st.download_button("💾 Save Vault CSV", csv, file_name=f"propiq_vault_{today}.csv", mime="text/csv")

    # Footer: Cumulative P&L chart
    st.subheader("Performance")
    vault = st.session_state.vault
    cum = cumulative_pnl_series(vault)
    if len(cum) > 0:
        plot_df = pd.DataFrame({"Bet #": range(1, len(cum) + 1), "Cumulative P&L": cum})
        fig = px.line(plot_df, x="Bet #", y="Cumulative P&L", color_discrete_sequence=[ACCENT])
        fig.update_layout(
            template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=CARD_BG,
            margin=dict(l=40, r=40, t=40, b=40), height=280,
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.caption("Add and settle bets to see cumulative P&L.")


if __name__ == "__main__":
    main()
