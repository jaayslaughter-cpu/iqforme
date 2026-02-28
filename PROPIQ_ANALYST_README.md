# PropIQ Analyst v2.0

Dark-mode Streamlit app for prop analysis, daily picks, and vault tracking with ML learning from your results.

## Run

```bash
cd "c:\Users\jayja\OneDrive\Desktop\sport betting app"
pip install -r requirements_propiq.txt
streamlit run propiq_analyst.py
```

## Complete APIs (additional data)

The app uses the **Complete APIs** layer for today’s games when Apify is not used or as fallback:

- **ESPN Site API** — NBA, CBB, MLB scoreboards (direct `site.api.espn.com`).
- **espn_service** (optional) — If `ESPN_SERVICE_URL` is set (e.g. `http://localhost:8000`), scoreboard requests go through your FastAPI proxy (same data, with caching/control).
- **NCAA API** (api-1.json) — `ncaa-api.henrygd.me` for basketball-men and baseball scoreboards.

Set `ESPN_SERVICE_URL` only if you run `espn_service` (e.g. `uvicorn espn_service.main:app`).

## DeepSeek integration (optional)

- **Get DeepSeek confidence**: In Prop Input, click to get a 50–100% probability from DeepSeek (player + prop + line + matchup). The confidence slider is set to that value. Use "Favorable Reasoning" (or matchup text) as context.
- **Suggest with DeepSeek**: Same panel — get a short "Favorable Reasoning" suggestion for the current prop.
- **Key**: Do not paste API keys in chat or code. Use one of:
  - Environment: `DEEPSEEK_API_KEY=sk-...`
  - Streamlit secrets: `.streamlit/secrets.toml` → `DEEPSEEK_API_KEY = "sk-..."`
- If the key is missing, the button shows a warning. API: OpenAI-compatible `https://api.deepseek.com/v1/chat/completions`.

## Apify integration (games + odds)

- **Sidebar**: set **Apify run id** (defaults to `Qx1OX4kX9QqT3YtAj`).
- **Token**: do **not** paste tokens into code. Use one of:
  - Environment variable: `APIFY_TOKEN`
  - Streamlit secrets: create `.streamlit/secrets.toml`:

```toml
APIFY_TOKEN="YOUR_TOKEN_HERE"
```

Notes:
- The run you shared currently exposes a **games dataset** (schedule). Odds/props will auto-fill only if the actor run output includes datasets like `odds`, `props`, `playerProps`, or `lines`.

## Features

- **Prop Input**: Sport (Basketball/Baseball), Player, Prop Type, Line, Book, Confidence (50–100%), Stake ($25–500), Favorable Reasoning (300 chars).
- **Analyze Prop**: EV% and Kelly stake; ML override % when model is trained from vault.
- **Add to Vault**: Save props to session-state vault.
- **Daily Picks**: Cached mock picks (80%+ confidence) with “➕” to add to vault.
- **Vault**: Toggle in sidebar. Table: Date | Sport | Player | Prop | Line | Book | Confidence | Stake | Result | Payout | Notes. Editable Result (Win/Loss/Push/Pending), Payout, Notes. Metrics: Total Staked, Win Rate, Net P&L, ROI%. Train ML from vault (5+ settled bets). Export CSV.
- **Performance**: Cumulative P&L line chart (Plotly).

## Layout

- **Left (2x)**: Prop Input + Favorable Reasoning.
- **Middle (1.5x)**: Daily Picks (80%+ Confidence) + Today’s Games.
- **Right (1x)**: Vault (toggle, table, metrics, ML train, export).

## Theme

- Background `#0e1117`, cards `#1a1d26`, accent `#00d4aa`.
- Confidence 80–89%: yellow; 90%+: green. Win: green tint; Loss: red tint.

## Files

- `propiq_analyst.py` – main Streamlit app
- `propiq_logic.py` – EV%, Kelly, analyze_prop
- `utils/ml_learner.py` – PropIQLearner (Random Forest from vault)
- `requirements_propiq.txt` – streamlit, pandas, plotly, scikit-learn
