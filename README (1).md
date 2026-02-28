# PropIQ Analytics v5.4 — Syndicate Betting Engine

A professional-grade player prop analysis system built on stochastic simulation, spatial heatmap analysis, and automated settlement.

---

## Project Overview

PropIQ v5.4 is a multi-gate decision engine for NBA and NCAA basketball player props. It replaces gut-feel and "hot streak" chasing with a structured 5-gate pipeline that filters out unauditable situations and produces calibrated confidence scores.

**Core Philosophy:** Distribution-first, not projection-first. Every prop runs through a Monte Carlo simulation and three spatial/statistical filters before a recommendation is issued.

---

## File Structure

```
propiq/
├── backend/
│   ├── probability_calibration.py   # Isotonic regression calibrator
│   ├── walk_forward_runner.py       # Time-respecting backtest engine
│   ├── minutes_rate_model.py        # stat = minutes × rate decomposition
│   ├── syndicate_engine.py          # 3-gate engine (Vacuum, Regression, Contrast)
│   ├── market_auditor.py            # The Odds API market integrity monitor
│   ├── march_madness_monitor.py     # NCAAB line movement steam detector
│   ├── automated_auditor.py         # ESPN box score settlement engine
│   ├── syndicate_audit_v54.py       # Monte Carlo stochastic simulator
│   ├── deny_list.py                 # Tanking / foul trouble / contract filter
│   ├── main.py                      # Master orchestrator (PropIQEngine class)
│   └── requirements.txt             # Python dependencies
├── frontend/
│   ├── Terminal.jsx                 # React bet staging UI
│   └── supabaseClient.js            # Supabase connection
├── database/
│   └── schema.sql                   # Supabase table definitions
└── README.md
```

---

## Setup Instructions

### 1. Python Backend

**Install dependencies:**
```bash
cd backend
pip install -r requirements.txt
```

**Environment variables** — create a `.env` file in `backend/`:
```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
ODDS_API_KEY=your-odds-api-key
SGO_API_KEY=your-sportsgameodds-key
```

**Run the engine:**
```bash
python main.py
```

**Run individual modules:**
```bash
python syndicate_audit_v54.py     # Test the stochastic simulator
python deny_list.py               # Test deny list gates
python syndicate_engine.py        # Full engine demo
```

### 2. Environment Variables Summary

| Variable | Source | Purpose |
|---|---|---|
| `SUPABASE_URL` | Supabase Dashboard → Settings → API | Database connection |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase Dashboard → Settings → API | Write access for auditor |
| `ODDS_API_KEY` | https://the-odds-api.com/ | Market price auditing |
| `SGO_API_KEY` | https://sportsgameodds.com/pricing | March Madness line monitoring |

---

## Engine Pipeline (5 Gates)

Every prop runs through this sequence:

```
PLAYER PROP INPUT
     │
     ▼
Gate 0: DENY LIST
  - Ethical Tanking check (SAC/WAS/UTA veterans)
  - Foul trouble check (>5.5 fouls/36 min)
  - Two-way / 10-day contract check
     │ (if denied → STOP)
     ▼
Gate 1: STOCHASTIC SIMULATION (syndicate_audit_v54)
  - 10,000 Monte Carlo iterations
  - Minutes variance: random.gauss(avg_min, std)
  - Rate variance: random.gauss(rate, rate × 0.15)
  - Returns: win_probability %
     │
     ▼
Gate 2: REGRESSION FILTER (apply_regression_filter)
  - Compares last 3 games vs season average
  - If >25% above baseline → apply regression penalty
  - Prevents chasing hot streaks (Coby White trap)
     │
     ▼
Gate 3: DEFENSIVE CONTRAST (calculate_nba_defensive_contrast)
  - Compares player hot zones vs opponent cold zones
  - 5 zones: Rim, Short_Mid, Long_Mid, Corner_3, ATB_3
  - High friction → 0.88x projection
  - Low friction → 1.12x projection
     │
     ▼
Gate 4: FINAL CONFIDENCE SCORE
  - Combines all gates into 0-100 score
  - ≥75% → SMASH | 62-74% → LEAN | <62% → FADE
  - Calculates Expected Value vs implied odds probability
     │
     ▼
OUTPUT: {confidence_score, recommendation, EV, projection}
```

---

## React Frontend Setup

