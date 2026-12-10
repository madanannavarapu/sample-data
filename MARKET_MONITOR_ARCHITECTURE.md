# Market Monitor & Prediction System — Final Architecture (v1 design, pre-build)

> Status: **DESIGN ONLY — nothing built.** All decisions below were converged through iterative review.
> Cost: **$0** (free feeds only). Scope: **stocks + mutual funds, India, personal decision-support.**
> Placement: `finance_mcp/` — sibling of `ai_execution_gateway/`. **Zero touch to gateway, Laya, Jev.**

---

## 1. Scope boundary

| In scope | Out of scope (agreed) |
|---|---|
| Stocks (1–6M theses), Mutual funds (AMFI NAVs) | Intraday trading, F&O / Bank Nifty trading, auto-execution |
| Personal decision-support (not SEBI advice) | Paid feeds, Telegram as data *source* |
| Advice/labels: "high-risk high-reward", "MF slow & steady" | Server-side LLM APIs (session LLM only) |
| Chart/technical factors as *candidates only* | ML at start (see ML policy, §7) |
| F&O option-chain = Phase-3 sentiment gauge only, never traded | Selling signals to others |

Rationale settled earlier: intraday/F&O = gross coin-flip, net negative after costs (SEBI 2024: ~93% of individual F&O traders lost over 3 years); slow assets (MF, NIFTY, stocks at months-scale) are where free data has measurable edge.

---

## 2. Core loop

```
fetch → compute → reason → record → score
```

Every prediction, every data point, every score flows through these five stages. Nothing skips `record` — unrecorded claims don't exist.

---

## 3. Data layer (free sources + failure handling)

| Data | Source | Fallback chain | TTL |
|---|---|---|---|
| MF NAVs | AMFI official | — | 1d |
| Stock quotes | yfinance | → raw Yahoo JSON → Stooq (2 independent source families) | 15m |
| News | Google News RSS | flags `news_empty` / `news_stale` | 30m |
| Earnings/events calendar | yfinance + BSE | — | 1d |
| Smart money: insider trades, bulk/block deals, promoter holdings | BSE disclosures + quarterly shareholding patterns | — | daily / quarterly |
| Earnings-call transcripts | BSE (free but messy PDFs) | fallback: quarterly results + news | quarterly |
| Delivery % | NSE EOD delivery report | — | 1d |
| ASM/GSM surveillance flags | NSE/BSE published lists | — | weekly |
| Global cues: US close, Brent, USD/INR, DXY, FII/DII, Fed/RBI | quotes APIs | partial → `data_stale` flag | 1d |

**Cache rules:** TTL cache with stale flags — failure surfaces as `data_stale`, never as a silent wrong number.
**Tier-3 external events** (war, election shock): detect-not-predict → regime downgrade + confidence cap.

---

## 4. Compute layer

### Factor candidate pool: 14 base + 4 new = 18 total

- **v1 (16):** base 14 (momentum, valuation, quality, trend, regime, news tone, etc.) **+ smart-money + delivery%**
- **Phase 2 (+1):** market breadth
- **Later (+1):** seasonality
- All candidates go through **ablation**: a factor keeps weight only if the ledger proves it helps; drift layer downweights what stops working.

### Risk gates (filters, not predictors)

1. **ASM/GSM surveillance flag** → no thesis on flagged stocks
2. **Regime downgrade** → position-size cut + confidence cap
3. **`data_stale`** → analysis proceeds flagged, never silently

### Ranking / advice layer

- Sector-wise ranking, ST/LT buckets
- **Risk/return labels** per instrument: e.g. "high earning ratio, high risk" vs "MF: slow and steady"
- Comparisons: peer side-by-side, equity vs MF, picks vs benchmark
- Movers: volume z > 2.0, 2σ moves, gap > 1% *(flagged defaults — tune after real data)*
- Entry zones, base rates, position sizing (1–2% risk)
- **Tax layer:** STCG 20% / LTCG 12.5% above ₹1.25L, config with effective dates (Phase 2 extends to full-year capital-gains report + XIRR)

---