**Install dependencies:**
```bash
npm install @supabase/supabase-js
```

**Environment variables** — create a `.env` in your React root:
```env
REACT_APP_SUPABASE_URL=https://your-project.supabase.co
REACT_APP_SUPABASE_ANON_KEY=your-anon-key
```

**Terminal.jsx features:**
- Stage up to 2 bets at a time (Syndicate protocol)
- Enter PLAYER, LINE, BET AMOUNT ($), TO WIN ($)
- Select prop type (POINTS, PRA, combos, etc.)
- Calls `/api/audit` backend for real confidence score
- Falls back to basic estimate if backend is offline
- Sends batch to Supabase `props_table` on "EXECUTE"

**Connect the backend API** — run FastAPI server:
```bash
# Create api.py wrapping main.py as FastAPI routes
uvicorn api:app --port 8000 --reload
```
Then proxy `/api` in your React dev server to `http://localhost:8000`.

---

## Database Setup

1. Open your Supabase project
2. Go to **SQL Editor**
3. Paste the contents of `database/schema.sql`
4. Click **Run**

This creates three tables:
- `props_table` — stores all staged/pending/settled bets
- `results_table` — stores settlement results from ESPN box scores
- `backtest_logs` — stores calibration and backtest history

---

## Automated Auditor Setup (Cron)

The `automated_auditor.py` runs every night at 3 AM to settle bets:

```bash
# Add to crontab:
crontab -e

# Run at 3:00 AM daily:
0 3 * * * cd /path/to/propiq/backend && python3 automated_auditor.py >> /var/log/propiq_auditor.log 2>&1
```

**What it does:**
1. Fetches all PENDING bets from Supabase
2. Pulls ESPN box scores for the game date
3. Fuzzy-matches team name to find the right game
4. Extracts actual player stats (handles combo props)
5. Updates status to WIN/LOSS
6. Logs to `results_table`

---

## March Madness Monitor

Run continuously (or on a schedule) to detect sharp line movements:

```bash
python3 march_madness_monitor.py           # continuous monitor
python3 march_madness_monitor.py --once    # single scan
```

Alerts when NCAAB spreads move 5+ points — signals sharp money.

---

## API Inventory

| # | API | Used In | Purpose |
|---|---|---|---|
| 1 | The Odds API | market_auditor.py | Player prop market prices |
| 2 | SportsGameOdds V2 | march_madness_monitor.py | NCAAB/NBA line monitoring |
| 3 | ESPN Scoreboard (NBA) | automated_auditor.py | Game results & box scores |
| 4 | ESPN Scoreboard (NCAAM) | automated_auditor.py | College box scores |
| 5 | ESPN Game Summary | automated_auditor.py | Player-level stats extraction |
| 6 | Supabase REST | automated_auditor.py | Database reads/writes |
| 7 | Supabase JS Client | Terminal.jsx | Frontend database access |
| 8 | CollegeBasketballData Exporter | (manual trigger) | CBB master data sync |
| 9 | SofaScore Heatmap (POST) | syndicate_engine.py | Spatial floor data |
| 10 | SofaScore Shot Chart (POST) | syndicate_engine.py | Shot zone coordinates |
| 11 | SofaScore Injury Feed | syndicate_engine.py | Star player OUT detection |
| 12 | ESPN API (NBA Stats) | automated_auditor.py | Historical game audit |

---

## Calibration Notes

- Retrain `ProbabilityCalibrator` every week (minimum 300-500 settled props)
- For NCAA games in March, set regression delta threshold to `0.20` (stricter than 0.25 for NBA)
- Efficiency tax for NCAA freshmen: `0.85` (vs 0.92 for NBA vets)
- Walk-forward backtest minimum training window: 300 props

---

## What Needs to be Filled In

Before running in production, you **must** configure:

1. **`.env` file** with your Supabase URL, Service Role Key
2. **`ODDS_API_KEY`** from The Odds API
3. **`SGO_API_KEY`** from SportsGameOdds
4. **Player stats rates** in `syndicate_audit_v54.py` per-player (current defaults are for Jaylen Wells)
5. **Heatmap data** inputs in `syndicate_engine.py` (requires SofaScore POST endpoints)
6. **FastAPI server** (`api.py`) to expose `main.py` as a REST endpoint for the React Terminal

---

*PropIQ Analytics v5.4 — Built for sharp, not for hype.*