## 5. Reasoning layer

- **Session LLM only** — analysis runs in the working session; no server-side model, no API cost.
- Every thesis carries: **horizon + drivers + invalidation + target/stop + confidence (raw label `low|moderate|high` → buckets 55/65/80) + R:R.**
- External factors, four tiers:
  - **T1** scheduled calendar (earnings, RBI, elections)
  - **T2** continuous macro (monsoon, festivals, state elections)
  - **T3** detect-not-predict (war → regime downgrade + confidence cap)
  - **T4** black swan → defense only (sizing, stops, stress table)

---

## 6. Recording layer (the moat)

```
finance_mcp/
  server.py  amfi.py  quotes.py  news.py  calendar.py  cache.py
  breadth.py  smartmoney.py  asm.py  tax.py  performance.py
  ranking.py  movers.py  watchlist.py  thesis.py  ledger.py
storage/
  watchlist.json   theses.json   ledger.csv
  ledger_backup/      (copy-on-session-start backup)
  misses.jsonl        snapshots/     cache/
```

- **Append-only ledger, atomic writes (temp + rename).** No checksums/locks — single-machine OneDrive assumption, documented; upgrade only if a second machine appears.
- **Resolution rule:** `resolution_date` = last price/NAV dated **on-or-before** the resolution trigger (expiry *or* invalidation — same rule both paths; equity → previous trading close; MF → NAV ≤ trigger, T+1 respected); the actual date used is stored on every row.
- Outcomes: `HIT(early)` / `STOPPED` / `horizon`.
- **misses.jsonl** = counterfactuals ("would-have hit if…") + daily factor snapshots.

---

## 7. Scoring layer

| Metric | Role |
|---|---|
| Hit-rate counts | user-facing headline |
| Brier score | probabilistic honesty |
| Magnitude error | were winners *big* enough |
| Raw confidence label | stored separately, never edited |
| **Calibrated confidence** | mechanical remap — bootstrap gate **n ≥ 20**; bucket-boundary tuning **n ≥ 50** |
| Misses/opportunities | counterfactual discipline |
| Methodology scoreboard | per-signal/strategy stats (ship last) |
| Drift detection | factor decay → weight update |

**ML policy:** learning starts day one — calibration + ablation + drift *are* the ML-lite, and they are interpretable. Formal ML (gradient boosting) enters **only at n ≈ 100+** as one candidate factor judged by the same ablation as everything else. No ledger, no ML.

---

## 8. Ship order & phases

**Ship order:** cache + failure handling → data fallback chain → ledger protection → **ship v1** → 20 live predictions → enable calibration (n ≥ 20) → leaderboards/digests last.

| Phase | Adds |
|---|---|
| **v1 (Tier A)** | 16 factors, ASM gate, thesis/ledger, basic ranking + risk labels |
| **Phase 2 (Tier B)** | portfolio capital-gains report + XIRR, market breadth, con-call summaries |
| **Phase 3 (Tier C, optional)** | peer compare, seasonality, broker read-only sync, Telegram *delivery* sink, F&O sentiment gauge, ML candidate (if n ≈ 100) |

---

## 9. Expectations (stated, not sold)

- **Backtest on history:** days–weeks (gives base rates; replay with backtest clock — decisions see only data available then).
- **Live ledger timeline:** 2–3 months → first above-coin-flip read · 4–6 months → factor verdicts · ~6 months → calibration · 6–9 months → method scoreboard · 12+ months → regime stats.
- **Target: 55–65% hit at 1–6 month horizons.** Days ≈ coin flip (established). Accuracy ≠ profit — R:R + exits carry the other half.
- **Absolute returns:** history does the heavy lifting — hold & compound (NIFTY ≈ 3× / 10y at ~12% CAGR; small-cap MF ≈ 4× / 10y at ~15%). Our edge = a few points of alpha per cycle + not losing your seat. Not 12% → 30%; anyone promising that shows no ledger.
- **Churn is forbidden as a strategy:** exits are rule-based (thesis broken / stop hit / risk gate), never nerves-based. Volatility within a valid thesis is the admission fee.

---

## 10. Market-tool gap survey (resolved)

Surveyed Trendlyne / StockEdge / Tickertape / Screener / Chartink / TradingView + DalalAI / UseMoney / FinPredict / AlgoTradingAI:

- **Parity:** accuracy scorecard, R:R exits, regime detection, strategy stats, alerts, backtest replay, global cues, auto-tuning weights — all already designed.
- **Adopted (phased above):** smart-money, delivery%, ASM gate (v1); CG/XIRR, breadth, con-call (Phase 2); peer compare, seasonality, broker sync, Telegram sink, F&O gauge (Phase 3).
- **Skipped deliberately:** F&O/intraday trading, auto-execution, "235 ML models / 90% accuracy" ensembles (unverifiable — our measured 55–65% with ledger wins), community/gamification, paid real-time feeds.

---

## 11. What's still open

- **No technical blocker before first prediction** — resolution rule, scope, factors, scoring all settled.
- Build starts only on explicit "build" instruction (e.g. "build M1").

---

## 12. Storage decision

- **No database.** Flat files only: append-only `ledger.csv` + JSON config + TTL `cache/` dir.
- Personal single-machine project; the only local process is the `finance_mcp` MCP server itself — **no DB server, nothing listening on a port.**
- PostgreSQL is NOT used here (it belongs to the other project). Human-readable + OneDrive-sync + git-diff friendly.
- **Upgrade path:** if snapshot volume or ad-hoc queries ever hurt, move to **SQLite** (Python stdlib `sqlite3`, single file, zero server). Never PostgreSQL for this project.

---

## 13. Build plan — V1 split into 10 checkpoints

Rule: **build → test → user verifies → next.** One milestone = one demo. Nothing stacks on an unverified base.

| # | Milestone | User check | Test gate | Days |
|---|---|---|---|---|
| M1 | Skeleton + TTL cache + stale flags | `fresh`/`stale (6h)` flags visible | cache hit/miss/expiry; failure → flag, never silent | 1–2 |
| M2 | Price/NAV pipeline (yfinance → Yahoo raw → Stooq + AMFI) | watchlist shows real prices/NAVs | kill primary source → fallback serves seamlessly | 2–3 |
| M3 | News + calendar feed | real events/news on dashboard | empty pull → `news_empty` flag, no fake explanation | 1–2 |
| M4 | Ledger + thesis capture | user files first paper thesis | atomic write survives kill mid-append; immutable after filing; backup exists | 2–3 |
| M5 | Scoring v0 (hit-rate, Brier, magnitude) | scorecard computes from ledger | synthetic rows → exact expected scores | 2 |
| M6 | Core factors (10) | factor page shows real scores | known inputs → expected factor scores | 3 |
| M7 | Gates + new data (ASM/GSM, smart-money, delivery%) | insider-buy in evidence; ASM rejected | ASM-flagged stock → thesis refused | 2–3 |
| M8 | Ranking, risk labels, alerts, decision card | entry/target/stop/size computed live | position-size + R:R math asserts; synthetic alert fires | 2 |
| M9 | MCP wiring — end to end | every preview page flips mock → live | smoke: full fetch→…→score loop on real data | 1–2 |
| M10 | Backtest clock + base rates | history replay | no-lookahead: decision at date T sees only data ≤ T | 2–4 |

**Total ≈ 17–23 working days.**

### Build contract

1. One milestone = one demo; user sees it before the next starts.
2. A milestone is done only when its test gate is green.
3. Fix-before-proceed: issues at the user check get fixed before M(n+1).
4. User holds the stop/change/redo switch after any milestone.
5. Calibration (n≥20) is not a milestone — it activates automatically once 20 real predictions exist.

---

## 14. Delivery approach

- **Phase-by-phase, delivered as vertical slices** — not feature-by-feature, not all-at-once.
- User reviews **1 service at a time**; each `market_monitor_preview.html` page flips mock → live as its layer lands.
- Leaderboards/digests deliberately last.
- Display name: "Market Monitor" · module: `finance_mcp`.
