"""Market Monitor live web app — Flask, same stack as vedic app (:5000-style).

One file. Wraps the live finance_mcp engines directly (shared singletons
from finance_mcp.server so MCP + web see the same state). No mock data:
every number is computed from the real cache/ledger/scorer/factors.
Runs on :5001 (:5000 is taken by the other project).
"""

from __future__ import annotations

import sys
import os
from dataclasses import asdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify

from finance_mcp.server import (
    _cache, _ledger, _scorer, _factor_engine, _ranking, _alerts, _backtest,
)
from finance_mcp.quotes import fetch_quote
from finance_mcp.amfi import fetch_nav
from finance_mcp.news import fetch_news
from finance_mcp.poller import Poller, load_universe, save_universe
from finance_mcp.poller import add_symbol, remove_symbol
from finance_mcp import surveillance as surveil
import time as _time

_surv_cache: dict = {"ts": 0.0, "lists": None}


def _surv_lists():
    if (_time.time() - _surv_cache["ts"] > 86400
            or _surv_cache["lists"] is None):
        try:
            _surv_cache["lists"] = surveil.live_lists()
        except Exception:
            _surv_cache["lists"] = {"asm": set(), "gsm": set(),
                                    "sources": {"live": "error"},
                                    "ok": False}
            man = surveil.manual_lists()
            _surv_cache["lists"]["asm"] |= man["asm"]
            _surv_cache["lists"]["gsm"] |= man["gsm"]
        _surv_cache["ts"] = _time.time()
    return _surv_cache["lists"]
from finance_mcp import history as hist
from finance_mcp.thesis import capture_thesis
from finance_mcp.factors import FactorResult
from finance_mcp.scoring import ScoredCall
from finance_mcp.backtest import BacktestSignal

app = Flask(__name__)

def _polled_quote(symbol: str):
    value, source, fresh = fetch_quote(symbol, cache=_cache)
    try:
        hist.record(symbol, float(value), source)
    except Exception:
        pass
    return value, source, fresh


def _polled_nav(code: int):
    value, source, fresh = fetch_nav(code, cache=_cache)
    try:
        hist.record(f"NAV:{code}", float(value), source)
    except Exception:
        pass
    return value, source, fresh


def _check_user_rules(prices: dict[str, float]) -> int:
    from finance_mcp import useralerts as ual
    store = ual.load_rules()
    moves = {}
    for sym in prices:
        bars = hist.series(sym, days=2)
        if len(bars) >= 2 and bars[-2]["close"]:
            moves[sym] = round((bars[-1]["close"] - bars[-2]["close"])
                               / bars[-2]["close"] * 100, 2)
    n = len(ual.evaluate(store, prices, moves))
    if n:
        ual.save_store(store)
    return n


def _fund_picks() -> tuple[list[dict], dict[str, float]]:
    """Light fund candidates for paper auto-buy (local data only)."""
    from finance_mcp.picks import fund_workup, propose_fund_plan
    picks, prices = [], {}
    for code in load_universe().get("schemes", []):
        key = f"NAV:{code}"
        bars = hist.series(key)
        if len(bars) < 30:
            continue
        try:
            fw = fund_workup(code, bars)
        except ValueError:
            continue
        nav = bars[-1]["close"]
        # Reference NAV = previous day's close so the buy zone only
        # fills on a real dip, not on the current (frozen) NAV.
        ref_nav = bars[-2]["close"] if len(bars) >= 2 else nav
        prices[key] = nav
        plan = propose_fund_plan(code, ref_nav, fw["composite"])
        plan["live_price"] = nav
        picks.append({"symbol": key, "composite": fw["composite"],
                      "factors": [], "plan": plan})
    return picks, prices


def _open_price(sym: str) -> float:
    if sym.startswith("NAV:"):
        if sym in _poller.last_navs:
            return _poller.last_navs[sym]
        return float(fetch_nav(int(sym[4:]), cache=_cache)[0])
    return float(fetch_quote(sym, cache=_cache)[0])


def _paper_cycle(prices: dict[str, float]) -> int:
    r = _paper_cycle_result()
    return len(r["fills"]) + len(r["auto_opened"])


def _daily_sweep() -> int:
    """Refresh the NIFTY-500 board once a day so auto-buy sees fresh names."""
    import datetime as _dt
    from finance_mcp import screener
    syms = screener.nifty500()
    board = screener.screen(syms, period="1y")
    screener.save_sweep(board, _dt.date.today().isoformat(), "1y")
    return len(board)


_poller = Poller(
    quote_fn=_polled_quote,
    nav_fn=_polled_nav,
    ranked_fn=_ranking.all_ranked,
    alert_fn=lambda call: _alerts.check(call),
    rules_fn=_check_user_rules,
    paper_fn=_paper_cycle,
    sweep_fn=_daily_sweep,
    interval_s=float(load_universe().get("poll_interval_s", 900)),
)

NAV_LINKS = [("/", "Dashboard"), ("/thesis", "File thesis"),
               ("/ledger", "Ledger"), ("/scorecard", "Scorecard"),
               ("/factors?instrument=HDFCBANK", "Factors"),
               ("/watchlist", "Watchlist"), ("/alerts", "Alerts"),
               ("/news?q=HDFCBANK", "News"), ("/decision", "Decision"),
               ("/performance", "Performance"),
               ("/leaderboard", "Leaderboard"),
               ("/backtest", "Backtest"), ("/calendar", "Calendar"),
               ("/plan", "Planned"), ("/poll", "Monitor"),
               ("/charts?symbol=HDFCBANK.NS", "Charts"),
               ("/surveillance", "Surveillance"),
               ("/cues", "Cues"), ("/mf", "MF tools"),
               ("/concall?symbol=HDFCBANK.NS", "Concall"),
               ("/fo?symbol=HDFCBANK.NS", "F&O"),
               ("/toppers", "Toppers"),
               ("/picks", "Picks"),
               ("/ask", "Ask"),
               ("/paper", "Paper"),
               ("/versus", "Versus"),
               ("/governed", "Governed"),
               ("/screener", "Screener")]

CSS = (
    ":root{--ink:#1a2332;--muted:#5b6b82;--line:#e6ebf2;--card:#ffffff;"
    "--bg:#f6f8fb;--blue:#1f6feb;--green:#0e9f6e;--amber:#c27803;"
    "--red:#e02424}"
    "*{box-sizing:border-box}"
    "body{font-family:'Segoe UI',system-ui,-apple-system,sans-serif;"
    "background:var(--bg);color:var(--ink);margin:0}"
    ".wrap{max-width:1020px;margin:0 auto;padding:28px 22px 60px}"
    "header.top{display:flex;align-items:center;gap:12px;margin-bottom:6px}"
    ".logo{width:38px;height:38px;border-radius:10px;background:var(--ink);"
    "color:#fff;display:flex;align-items:center;justify-content:center;"
    "font-weight:700;font-size:18px}"
    "h1{font-size:24px;margin:6px 0 2px}"
    ".sub{color:var(--muted);font-size:13px;margin:0 0 14px}"
    "nav{display:flex;gap:6px;flex-wrap:wrap;background:var(--card);"
    "border:1px solid var(--line);border-radius:12px;padding:8px;margin:14px 0 20px}"
    "nav a{padding:8px 14px;border-radius:8px;color:var(--muted);"
    "text-decoration:none;font-size:14px;font-weight:600}"
    "nav a:hover{background:#eef3fa;color:var(--ink)}"
    "nav a.on{background:var(--ink);color:#fff}"
    ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));"
    "gap:14px;margin:0 0 16px}"
    ".card{background:var(--card);border:1px solid var(--line);"
    "border-radius:14px;padding:18px;box-shadow:0 1px 3px #1a23320d}"
    ".card .k{font-size:12px;text-transform:uppercase;letter-spacing:.06em;"
    "color:var(--muted);margin-bottom:6px}"
    ".card .v{font-size:26px;font-weight:700}"
    ".card .s{font-size:12px;color:var(--muted);margin-top:4px}"
    ".badge{display:inline-block;padding:3px 10px;border-radius:20px;"
    "font-size:12px;font-weight:700}"
    ".b-green{background:#def7ec;color:#03543f}"
    ".b-amber{background:#fdf6b2;color:#723b13}"
    ".b-red{background:#fde8e8;color:#9b1c1c}"
    ".b-blue{background:#e1effe;color:#1e429f}"
    ".b-grey{background:#edf0f5;color:#4b5563}"
    "table{width:100%;border-collapse:collapse;font-size:14px;"
    "background:var(--card);border:1px solid var(--line);border-radius:14px;"
    "overflow:hidden}"
    "th,td{text-align:left;padding:10px 14px;border-bottom:1px solid var(--line)}"
    "th{font-size:12px;text-transform:uppercase;letter-spacing:.05em;"
    "color:var(--muted);background:#f1f5f9}"
    "input,select{padding:9px 12px;border:1px solid var(--line);"
    "border-radius:8px;font-size:14px;width:100%;margin:4px 0 10px}"
    "button{background:var(--ink);color:#fff;border:none;border-radius:8px;"
    "padding:10px 22px;font-size:14px;font-weight:600;cursor:pointer}"
    "button:hover{background:#2b3a52}"
    "form.card label{font-size:13px;font-weight:600;color:var(--muted)}"
    ".live{font-size:11px;font-weight:700;color:var(--green);"
    "border:1px solid var(--green);border-radius:20px;padding:2px 10px}"
    "code{background:#eef2f7;padding:2px 8px;border-radius:6px;font-size:13px}"
    ".foot{color:var(--muted);font-size:12px;margin-top:26px}"
)


def _nav(active: str) -> str:
    links = "".join(
        f"<a href='{h}' class='{'on' if h.split('?')[0] == active else ''}'>"
        f"{t}</a>" for h, t in NAV_LINKS)
    return f"<nav>{links}</nav>"


def page(title: str, sub: str, active: str, body: str) -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{title} — Market Monitor</title>"
        f"<style>{CSS}</style></head><body><div class='wrap'>"
        "<header class='top'><div class='logo'>M</div>"
        "<div><h1>Market Monitor</h1>"
        "<p class='sub'>live prediction system · free feeds · every call scored</p>"
        "</div></div>"
        f"{_nav(active)}<h1>{title} <span class='live'>● LIVE</span></h1>"
        f"<p class='sub'>{sub}</p>{body}"
        "<p class='foot'>Market Monitor · personal decision-support, not SEBI advice</p>"
        "</div></body></html>"
    )


def _badge(text: str, kind: str) -> str:
    return f"<span class='badge b-{kind}'>{text}</span>"


def _outcome_badge(outcome: str | None) -> str:
    if outcome in ("HIT", "HIT(early)"):
        return _badge(outcome, "green")
    if outcome in ("STOPPED",):
        return _badge(outcome, "red")
    if outcome:
        return _badge(outcome, "blue")
    return _badge("pending", "grey")


def _alert_badge(level: str) -> str:
    return _badge(level, {"urgent": "red", "alert": "amber",
                          "watch": "blue"}.get(level, "grey"))


def _positions_card() -> str:
    """Open paper positions — the 'what are we doing' answer."""
    from finance_mcp import paper
    import datetime as _pdt
    book = paper.load_book()
    today = _pdt.date.today()

    def _held(p):
        try:
            d0 = _pdt.date.fromisoformat(str(p.get("buy_date", "")))
            days = (today - d0).days
            return f"{days}d" if days >= 0 else "—"
        except ValueError:
            return "pre-date"

    rows = ""
    n_open = 0
    for p in book["positions"]:
        if p["status"] != "open":
            continue
        n_open += 1
        bars = hist.series(p["instrument"], days=2)
        live = bars[-1]["close"] if bars else p["buy_price"]
        pnl = (live - p["buy_price"]) / p["buy_price"] * 100
        rows += (f"<tr><td><b>{p['instrument']}</b></td><td>{p['qty']}</td>"
                 f"<td>{p['buy_price']}</td><td>{round(live, 2)}</td>"
                 f"<td>{_held(p)}</td><td>{pnl:+.1f}%</td>"
                 f"<td>{p['target']} / {p['stop']}</td></tr>")
    return (f"<div class='card'><div class='k'>Paper book — what we're doing</div>"
            f"<p>Cash <b>₹{round(book['cash'])}</b> · "
            f"auto-buy {'ON' if book.get('auto_buy', True) else 'OFF'} · "
            f"{n_open} open · <a href='/paper'>manage</a></p>"
            f"<table><tr><th>Instrument</th><th>Qty</th><th>Buy</th>"
            f"<th>Live</th><th>Held</th><th>P&L</th>"
            f"<th>Target / Stop</th></tr>"
            f"{rows or '<tr><td colspan=7>No open positions.</td></tr>'}</table></div>")


@app.get("/")
def index():
    h = _cache.health_report()
    n = _ledger.all()
    q = h.get("quotes", {})
    nv = h.get("nav", {})
    uni = load_universe()

    def _age(s):
        a = s.get("oldest_age_s")
        if a is None:
            return "no data"
        if a < 90:
            return f"{int(a)}s ago"
        if a < 5400:
            return f"{int(a // 60)}m ago"
        return f"{round(a / 3600, 1)}h ago"

    up = down = 0
    for sym in uni.get("stocks", [])[:8]:
        last2 = hist.series(sym, days=2)
        if len(last2) >= 2 and last2[-2]["close"]:
            day = ((last2[-1]["close"] - last2[-2]["close"])
                   / last2[-2]["close"] * 100)
            up, down = up + (day > 0), down + (day < 0)
    hit = round(_scorer.hit_rate(), 1)
    schemes = uni.get("schemes", [])
    rows_all = _ledger.all()
    stk = sorted({r.instrument for r in rows_all
                  if not str(r.instrument).startswith("NAV:")})
    mfs = sorted({str(r.instrument).split(":")[-1] for r in rows_all
                  if str(r.instrument).startswith("NAV:")})
    adopted = sum(1 for r in rows_all
                  if "adopted" in str(r.drivers or ""))
    outs = {}
    for r in rows_all:
        k = str(r.outcome or "pending")
        outs[k] = outs.get(k, 0) + 1
    recent = sorted(_ledger.resolved(),
                    key=lambda r: str(r.resolution_date or ""))[-3:][::-1]
    recl = "".join(f"<tr><td><b>{r.instrument}</b></td>"
                   f"<td>{_outcome_badge(r.outcome)}</td>"
                   f"<td>{r.actual_return if r.actual_return is not None else '—'}</td></tr>"
                   for r in recent)

    def _age_str(s):
        if s is None:
            return "—"
        if s < 90:
            return f"{int(s)}s ago"
        if s < 5400:
            return f"{int(s // 60)}m ago"
        return f"{round(s / 3600, 1)}h ago"

    ages = _cache.ages()
    hrows = ""
    for sym in uni.get("stocks", []):
        qa = ages.get(f"quotes:{sym}")
        bars = hist.series(sym, days=2)
        hb = bars[-1]["date"] if bars else "—"
        na = ages.get(f"news:{sym.split('.')[0]}")
        hrows += (f"<tr><td><b>{sym}</b></td>"
                  f"<td>{_age_str(qa)}</td><td>{hb}</td>"
                  f"<td>{_age_str(na)}</td></tr>")
    for code in schemes:
        qa = ages.get(f"nav:{code}")
        bars = hist.series(f"NAV:{code}", days=2)
        hb = bars[-1]["date"] if bars else "—"
        hrows += (f"<tr><td><b>NAV:{code}</b></td>"
                  f"<td>{_age_str(qa)}</td><td>{hb}</td><td>—</td></tr>")
    from finance_mcp import useralerts as ual
    store = ual.load_rules()
    import datetime as _dt
    today = _dt.date.today().isoformat()
    upcoming = sorted(
        (r for r in store["rules"]
         if r["kind"] == "event" and str(r.get("level", "")) >= today),
        key=lambda r: str(r.get("level", "")))[:4]
    rem = "".join(
        f"<tr><td>{r.get('level', '')}</td><td>{r.get('note', r.get('symbol', ''))}</td></tr>"
        for r in upcoming)
    armed = "".join(
        f"<tr><td><code>{r['id']}</code></td><td>{r['kind']}</td>"
        f"<td>{r.get('symbol', '')}</td><td>{r.get('level', '')}</td></tr>"
        for r in store["rules"])
    fired = "".join(
        f"<tr><td>{f['day']}</td><td>{f['message']}</td></tr>"
        for f in store["fired"][-3:][::-1])
    return page("Dashboard", "live state of every service", "/",
                f"<div class='card'><div class='k'>Monitored vs picked</div>"
                f"<p>Monitored: <b>{len(uni.get('stocks', []))} stocks + "
                f"{len(schemes)} MFs</b> · Picked for record: "
                f"<b>{len(stk)} stocks ({', '.join(stk) or '—'}) + "
                f"{len(mfs)} MFs ({', '.join(mfs) or '—'})</b> · "
                f"{adopted} adopted from system picks</p></div><br>"
                f"<div class='card'><div class='k'>Predictions</div>"
                f"<p>Total <b>{len(rows_all)}</b> · "
                + " · ".join(f"{k}: <b>{v}</b>" for k, v in
                             sorted(outs.items()))
                + "</p>"
                f"<table><tr><th>Recently resolved</th><th>Outcome</th>"
                f"<th>Return</th></tr>"
                f"{recl or '<tr><td colspan=3>—</td></tr>'}</table></div><br>"
                f"{_positions_card()}<br>"
                "<div class='grid'>"
                f"<div class='card'><div class='k'>Stocks up today</div>"
                f"<div class='v'>{up} <span style='font-size:14px'>/ {up + down}</span></div>"
                f"<div class='s'>quotes {_age(q)} · yfinance → Yahoo → Stooq</div></div>"
                f"<div class='card'><div class='k'>MFs tracked</div>"
                f"<div class='v'>{len(schemes)}</div>"
                f"<div class='s'>NAV {_age(nv)} · AMFI T+1 · "
                f"{', '.join(str(c) for c in schemes[:4])}</div></div>"
                f"<div class='card'><div class='k'>Theses</div>"
                f"<div class='v'>{len(n)}</div>"
                f"<div class='s'>{len(_ledger.pending())} pending · "
                f"{len(_ledger.resolved())} resolved</div></div>"
                f"<div class='card'><div class='k'>Hit-rate</div>"
                f"<div class='v'>{hit}%</div>"
                f"<div class='s'>Brier {round(_scorer.brier_score(), 4)} · "
                f"RMSE {round(_scorer.magnitude_rmse(), 4)}</div></div>"
                "</div>"
                f"<table><tr><th>Data health (per instrument)</th>"
                f"<th>Quote age</th><th>Last bar</th><th>News age</th></tr>{hrows}</table><br>"
                f"<table><tr><th>Coming up (your reminders)</th><th>Note</th></tr>"
                f"{rem or '<tr><td colspan=2>No reminders — arm event rules on <a href=/alerts>Alerts</a>.</td></tr>'}</table><br>"
                f"<table><tr><th>Active alerts (rules you set)</th><th>Kind</th><th>Symbol</th><th>Level</th></tr>"
                f"{armed or '<tr><td colspan=4>No rules armed — <a href=/alerts>arm one</a>.</td></tr>'}</table><br>"
                f"<table><tr><th>Recently fired</th><th>Message</th></tr>"
                f"{fired or '<tr><td colspan=2>Nothing fired yet.</td></tr>'}</table><br>"
                "<div class='card'><div class='k'>API endpoints</div>"
                "<code>/api/quote?symbol=HDFCBANK.NS</code> "
                "<code>/api/nav?scheme_code=119051</code> "
                "<code>/api/ledger</code> <code>/api/scorecard</code> "
                "<code>/api/factors</code> <code>/api/watchlist</code> "
                "<code>/api/alerts</code></div>")


@app.get("/api/health")
def api_health():
    return jsonify({"status": "ok", **_cache.health_report()})


@app.get("/api/quote")
def api_quote():
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    try:
        value, source, fresh = fetch_quote(symbol, cache=_cache)
        return jsonify({"symbol": symbol, "value": value,
                        "source": source, "fresh": fresh})
    except ConnectionError as e:
        return jsonify({"symbol": symbol, "error": str(e)}), 502


@app.get("/api/nav")
def api_nav():
    code = int(request.args.get("scheme_code", "119051"))
    try:
        value, source, fresh = fetch_nav(code, cache=_cache)
        return jsonify({"scheme_code": code, "nav": value,
                        "source": source, "fresh": fresh})
    except (ConnectionError, ValueError) as e:
        return jsonify({"scheme_code": code, "error": str(e)}), 502


@app.get("/api/ledger")
def api_ledger():
    rows = _ledger.all()
    return jsonify({"total": len(rows),
                    "pending": len(_ledger.pending()),
                    "resolved": len(_ledger.resolved()),
                    "rows": [asdict(r) for r in rows]})


@app.get("/ledger")
def ledger_page():
    rows = _ledger.all()
    trs = "".join(
        f"<tr><td><code>{r.thesis_id[:14]}…</code></td>"
        f"<td><b>{r.instrument}</b></td><td>{r.direction}</td>"
        f"<td>{r.buy_low}–{r.buy_high}</td>"
        f"<td>{r.target_low}–{r.target_high}</td>"
        f"<td>{_outcome_badge(r.outcome)}</td>"
        f"<td>{r.actual_return if r.actual_return is not None else '—'}</td></tr>"
        for r in rows[-50:])
    return page("Ledger", f"{len(rows)} theses · append-only, atomic writes",
                "/ledger",
                f"<table><tr><th>ID</th><th>Instrument</th><th>Dir</th>"
                f"<th>Buy zone</th><th>Target</th><th>Outcome</th>"
                f"<th>Return %</th></tr>{trs or '<tr><td colspan=7>No theses yet — file one <a href=/thesis>here</a></td></tr>'}</table>")


@app.get("/thesis")
def thesis_form():
    pre = request.args.get("instrument", "")
    fields = (["instrument", "direction (▲ UP / ▼ DOWN)", "buy_low",
               "buy_high", "target_low", "target_high", "hold_duration",
               "invalidation", "confidence_bucket (low/moderate/high)",
               "current_price (optional)"])
    parts = []
    for f in fields:
        name = f.split(" (")[0]
        val = f" value='{pre}'" if name == "instrument" and pre else ""
        parts.append(f"<label>{name}<input name='{name}'{val}></label>")
    inputs = "".join(parts)
    return page("File thesis", "every prediction recorded exactly once",
                "/thesis",
                "<form class='card' method='post' action='/api/file_thesis'>"
                f"{inputs}<button>File thesis</button></form>")


@app.post("/api/file_thesis")
def api_file_thesis():
    d = request.get_json(force=True) if request.is_json else request.form
    flag = surveil.is_flagged(str(d.get("instrument", "")), _surv_lists())
    override = str(d.get("override", "")).lower() in ("1", "true", "yes")
    if flag and not override:
        out = {"error": f"{flag}-flagged: thesis refused "
                        f"(override=True to proceed)"}
        if request.is_json:
            return jsonify(out)
        return page("Refused", "surveillance gate", "/thesis",
                    f"<div class='card'><p>{out['error']}</p></div>")
    try:
        t = capture_thesis(
            instrument=d["instrument"], direction=d["direction"],
            buy_low=float(d["buy_low"]), buy_high=float(d["buy_high"]),
            target_low=float(d["target_low"]),
            target_high=float(d["target_high"]),
            hold_duration=d["hold_duration"],
            invalidation=float(d["invalidation"]),
            confidence_bucket=d["confidence_bucket"],
            drivers=d.get("drivers", ""), evidence=d.get("evidence", ""),
            event_note=d.get("event_note", ""),
            current_price=(float(d["current_price"])
                           if d.get("current_price") else None),
        )
        tid = _ledger.append(t)
        out = {"ok": True, "thesis_id": tid,
               "expected_down_pct": t.expected_down_pct,
               "risk_reward": t.risk_reward,
               "position_size": t.position_size}
    except (ValueError, KeyError) as e:
        out = {"error": str(e)}
    if request.is_json:
        return jsonify(out)
    msg = ("Filed" if out.get("ok") else "Rejected") + f" — {out}"
    return page("Filed", "thesis capture result", "/thesis",
                f"<div class='card'><p>{msg}</p>"
                f"<p><a href='/ledger'>View ledger</a></p></div>")


@app.post("/api/resolve_thesis")
def api_resolve():
    d = request.get_json(force=True)
    try:
        row = _ledger.resolve(d["thesis_id"], d["outcome"],
                              d.get("actual_return"),
                              d.get("resolution_date"))
        return jsonify({"ok": True, "thesis_id": d["thesis_id"],
                        "outcome": row.outcome})
    except (ValueError, KeyError) as e:
        return jsonify({"error": str(e)}), 400


@app.get("/api/scorecard")
def api_scorecard():
    return jsonify({"hit_rate": round(_scorer.hit_rate(), 1),
                    "brier": round(_scorer.brier_score(), 4),
                    "magnitude_rmse": round(_scorer.magnitude_rmse(), 4),
                    "counts": _scorer.count()})


@app.get("/scorecard")
def scorecard_page():
    c = _scorer.count()
    badge = _badge(f"{round(_scorer.hit_rate(), 1)}%",
                   "green" if _scorer.hit_rate() >= 55 else "grey")
    resolved = _ledger.resolved()
    hz: dict[str, list[bool]] = {}
    dv: dict[str, list[bool]] = {}
    cal: dict[str, list[bool]] = {}
    pnl, bnifty = 0.0, 0.0
    nbars = {b["date"]: b["close"] for b in hist.series("^NSEI", days=400)}
    for r in resolved:
        hit = r.outcome in ("HIT", "HIT(early)")
        hz.setdefault(str(r.hold_duration or r.horizon or "?"),
                      []).append(hit)
        for tok in str(r.drivers or "unspecified").replace("/", "+").split("+"):
            tok = tok.strip().lower()
            if tok:
                dv.setdefault(tok, []).append(hit)
        cal.setdefault(str(r.confidence_bucket or "?"), []).append(hit)
        if r.actual_return is not None:
            pnl += float(r.actual_return)
            if r.date_filed in nbars and (r.resolution_date or "") in nbars:
                b0, b1 = nbars[r.date_filed], nbars[r.resolution_date or ""]
                if b0:
                    bnifty += (b1 - b0) / b0 * 100
    def _row(name, calls):
        n = len(calls)
        h = sum(calls) / n * 100 if n else 0.0
        note = "anecdote" if n < 5 else ("thin" if n < 20 else "solid")
        return (f"<tr><td><b>{name}</b></td><td>{n}</td>"
                f"<td>{round(h, 1)}%</td><td>{note}</td></tr>")
    hztrs = "".join(_row(k, v) for k, v in sorted(hz.items()))
    dvtrs = "".join(_row(k, v) for k, v in
                    sorted(dv.items(), key=lambda kv: -len(kv[1]))[:8])
    caltrs = "".join(
        f"<tr><td><b>{k}</b></td><td>{len(v)}</td>"
        f"<td>{round(sum(v) / len(v) * 100, 1)}%</td></tr>"
        for k, v in sorted(cal.items()))
    return page("Scorecard", "probabilistic honesty, measured not asserted",
                "/scorecard",
                "<div class='grid'>"
                f"<div class='card'><div class='k'>Hit-rate</div>"
                f"<div class='v'>{round(_scorer.hit_rate(), 1)}%</div>"
                f"<div class='s'>{badge} target 55–65%</div></div>"
                f"<div class='card'><div class='k'>Brier score</div>"
                f"<div class='v'>{round(_scorer.brier_score(), 4)}</div>"
                f"<div class='s'>0 = perfect · lower is better</div></div>"
                f"<div class='card'><div class='k'>Paper P&L vs NIFTY</div>"
                f"<div class='v'>{round(pnl - bnifty, 1):+.1f}%</div>"
                f"<div class='s'>alpha if all theses followed</div></div>"
                f"<div class='card'><div class='k'>Resolved</div>"
                f"<div class='v'>{c['resolved']}/{c['total']}</div>"
                f"<div class='s'>{c['hits']} hits · {c['misses']} misses · "
                f"{c['pending']} pending</div></div></div><br>"
                f"<h3>Accuracy by horizon</h3><table><tr><th>Hold</th><th>n</th>"
                f"<th>Hit-rate</th><th>Read</th></tr>"
                f"{hztrs or '<tr><td colspan=4>—</td></tr>'}</table><br>"
                f"<h3>Accuracy by driver</h3><table><tr><th>Driver</th><th>n</th>"
                f"<th>Hit-rate</th><th>Read</th></tr>"
                f"{dvtrs or '<tr><td colspan=4>—</td></tr>'}</table><br>"
                f"<h3>Calibration (stated bucket vs realized)</h3>"
                f"<table><tr><th>Bucket</th><th>n</th><th>Realized</th></tr>"
                f"{caltrs or '<tr><td colspan=3>—</td></tr>'}</table>")


def _snapshot() -> dict:
    return {"returns_3m": 5.0, "above_200dma": True, "regime": "bull",
            "days_to_catalyst": 15, "pe": 25.0, "roe": 18.0,
            "sector_rs": 0.8, "volume_z": 1.5, "news_tone": 0.4,
            "analyst_revisions": 3, "fiis": 2000, "volatility": 18.0,
            "insider_buying": True, "delivery_pct": 58.0,
            "mf_consistency": 0.7, "event_risk_pass": True, "_n": 1}


def _live_snapshot(instrument: str) -> tuple[dict, dict]:
    """Snapshot fed by free live feeds; unavailable pieces stay model defaults."""
    from finance_mcp import picks, screener
    snap = _snapshot()
    live: dict[str, str] = {}
    sym = instrument if instrument.endswith(".NS") else instrument + ".NS"
    try:
        pe, roe, sector = screener._fundamentals(sym)
        snap.update(pe=pe, roe=roe)
        live.update(pe="yfinance", roe="yfinance")
    except Exception:
        pass
    try:
        snap["regime"] = picks._regime()
        live["regime"] = "nifty-200dma"
    except Exception:
        pass
    try:
        snap["news_tone"] = picks._news_tone(sym)
        live["news-tone"] = "gnews-rss"
    except Exception:
        pass
    try:
        snap["days_to_catalyst"] = picks._days_to_catalyst(sym)
        live["catalyst"] = "yfinance"
    except Exception:
        pass
    try:
        board = screener.load_sweep()["board"]
        entry = next((r for r in board if r["symbol"] == sym), None)
        if entry is not None:
            snap.update(volume_z=entry.get("volume_z", 0.0),
                        volatility=entry.get("volatility", 18.0),
                        sector_rs=picks._sector_rs(board).get(
                            entry.get("sector"), 0.0))
            live.update(volume="batch-download", volatility="batch-download",
                        sector_rs="sector-relative")
            snap.update(picks._cross_section(board).get(sym, {}))
            if "momentum_pctile" in snap:
                live.update(momentum="cross-section", trend="cross-section")
    except Exception:
        pass
    try:
        from finance_mcp.delivery import fetch_delivery
        pct, _ = fetch_delivery(sym, cache=_cache)
        snap["delivery_pct"] = pct
        live["delivery_pct"] = "nse-bhavcopy"
    except Exception:
        pass
    try:
        from finance_mcp.smartmoney import fetch_smart_money
        seen, _ = fetch_smart_money(sym, cache=_cache)
        snap["insider_buying"] = seen
        live["insider_buying"] = "nse-bulkdeals"
    except Exception:
        pass
    return snap, live


@app.get("/api/factors")
def api_factors():
    inst = request.args.get("instrument", "HDFCBANK")
    snap, live = _live_snapshot(inst)
    results = _factor_engine.compute(snap)
    return jsonify({"instrument": inst, "live": True,
                    "live_feeds": live,
                    "factors": [{"name": r.name, "score": r.score}
                                for r in results]})


@app.get("/factors")
def factors_page():
    inst = request.args.get("instrument", "HDFCBANK")
    snap, live = _live_snapshot(inst)
    results = _factor_engine.compute(snap)
    live_src = {"delivery": "delivery_pct" in live,
                "smart-money": "insider_buying" in live,
                "valuation": "pe" in live, "quality": "roe" in live,
                "regime": "regime" in live, "news-tone": "news-tone" in live,
                "catalyst": "catalyst" in live, "volume": "volume" in live,
                "volatility": "volatility" in live,
                "sector_rs": "sector_rs" in live,
                "momentum": "momentum" in live, "trend": "trend" in live}
    trs = "".join(
        f"<tr><td><b>{r.name}</b></td>"
        f"<td>{'+' if r.score >= 0 else ''}{round(r.score, 3)}</td>"
        f"<td>{_badge('bullish' if r.score > 0.1 else 'bearish' if r.score < -0.1 else 'neutral', 'green' if r.score > 0.1 else 'red' if r.score < -0.1 else 'grey')}</td>"
        f"<td>{'● live' if live_src.get(r.name) else 'model'}</td></tr>"
        for r in results)
    src = ", ".join(f"{k}={v}" for k, v in live.items()) or "all model defaults"
    b = hist.breadth(load_universe().get("stocks", []))
    miss = f", missing {len(b['missing'])}" if b["missing"] else ""
    brow = (f"<tr><td><b>breadth #17</b></td>"
            f"<td>{b['advances']}↑ {b['declines']}↓</td>"
            f"<td>{_badge('bullish' if b['ratio'] > 0.6 else 'bearish' if b['ratio'] < 0.4 else 'neutral', 'green' if b['ratio'] > 0.6 else 'red' if b['ratio'] < 0.4 else 'grey')}</td>"
            f"<td>● live ({b['counted']} counted{miss})</td></tr>")
    return page(f"Factors — {inst}", f"live feeds: {src}",
                "/factors",
                f"<form class='card' method='get'>"
                f"<label>Instrument<input name='instrument' value='{inst}'>"
                f"</label><button>Load</button></form>"
                f"<table><tr><th>Factor</th><th>Score</th><th>Signal</th><th>Source</th></tr>"
                f"{trs}{brow}</table>"
                f"<p class='sub'>Breadth is candidate #17: displayed live, gains blend weight only after passing ablation.</p>")


@app.post("/api/rank_call")
def api_rank():
    d = request.get_json(force=True)
    results = [FactorResult(name=n, score=s, n=1)
               for n, s in zip(d["factor_names"], d["factor_scores"])]
    call = _ranking.rank(d["thesis_id"], d["instrument"], results,
                         d.get("confidence_bucket", "low"))
    return jsonify({"ok": True, "composite_score": call.composite_score,
                    "alert_level": call.alert_level})


@app.get("/api/watchlist")
def api_watchlist():
    top = int(request.args.get("top_n", "10"))
    ranked = _ranking.watchlist(top)
    return jsonify({"count": len(ranked),
                    "entries": [{"rank": c.rank,
                                 "thesis_id": c.thesis_id,
                                 "instrument": c.instrument,
                                 "composite_score": c.composite_score,
                                 "alert_level": c.alert_level,
                                 "ranked_at": c.ranked_at}
                                for c in ranked]})


@app.get("/watchlist")
def watchlist_page():
    ranked = _ranking.watchlist(10)

    def _day(inst: str) -> str:
        for key in (inst, inst + ".NS"):
            bars = hist.series(key, days=2)
            if len(bars) >= 2 and bars[-2]["close"]:
                return (f"{(bars[-1]['close'] - bars[-2]['close']) / bars[-2]['close'] * 100:+.2f}%")
        return "—"

    def _yr(inst: str) -> str:
        for key in (inst, inst + ".NS"):
            w = hist.window_return(key, 365)
            if w["available"]:
                return f"{w['ret_pct']:+.1f}%"
        return "—"

    def _latest(inst: str) -> str:
        base = inst.split(".")[0]
        entry = _cache.get("news", base)
        if entry is not None and not entry.empty and str(entry.value):
            return str(entry.value).split("\n")[0][:60] + "…"
        return "—"

    def _sig(inst: str) -> str:
        for key in (inst, inst + ".NS"):
            try:
                v = hist.volume_z(key)
            except Exception:
                continue
            if v.get("available"):
                if v["verdict"] == "unusual":
                    return _badge(f"unusual volume {v['z']}σ", "amber")
                return _badge(v["verdict"], "grey")
        return _badge("normal", "grey")

    trs = "".join(
        f"<tr><td>#{c.rank}</td><td><b>{c.instrument}</b></td>"
        f"<td>{round(c.composite_score, 3)}</td>"
        f"<td>{_alert_badge(c.alert_level)}</td>"
        f"<td>{c.ranked_at or '—'}</td><td>{_day(c.instrument)}</td>"
        f"<td>{_yr(c.instrument)}</td>"
        f"<td>{_sig(c.instrument)}</td><td>{_latest(c.instrument)}</td></tr>"
        for c in ranked)
    mon = ""
    for key in (list(load_universe().get("stocks", []))
                + [f"NAV:{c}" for c in load_universe().get("schemes", [])]):
        base = key.split(".")[0].split(":")[-1]
        mon += (f"<tr><td><b>{key}</b></td><td>{_day(key)}</td>"
                f"<td>{_yr(key)}</td><td>{_sig(key)}</td>"
                f"<td>{_latest(base)}</td>"
                f"<td><a href='/charts?symbol={key}'>chart</a></td></tr>")
    return page("Watchlist", "highest-conviction calls first",
                "/watchlist",
                f"<table><tr><th>Rank</th><th>Instrument</th>"
                f"<th>Composite</th><th>Alert</th><th>Since</th>"
                f"<th>Today</th><th>1Y</th><th>Signal</th><th>Latest</th></tr>"
                f"{trs or '<tr><td colspan=9>No ranked calls yet</td></tr>'}</table><br>"
                f"<h3>All monitored</h3><table><tr><th>Instrument</th>"
                f"<th>Today</th><th>1Y</th><th>Signal</th><th>Latest</th>"
                f"<th>Go</th></tr>{mon}</table>")


@app.get("/api/alerts")
def api_alerts():
    return jsonify(_alerts.alert_summary())


@app.get("/api/news")
def api_news():
    q = request.args.get("q", "HDFCBANK")
    try:
        items = fetch_news(q, cache=_cache)
        return jsonify({"query": q, "count": len(items),
                        "empty": len(items) == 0,
                        "items": [{"title": i.title, "link": i.link,
                                   "pub_date": i.pub_date,
                                   "source": i.source} for i in items]})
    except ConnectionError as e:
        return jsonify({"query": q, "error": str(e)}), 502


@app.get("/news")
def news_page():
    q = request.args.get("q", "HDFCBANK")
    try:
        items = fetch_news(q, cache=_cache)
    except ConnectionError:
        return page("Why it moved", f"news feed error for {q}", "/news",
                    "<div class='card'><p>Feed unavailable — "
                    "try again later. Nothing fabricated.</p></div>")
    from finance_mcp.evidence import summarize
    sym = q if "." in q or q.startswith("^") else q + ".NS"
    brief = summarize(
        sym, lambda s: 0.0,
        lambda s: hist.series(s, days=2),
        lambda query: items,
        lambda: hist.series("^NSEI", days=2))
    known = [r.instrument.upper() for r in _ledger.all()]
    known += [s.split(".")[0].upper()
              for s in load_universe().get("stocks", [])]
    known = sorted(set(known), key=len, reverse=True)

    def _tags(title: str) -> str:
        t = title.upper()
        hits = [k for k in known if k and len(k) >= 4 and k in t]
        return "".join(f" <span class='badge b-blue'>→ {h}</span>"
                       for h in hits[:3])

    cards = "".join(
        f"<div class='card'><b>{i.title}</b>{_tags(i.title)}"
        f"<div class='s'>{i.source} · {i.pub_date} · "
        f"<a href='{i.link}'>open</a></div></div>" for i in items)
    return page("Why it moved", f"{len(items)} live headlines for {q}",
                "/news",
                (f"<form class='card' method='get'>"
                 f"<label>Query<input name='q' value='{q}'></label>"
                 f"<button>Search</button></form>"
                 f"<div class='card'><div class='k'>Evidence brief — {sym}</div>"
                 f"<p>{brief['lede']}</p></div>{cards}"
                 or "<div class='card'><p>No headlines — news_empty flag set."
                 "</p></div>"))


@app.get("/api/evidence")
def api_evidence():
    from finance_mcp.evidence import summarize
    q = request.args.get("q", "HDFCBANK")
    sym = q if "." in q or q.startswith("^") else q + ".NS"
    try:
        items = fetch_news(q, cache=_cache)
    except ConnectionError:
        items = []
    return jsonify(summarize(
        sym, lambda s: 0.0,
        lambda s: hist.series(s, days=2),
        lambda query: items,
        lambda: hist.series("^NSEI", days=2)))


def _verdict(buy_low: float, buy_high: float, invalidation: float,
               live: float | None) -> str:
    """Buy-now/readiness badge from live price vs plan. No price, no verdict."""
    if live is None:
        return _badge("no live price", "grey")
    if live < invalidation:
        return _badge("thesis broken — stay out", "red")
    if buy_low <= live <= buy_high:
        return _badge("in buy zone — actionable", "green")
    if live < buy_low:
        return _badge("above zone — wait for dip", "amber")
    return _badge("above zone — chasing", "amber")


@app.get("/decision")
def decision_page():
    tid = request.args.get("thesis_id", "")
    rows = {r.thesis_id: r for r in _ledger.all()}
    if not tid or tid not in rows:
        opts = "".join(f"<option>{r.thesis_id[:14]}… {r.instrument}</option>"
                        for r in _ledger.all())
        ids = [r.thesis_id for r in _ledger.all()]
        links = "".join(
            f"<li><a href='/decision?thesis_id={i}'>{i[:14]}…</a></li>"
            for i in ids)
        return page("Decision centre", "pick a thesis for its decision card",
                    "/decision",
                    f"<div class='card'><ul>{links or 'No theses yet.'}"
                    f"</ul></div>")
    r = rows[tid]
    ranked = [c for c in _ranking.all_ranked() if c.thesis_id == tid]
    comp = (f"{round(ranked[0].composite_score, 3)} "
            f"{_alert_badge(ranked[0].alert_level)}" if ranked
            else "not ranked yet")
    live = None
    try:
        live, _, _ = fetch_quote(r.instrument + ".NS", cache=_cache)
    except (ConnectionError, ValueError):
        try:
            live, _, _ = fetch_quote(r.instrument, cache=_cache)
        except (ConnectionError, ValueError):
            live = None
    verdict = _verdict(float(r.buy_low), float(r.buy_high),
                       float(r.invalidation), live)
    return page(f"Decision — {r.instrument}", f"thesis {tid[:14]}…",
                "/decision",
                "<div class='grid'>"
                f"<div class='card'><div class='k'>Live price</div>"
                f"<div class='v'>{live if live is not None else '—'}</div>"
                f"<div class='s'>{verdict}</div></div>"
                f"<div class='card'><div class='k'>Entry zone</div>"
                f"<div class='v'>{r.buy_low}–{r.buy_high}</div>"
                f"<div class='s'>invalidation {r.invalidation} · "
                f"downside {r.expected_down_pct}%</div></div>"
                f"<div class='card'><div class='k'>Target</div>"
                f"<div class='v'>{r.target_low}–{r.target_high}</div>"
                f"<div class='s'>R:R {r.risk_reward} · size {r.position_size}%"
                f"</div></div>"
                f"<div class='card'><div class='k'>Conviction</div>"
                f"<div class='v'>{r.confidence_bucket}</div>"
                f"<div class='s'>composite {comp}</div></div>"
                f"<div class='card'><div class='k'>Outcome</div>"
                f"<div class='v'>{_outcome_badge(r.outcome)}</div>"
                f"<div class='s'>{r.drivers or 'no drivers recorded'}</div>"
                f"</div></div>")


def _record_table() -> str:
    resolved = _ledger.resolved()
    trs = "".join(
        f"<tr><td><b>{r.instrument}</b></td><td>{r.date_filed}</td>"
        f"<td>{_outcome_badge(r.outcome)}</td>"
        f"<td>{r.actual_return if r.actual_return is not None else '—'}</td>"
        f"<td>{r.resolution_date or '—'}</td></tr>"
        for r in resolved)
    return (f"<table><tr><th>Instrument</th><th>Filed</th><th>Outcome</th>"
            f"<th>Return %</th><th>Resolved</th></tr>"
            f"{trs or '<tr><td colspan=5>No resolved theses yet</td></tr>'}</table>")


def _dur_row(base: str, extra: str = "") -> str:
    import datetime as _dt
    ytd = (_dt.date.today() - _dt.date(_dt.date.today().year, 1, 1)).days
    btns = "".join(
        f"<a href='{base}?{extra}days={d}'><code>{label}</code></a> "
        for label, d in [("1W", 7), ("1M", 30), ("3M", 90), ("6M", 180),
                         ("YTD", ytd), ("1Y", 365), ("MAX", 9999)])
    return (f"<p class='sub'>Durations: {btns}</p>"
            f"<form class='card' method='get' action='{base}'>"
            f"<label>Custom days<input name='days' value='90'>"
            f"</label><button>Apply</button></form>")


def _all_perf(days: int) -> str:
    seen = []
    for r in _ledger.all():
        key = (r.instrument if not str(r.instrument).startswith("NAV:")
               else f"NAV:{str(r.instrument).split(':')[-1]}")
        if key not in seen:
            seen.append(key)
    for s in load_universe().get("stocks", []):
        if s not in seen:
            seen.append(s)
    for c in load_universe().get("schemes", []):
        if f"NAV:{c}" not in seen:
            seen.append(f"NAV:{c}")
    trs = ""
    for key in seen:
        st = hist.stats(key, days=days)
        if not st.get("available"):
            trs += (f"<tr><td><b>{key}</b></td><td colspan=4>"
                    f"no history yet</td></tr>")
            continue
        trs += (f"<tr><td><b>{key}</b></td>"
                f"<td>{st['total_pct']:+.1f}%</td>"
                f"<td>{st['cagr_pct']:+.1f}%</td>"
                f"<td>{st['max_dd_pct']:.1f}%</td>"
                f"<td><a href='/charts?symbol={key}&days={days}'>chart</a></td></tr>")
    return (f"<table><tr><th>Instrument</th><th>Return</th><th>CAGR</th>"
            f"<th>Max DD</th><th>Go</th></tr>{trs}</table>")


@app.get("/performance")
def performance_page():
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    days = int(request.args.get("days", "365"))
    bars = hist.series(symbol, days=days)
    if len(bars) < 2:
        try:
            hist.backfill(symbol)
            bars = hist.series(symbol, days=days)
        except Exception:
            pass
    nbars = hist.series("^NSEI", days=days)
    if len(nbars) < 2:
        try:
            hist.backfill("^NSEI")
            nbars = hist.series("^NSEI", days=days)
        except Exception:
            pass
    st = hist.stats(symbol, days=days, benchmark=nbars or None)
    overlay = {}
    if bars:
        overlay[f"{symbol}"] = bars
    if nbars:
        overlay["NIFTY 50"] = nbars
    if not st.get("available"):
        body = "<div class='card'><p>No history — nothing to analyze.</p></div>"
    else:
        body = (
            "<div class='grid'>"
            f"<div class='card'><div class='k'>Total return</div>"
            f"<div class='v'>{st['total_pct']:+.1f}%</div>"
            f"<div class='s'>{st['bars']} bars · {st['span_days']} days</div></div>"
            f"<div class='card'><div class='k'>CAGR</div>"
            f"<div class='v'>{st['cagr_pct']:+.1f}%</div>"
            f"<div class='s'>annualized by actual span</div></div>"
            f"<div class='card'><div class='k'>Alpha vs NIFTY</div>"
            f"<div class='v'>{st['alpha_vs_bench'] if st['alpha_vs_bench'] is not None else '—'}"
            f"{'%' if st['alpha_vs_bench'] is not None else ''}</div></div>"
            f"<div class='card'><div class='k'>Max drawdown</div>"
            f"<div class='v'>{st['max_dd_pct']:.1f}%</div>"
            f"<div class='s'>best {st['best_month']} · worst {st['worst_month']}</div></div>"
            "</div><br>" + _svg_multi(overlay))
    return page("Performance", f"{symbol} · growth vs NIFTY benchmark",
                "/performance",
                f"<form class='card' method='get'>"
                f"<label>Symbol<input name='symbol' value='{symbol}'></label>"
                f"<label>Days<input name='days' value='{days}'></label>"
                f"<button>Analyze</button></form>"
                f"{_dur_row('/performance', f'symbol={symbol}&')}{body}"
                f"<h3>All predicted stocks & MFs ({days}d)</h3>{_all_perf(days)}"
                f"<h3>Your record</h3>{_record_table()}")


@app.get("/leaderboard")
def leaderboard_page():
    by: dict[str, dict] = {}
    for r in _ledger.resolved():
        d = by.setdefault(r.instrument, {"n": 0, "hits": 0, "rets": []})
        d["n"] += 1
        if r.outcome in ("HIT", "HIT(early)"):
            d["hits"] += 1
        if r.actual_return is not None:
            d["rets"].append(float(r.actual_return))
    rows = sorted(by.items(), key=lambda kv: kv[1]["hits"] / kv[1]["n"],
                  reverse=True)
    trs = "".join(
        f"<tr><td><b>{inst}</b></td><td>{d['n']}</td>"
        f"<td>{round(d['hits'] / d['n'] * 100, 1)}%</td>"
        f"<td>{round(sum(d['rets']) / len(d['rets']), 2) if d['rets'] else '—'}</td></tr>"
        for inst, d in rows)
    return page("Leaderboard", "your calls by instrument",
                "/leaderboard",
                f"<table><tr><th>Instrument</th><th>Calls</th><th>Hit-rate</th>"
                f"<th>Avg return %</th></tr>{trs or '<tr><td colspan=4>Nothing resolved yet — resolve a thesis first</td></tr>'}</table>"
                f"<h3>Funds</h3>{_fund_board(request.args.get('cat', 'flexi cap'), int(request.args.get('days', '365')))}")


def _fund_board(cat: str, days: int) -> str:
    from finance_mcp import screener
    if cat == "stocks":
        rows = []
        for s in load_universe().get("stocks", []):
            w = hist.window_return(s, days)
            if w["available"]:
                rows.append({"name": s, "code": s, "ret": w["ret_pct"]})
        nav_link = "charts?symbol="
    else:
        try:
            schemes = screener.mf_search(cat)[:12]
        except ConnectionError:
            return "<div class='card'><p>Scheme list unavailable.</p></div>"
        rows = []
        for s in schemes:
            code = int(s["schemeCode"])
            bars = hist.series(f"NAV:{code}")
            if len(bars) < 5:
                try:
                    hist.backfill_nav(code, max_bars=min(days + 60, 800))
                    bars = hist.series(f"NAV:{code}")
                except Exception:
                    continue
            w = hist.window_return(f"NAV:{code}", days)
            if w["available"]:
                rows.append({"name": s["schemeName"], "code": code,
                             "ret": w["ret_pct"]})
        nav_link = "charts?symbol=NAV:"
    if not rows:
        return "<div class='card'><p>No histories for this duration yet.</p></div>"
    rows.sort(key=lambda f: f["ret"], reverse=True)
    mean = round(sum(f["ret"] for f in rows) / len(rows), 1)
    top = "".join(
        f"<tr><td>#{i + 1}</td><td><b>{str(f['name'])[:45]}</b></td>"
        f"<td>{f['ret']:+.1f}%</td><td>{f['ret'] - mean:+.1f}%</td>"
        f"<td><a href='/{nav_link}{f['code']}'>chart</a></td></tr>"
        for i, f in enumerate(rows[:5]))
    bot = "".join(
        f"<tr><td>#{i + 1}</td><td><b>{str(f['name'])[:45]}</b></td>"
        f"<td>{f['ret']:+.1f}%</td><td>{f['ret'] - mean:+.1f}%</td></tr>"
        for i, f in enumerate(rows[-5:][::-1]))
    cats = " ".join(
        f"<a href='/leaderboard?cat={c}&days={days}'><code>{c}</code></a>"
        for c in ["flexi cap", "large cap", "mid cap", "small cap",
                  "elss", "index", "hybrid", "debt", "stocks"])
    durs = " ".join(
        f"<a href='/leaderboard?cat={cat}&days={d}'><code>{label}</code></a>"
        for label, d in [("1M", 30), ("3M", 90), ("1Y", 365),
                         ("3Y", 1095), ("5Y", 1825)])
    return (f"<form class='card' method='get'>"
            f"<label>Category<input name='cat' value='{cat}'></label>"
            f"<label>Custom days<input name='days' value='{days}'></label>"
            f"<button>Rank</button> <span class='sub'>{cats}</span></form>"
            f"<p class='sub'>Durations: {durs} · category mean {mean:+.1f}% · "
            f"{len(rows)} ranked · first load backfills, then cached.</p>"
            f"<h3>Top 5 ({cat})</h3><table><tr><th>#</th><th>Name</th>"
            f"<th>Return</th><th>vs cat.</th><th>Go</th></tr>{top}</table><br>"
            f"<h3>Bottom 5 ({cat})</h3><table><tr><th>#</th><th>Name</th>"
            f"<th>Return</th><th>vs cat.</th></tr>{bot}</table>")


@app.get("/backtest")
def backtest_page():
    return page("Backtest", "replay historical signals through the engine",
                "/backtest",
                "<form class='card' method='post' action='/backtest_run'>"
                "<label>Paste signals JSON "
                "(list of timestamp/instrument/factor_snapshot/actual_hit)"
                "<input name='signals'></label>"
                "<button>Run</button></form>"
                "<div class='card'><div class='k'>API</div>"
                "<p>POST <code>/api/backtest_run</code> with "
                "<code>{\"signals\": [...]}</code> → hit-rate, Brier, "
                "per-factor ablation.</p></div>")


@app.post("/backtest_run")
def backtest_run_page():
    import json as _json
    d = request.get_json(force=True) if request.is_json else request.form
    try:
        raw = d.get("signals", "[]")
        signals = _json.loads(raw) if isinstance(raw, str) else raw
        _backtest.load([BacktestSignal(timestamp=s["timestamp"],
                                       instrument=s["instrument"],
                                       factor_snapshot=s["factor_snapshot"],
                                       actual_hit=s["actual_hit"],
                                       magnitude_error=s.get("magnitude_error"))
                        for s in signals])
        r = _backtest.run()
        abl = "".join(
            f"<tr><td><b>{k}</b></td>"
            f"<td>{v:+.2f} pts</td>"
            f"<td>{'helps' if v > 0 else ('hurts' if v < 0 else 'neutral')}</td></tr>"
            for k, v in sorted(r.per_factor_ablation.items(),
                               key=lambda kv: -kv[1]))
        body = (
            "<div class='grid'>"
            f"<div class='card'><div class='k'>Hit-rate</div>"
            f"<div class='v'>{round(r.hit_rate, 1)}%</div>"
            f"<div class='s'>{r.total} signals replayed</div></div>"
            f"<div class='card'><div class='k'>Brier</div>"
            f"<div class='v'>{round(r.brier_score, 4)}</div></div>"
            f"<div class='card'><div class='k'>Magnitude RMSE</div>"
            f"<div class='v'>{round(r.magnitude_rmse, 4)}</div></div>"
            "</div><br>"
            f"<h3>Ablation — what each factor adds</h3>"
            f"<table><tr><th>Factor</th><th>Lift</th><th>Verdict</th></tr>"
            f"{abl}</table>"
            f"<p class='sub'>Lift = hit-rate change with the factor removed. "
            f"Positive earns weight; gates n≥20/n≥50 apply.</p>")
    except (ValueError, KeyError) as e:
        body = f"<div class='card'><p>Bad signals JSON: {e}</p></div>"
    if request.is_json:
        return jsonify({"total": r.total,
                        "hit_rate": round(r.hit_rate, 1),
                        "per_factor_ablation": r.per_factor_ablation})
    return page("Backtest result", "history replay, no lookahead",
                "/backtest", body
                + "<p><a href='/backtest'>Run another</a></p>")


@app.get("/calendar")
def calendar_page():
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    rows: list[str] = []
    try:
        import yfinance as yf
        cal = yf.Ticker(symbol).calendar
        items = (cal.to_dict() if hasattr(cal, "to_dict") else dict(cal or {}))
        rows = [f"<tr><td><b>{k}</b></td><td>{v}</td></tr>"
                for k, v in list(items.items())[:10]]
    except Exception:
        rows = []
    body = (f"<table><tr><th>Event</th><th>Date/value</th></tr>{''.join(rows)}</table>"
            if rows else
            "<div class='card'><p>No calendar data — feed empty, "
            "nothing fabricated. Try another symbol.</p></div>")
    return page("Calendar", f"earnings & events for {symbol}", "/calendar",
                f"<form class='card' method='get'>"
                f"<label>Symbol<input name='symbol' value='{symbol}'>"
                f"</label><button>Load</button></form>{body}")


@app.get("/plan")
def plan_page():
    items = [
        ("Phase 2", "Breadth (#17), con-call summaries, CG/XIRR, peer compare"),
        ("Phase 3", "Seasonality (#18), F&O sentiment gauge, broker sync, Telegram sink"),
        ("ML policy", "Candidate #19 only at n≈100+, judged by the same ablation gate"),
        ("Storage", "Flat files hold; SQLite if queries ever hurt — never PostgreSQL here"),
    ]
    cards = "".join(f"<div class='card'><div class='k'>{k}</div><p>{v}</p></div>"
                    for k, v in items)
    return page("Planned features", "roadmap from the architecture doc",
                "/plan", f"<div class='grid'>{cards}</div>")


@app.get("/alerts")
def alerts_page():
    from finance_mcp import useralerts as ual
    store = ual.load_rules()
    rules = "".join(
        f"<tr><td><code>{r['id']}</code></td><td>{r['kind']}</td>"
        f"<td>{r.get('symbol', '')}</td><td>{r.get('level', '')}</td>"
        f"<td>{r.get('note', '')}</td></tr>" for r in store["rules"])
    fired = "".join(
        f"<tr><td>{f['day']}</td><td>{f['message']}</td></tr>"
        for f in store["fired"][-10:][::-1])
    s = _alerts.alert_summary()
    by = s.get("by_severity", {})
    return page("Alerts", "your rules + engine thresholds",
                "/alerts",
                f"<form class='card' method='post' action='/api/alert_rules'>"
                f"<label>Kind: price_below / price_above / daymove / event"
                f"<input name='kind' value='price_below'></label>"
                f"<label>Symbol (empty for event)<input name='symbol'></label>"
                f"<label>Level (price, ±% for daymove, YYYY-MM-DD for event)"
                f"<input name='level'></label>"
                f"<label>Note<input name='note'></label>"
                f"<button>Arm rule</button></form>"
                f"<table><tr><th>ID</th><th>Kind</th><th>Symbol</th>"
                f"<th>Level</th><th>Note</th></tr>"
                f"{rules or '<tr><td colspan=5>No rules armed.</td></tr>'}</table><br>"
                f"<table><tr><th>Day</th><th>Fired</th></tr>"
                f"{fired or '<tr><td colspan=2>Nothing fired yet.</td></tr>'}</table><br>"
                "<div class='grid'>"
                f"<div class='card'><div class='k'>Engine pending</div>"
                f"<div class='v'>{s.get('pending', 0)}</div></div>"
                f"<div class='card'><div class='k'>Urgent</div>"
                f"<div class='v'>{by.get('urgent', 0)}</div></div>"
                f"<div class='card'><div class='k'>Alert</div>"
                f"<div class='v'>{by.get('alert', 0)}</div></div>"
                f"<div class='card'><div class='k'>Watch</div>"
                f"<div class='v'>{by.get('watch', 0)}</div></div></div>")


@app.post("/api/alert_rules")
def api_alert_rules():
    from finance_mcp import useralerts as ual
    d = request.get_json(force=True) if request.is_json else request.form
    store = ual.load_rules()
    if d.get("action") == "remove":
        ok = ual.remove_rule(store, str(d.get("id", "")))
        out = {"ok": ok}
    else:
        try:
            lv = d.get("level", "")
            try:
                lv = float(lv)
            except (ValueError, TypeError):
                lv = str(lv)
            rule = ual.add_rule(
                store, str(d.get("kind", "")), str(d.get("symbol", "")),
                lv, str(d.get("note", "")))
            out = {"ok": True, "rule": rule}
        except ValueError as e:
            out = {"error": str(e)}
    ual.save_store(store)
    if request.is_json:
        return jsonify(out)
    return page("Alert rule", "saved", "/alerts",
                f"<div class='card'><p>{out}</p>"
                f"<p><a href='/alerts'>Back to alerts</a></p></div>")


@app.post("/api/score_thesis")
def api_score():
    d = request.get_json(force=True)
    try:
        _scorer.record(ScoredCall(thesis_id=d["thesis_id"],
                                  confidence_raw=65.0,
                                  confidence_bucket="moderate",
                                  hit=d["hit"]))
        _scorer.add_resolution(d["thesis_id"], d["hit"],
                               d.get("magnitude_error"))
        return jsonify({"ok": True, "hit_rate": _scorer.hit_rate()})
    except KeyError as e:
        return jsonify({"error": str(e)}), 400


@app.post("/api/backtest_run")
def api_backtest():
    d = request.get_json(force=True)
    _backtest.load([BacktestSignal(timestamp=s["timestamp"],
                                   instrument=s["instrument"],
                                   factor_snapshot=s["factor_snapshot"],
                                   actual_hit=s["actual_hit"],
                                   magnitude_error=s.get("magnitude_error"))
                    for s in d["signals"]])
    r = _backtest.run()
    return jsonify({"total": r.total,
                    "hit_rate": round(r.hit_rate, 1),
                    "brier": round(r.brier_score, 4),
                    "by_instrument": r.by_instrument,
                    "per_factor_ablation": r.per_factor_ablation})


@app.get("/api/universe")
def api_universe():
    return jsonify(load_universe())


@app.post("/api/universe")
def api_universe_edit():
    d = request.get_json(force=True) if request.is_json else request.form
    action, kind = d.get("action", ""), d.get("kind", "stock")
    value = str(d.get("value", ""))
    uni = load_universe()
    ok = (add_symbol if action == "add" else remove_symbol)(uni, kind, value) \
        if action in ("add", "remove") else False
    if ok:
        save_universe(uni)
    if request.is_json:
        return jsonify({"ok": ok, "universe": uni})
    return page("Universe", "updated" if ok else "no change", "/poll",
                f"<div class='card'><p>{'Saved.' if ok else 'Nothing changed (duplicate/unknown?).'}</p>"
                f"<p><a href='/poll'>Back to Monitor</a></p></div>")


@app.post("/api/poll")
def api_poll():
    rep = _poller.poll_once()
    return jsonify({"stocks_ok": rep.stocks_ok, "stocks_err": rep.stocks_err,
                    "schemes_ok": rep.schemes_ok,
                    "schemes_err": rep.schemes_err,
                    "alerts_fired": rep.alerts_fired,
                    "errors": rep.errors, "polls": _poller.polls})


@app.get("/poll")
def poll_page():
    uni = load_universe()
    rep = _poller.last
    stocks = "".join(f"<tr><td><b>{s}</b></td></tr>"
                     for s in uni.get("stocks", []))
    schemes = "".join(f"<tr><td><b>{c}</b></td></tr>"
                      for c in uni.get("schemes", []))
    status = ("<div class='grid'>"
              f"<div class='card'><div class='k'>Last poll</div>"
              f"<div class='v'>{rep.stocks_ok + rep.schemes_ok}/{rep.stocks_ok + rep.schemes_ok + rep.stocks_err + rep.schemes_err}</div>"
              f"<div class='s'>ok / total · alerts fired {rep.alerts_fired} · poll #{_poller.polls}</div></div>"
              f"<div class='card'><div class='k'>Interval</div>"
              f"<div class='v'>{uni.get('poll_interval_s', 900)}s</div>"
              f"<div class='s'>daemon thread · edit watchlist.json to change universe</div></div></div>"
              + ("".join(f"<div class='card'><div class='k'>Error</div><p>{e}</p></div>" for e in rep.errors)
                 if rep.errors else "")
              ) if rep else ("<div class='card'><p>No poll yet — "
                             "press Poll now.</p></div>")
    return page("Monitor", "scheduled universe refresh + alert re-check",
                "/poll",
                f"<form class='card' method='post' action='/api/poll'>"
                f"<button>Poll now</button></form>"
                f"<form class='card' method='post' action='/api/universe'>"
                f"<label>Kind (stock/scheme)<input name='kind' value='stock'>"
                f"</label><label>Value (e.g. TCS.NS or 119051)"
                f"<input name='value'></label>"
                f"<label>Action (add/remove)<input name='action' value='add'>"
                f"</label><button>Update universe</button></form>{status}"
                f"<table><tr><th>Stocks</th></tr>{stocks}</table><br>"
                f"<table><tr><th>MF schemes</th></tr>{schemes}</table>")


_PALETTE = ["#1f6feb", "#0e9f6e", "#c27803", "#e02424"]


def _svg_multi(series: dict[str, list[dict]], w: int = 640,
               h: int = 240) -> str:
    valid = {s: b for s, b in series.items() if len(b) >= 2}
    if not valid:
        return "<div class='card'><p>Not enough history yet — polls append one bar per day.</p></div>"
    pad = 34
    lines, legend = [], []
    for i, (s, bars) in enumerate(valid.items()):
        closes = [b["close"] for b in bars]
        base = closes[0] or 1.0
        pcts = [(c - base) / base * 100 for c in closes]
        lo, hi = min(pcts), max(pcts)
        span = (hi - lo) or 1.0
        pts = " ".join(
            f"{pad + j * (w - 2 * pad) / (len(bars) - 1):.1f},"
            f"{h - pad - (p - lo) / span * (h - 2 * pad):.1f}"
            for j, p in enumerate(pcts))
        color = _PALETTE[i % len(_PALETTE)]
        lines.append(f"<polyline points='{pts}' fill='none' "
                     f"stroke='{color}' stroke-width='2'/>")
        legend.append(
            f"<span style='color:{color}'>●</span> {s} "
            f"{pcts[-1]:+.1f}% ({bars[0]['date']}→{bars[-1]['date']})")
    return (
        "<div class='card'><div class='k'>rebased % · first bar = 0</div>"
        f"<svg viewBox='0 0 {w} {h}' style='width:100%'>"
        f"{''.join(lines)}</svg>"
        f"<div class='s'>{' &nbsp; '.join(legend)}</div></div>")


def _svg(bars: list[dict], w: int = 640, h: int = 240) -> str:
    if len(bars) < 2:
        return "<div class='card'><p>Not enough history yet — polls append one bar per day.</p></div>"
    closes = [b["close"] for b in bars]
    lo, hi = min(closes), max(closes)
    span = (hi - lo) or 1.0
    pad = 30
    pts = " ".join(
        f"{pad + i * (w - 2 * pad) / (len(bars) - 1):.1f},"
        f"{h - pad - (c - lo) / span * (h - 2 * pad):.1f}"
        for i, c in enumerate(closes))
    last = closes[-1]
    chg = (last - closes[0]) / closes[0] * 100 if closes[0] else 0.0
    color = "#0e9f6e" if chg >= 0 else "#e02424"
    return (
        f"<div class='card'><div class='k'>{bars[0]['date']} → "
        f"{bars[-1]['date']} · {len(bars)} bars · "
        f"<span style='color:{color}'>{chg:+.1f}%</span></div>"
        f"<svg viewBox='0 0 {w} {h}' style='width:100%'>"
        f"<polyline points='{pts}' fill='none' stroke='{color}' "
        f"stroke-width='2'/></svg>"
        f"<div class='s'>low {lo} · high {hi} · last {last}</div></div>")


@app.get("/api/history")
def api_history():
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    days = int(request.args.get("days", "90"))
    return jsonify({"symbol": symbol, "bars": hist.series(symbol, days)})


@app.post("/api/backfill")
def api_backfill():
    d = request.get_json(force=True)
    sym = d.get("symbol", "HDFCBANK.NS")
    try:
        if sym.startswith("NAV:"):
            n = hist.backfill_nav(int(sym.split(":")[1]))
        else:
            n = hist.backfill(sym)
        return jsonify({"ok": True, "bars_added": n})
    except Exception as e:
        return jsonify({"error": str(e)}), 502


def _season_block(symbol: str) -> str:
    if not symbol:
        return ""
    s = hist.seasonality(symbol)
    if not s["months"]:
        return ""
    trs = "".join(f"<tr><td><b>{m}</b></td><td>{v['avg_pct']}%</td>"
                  f"<td>n={v['n']}</td></tr>"
                  for m, v in s["months"].items())
    return (f"<br><table><tr><th>Month ({symbol})</th><th>Avg move</th>"
            f"<th>Sample</th></tr>{trs}</table>"
            f"<p class='sub'>Seasonality candidate #18 · thin samples shown as-is.</p>")


@app.get("/charts")
def charts_page():
    raw = request.args.get("symbol", "HDFCBANK.NS")
    days = int(request.args.get("days", "90"))
    symbols = [s.strip().upper() for s in raw.split(",") if s.strip()][:4]
    series = {}
    for s in symbols:
        bars = hist.series(s, days=days)
        if len(bars) < 2:
            try:
                if s.startswith("NAV:"):
                    hist.backfill_nav(int(s.split(":")[1]))
                else:
                    hist.backfill(s)
                bars = hist.series(s, days=days)
            except Exception:
                pass
        if bars:
            series[s] = bars
    symq = ",".join(symbols)
    return page("Charts", "rebased % overlay · polls append, backfill fills gaps",
                "/charts",
                f"<form class='card' method='get'>"
                f"<label>Symbols, comma-separated (max 4)"
                f"<input name='symbol' value='{symq}'>"
                f"</label><label>Days<input name='days' value='{days}'></label>"
                f"<button>Load</button></form>"
                f"{_dur_row('/charts', 'symbol=' + symq + '&')}"
                f"{_svg_multi(series)}{_season_block(symbols[0] if symbols else '')}")


@app.get("/api/surveil")
def api_surveil():
    q = request.args.get("symbol", "")
    lists = _surv_lists()
    return jsonify({"symbol": q,
                    "flag": surveil.is_flagged(q, lists) if q else None,
                    "asm": sorted(lists["asm"]), "gsm": sorted(lists["gsm"]),
                    "sources": lists["sources"], "live_ok": lists["ok"]})


@app.post("/api/surveil_manual")
def api_surveil_manual():
    d = request.get_json(force=True) if request.is_json else request.form
    try:
        asm = [s.strip().upper() for s in
               str(d.get("asm", "")).replace(",", " ").split()
               if s.strip()]
        gsm = [s.strip().upper() for s in
               str(d.get("gsm", "")).replace(",", " ").split()
               if s.strip()]
        surveil.save_manual(asm, gsm)
        _surv_cache["ts"] = 0.0
        out = {"ok": True, "asm": asm, "gsm": gsm}
    except Exception as e:
        out = {"error": str(e)}
    if request.is_json:
        return jsonify(out)
    return page("Surveillance", "manual list saved", "/surveillance",
                f"<div class='card'><p>{out}</p>"
                f"<p><a href='/surveillance'>Back</a></p></div>")


@app.get("/surveillance")
def surveil_page():
    q = request.args.get("symbol", "")
    lists = _surv_lists()
    flag = surveil.is_flagged(q, lists) if q else None
    verdict = (_badge(f"{flag}-FLAGGED — theses refused", "red") if flag
               else _badge("clean", "green")) if q else ""
    asm = " ".join(f"<code>{s}</code>" for s in sorted(lists["asm"])) or "—"
    gsm = " ".join(f"<code>{s}</code>" for s in sorted(lists["gsm"])) or "—"
    src = ", ".join(f"{k}={v}" for k, v in lists["sources"].items())
    return page("Surveillance", "ASM/GSM gate · exchange fetch + manual list",
                "/surveillance",
                f"<form class='card' method='get'>"
                f"<label>Check symbol<input name='symbol' value='{q}'>"
                f"</label><button>Check</button></form>"
                f"<div class='card'><div class='k'>Verdict {q}</div>"
                f"<p>{verdict}</p><div class='s'>sources: {src}</div></div>"
                f"<div class='card'><div class='k'>ASM ({len(lists['asm'])})</div><p>{asm}</p>"
                f"<div class='k'>GSM ({len(lists['gsm'])})</div><p>{gsm}</p></div>"
                f"<form class='card' method='post' action='/api/surveil_manual'>"
                f"<label>Manual ASM (space/comma separated)<input name='asm'></label>"
                f"<label>Manual GSM<input name='gsm'></label>"
                f"<button>Save manual list</button></form>")


CUES = {"S&P 500": "^GSPC", "Brent": "BZ=F", "USD/INR": "INR=X",
        "Dollar idx": "DX-Y.NYB"}


@app.get("/api/cues")
def api_cues():
    out = []
    for name, sym in CUES.items():
        try:
            v, src, fresh = fetch_quote(sym, cache=_cache)
            try:
                hist.record(sym, float(v), src)
            except Exception:
                pass
            out.append({"name": name, "symbol": sym, "value": v,
                        "source": src, "fresh": fresh})
        except Exception as e:
            out.append({"name": name, "symbol": sym, "error": str(e)})
    return jsonify({"cues": out})


@app.get("/cues")
def cues_page():
    rows, series = [], {}
    for name, sym in CUES.items():
        try:
            v, src, _ = fetch_quote(sym, cache=_cache)
            try:
                hist.record(sym, float(v), src)
            except Exception:
                pass
            bars = hist.series(sym)
            if len(bars) < 2:
                try:
                    hist.backfill(sym)
                    bars = hist.series(sym)
                except Exception:
                    pass
            if bars:
                series[f"{name} ({sym})"] = bars
            rows.append(f"<tr><td><b>{name}</b></td><td>{sym}</td>"
                        f"<td>{v}</td><td>{src}</td></tr>")
        except Exception as e:
            rows.append(f"<tr><td><b>{name}</b></td><td>{sym}</td>"
                        f"<td colspan=2>unavailable</td></tr>")
    return page("Global cues", "US close · Brent · USD/INR · DXY · FII/DII has no free feed",
                "/cues",
                f"<table><tr><th>Cue</th><th>Symbol</th><th>Value</th>"
                f"<th>Source</th></tr>{''.join(rows)}</table><br>"
                f"{_svg_multi(series)}")


@app.get("/api/breadth")
def api_breadth():
    return jsonify(hist.breadth(load_universe().get("stocks", [])))


@app.get("/mf")
def mf_page():
    return page("MF tools", "XIRR calculator + NAV peer compare",
                "/mf",
                "<form class='card' method='post' action='/api/xirr'>"
                "<label>Flows, one per line: YYYY-MM-DD amount "
                "(negative=invest)<input name='flows' value='2024-01-01 -100000'>"
                "</label><button>Compute XIRR</button></form>"
                "<form class='card' method='get' action='/mf_peer'>"
                "<label>Scheme codes, comma-separated"
                "<input name='codes' value='119051'>"
                "</label><button>Compare</button></form>"
                "<form class='card' method='get' action='/mf_search'>"
                "<label>Search all schemes by name"
                "<input name='q' value='flexi cap'>"
                "</label><button>Search</button></form>")


@app.post("/api/xirr")
def api_xirr():
    d = request.get_json(force=True) if request.is_json else request.form
    try:
        raw = d.get("flows", "")
        if isinstance(raw, str):
            flows = []
            for line in raw.replace(";", "\n").splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    flows.append((parts[0], float(parts[1])))
        else:
            flows = [(f[0], float(f[1])) for f in raw]
        from finance_mcp.xirr import xirr
        out = {"ok": True, "xirr_pct": round(xirr(flows) * 100, 2)}
    except (ValueError, IndexError) as e:
        out = {"error": str(e)}
    if request.is_json:
        return jsonify(out)
    return page("XIRR", "annualized return", "/mf",
                f"<div class='card'><p>{out}</p>"
                f"<p><a href='/mf'>Back</a></p></div>")


@app.get("/mf_peer")
def mf_peer_page():
    codes = [c.strip() for c in
             request.args.get("codes", "119051").split(",") if c.strip()]
    series = {}
    for c in codes[:4]:
        bars = hist.series(f"NAV:{c}")
        if len(bars) < 2:
            try:
                hist.backfill_nav(int(c))
                bars = hist.series(f"NAV:{c}")
            except Exception:
                pass
        if bars:
            series[f"NAV:{c}"] = bars
    return page("MF peer compare", "rebased NAV overlay",
                "/mf",
                f"<form class='card' method='get' action='/mf_peer'>"
                f"<label>Scheme codes<input name='codes' value='{','.join(codes)}'>"
                f"</label><button>Compare</button></form>"
                f"{_svg_multi(series)}")


@app.get("/api/seasonality")
def api_seasonality():
    return jsonify(hist.seasonality(request.args.get("symbol",
                                                     "HDFCBANK.NS")))


@app.get("/api/fo")
def api_fo():
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    try:
        from finance_mcp.fo import pcr
        return jsonify(pcr(symbol))
    except Exception as e:
        return jsonify({"symbol": symbol, "available": False,
                        "error": str(e)})


@app.get("/api/concall")
def api_concall():
    from finance_mcp.concall import get_brief
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    try:
        items = fetch_news(symbol.split(".")[0], cache=_cache)
    except Exception:
        items = []
    return jsonify(get_brief(symbol, news_fn=lambda q: items))


@app.get("/concall")
def concall_page():
    from finance_mcp.concall import get_brief
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    try:
        items = fetch_news(symbol.split(".")[0], cache=_cache)
    except Exception:
        items = []
    b = get_brief(symbol, news_fn=lambda q: items)
    news = "".join(f"<div class='card'><b>{n['title']}</b>"
                   f"<div class='s'>{n['source']} · "
                   f"<a href='{n['link']}'>open</a></div></div>"
                   for n in b["news"])
    return page(f"Con-call — {symbol}", "quarterly snapshot + news (no transcripts yet)",
                "/concall",
                f"<form class='card' method='get'>"
                f"<label>Symbol<input name='symbol' value='{symbol}'>"
                f"</label><button>Load</button></form>"
                "<div class='grid'>"
                f"<div class='card'><div class='k'>Earnings date</div>"
                f"<div class='v' style='font-size:18px'>{b['earnings_date'] or '—'}</div></div>"
                f"<div class='card'><div class='k'>Revenue QoQ</div>"
                f"<div class='v'>{b['revenue_qoq_pct'] if b['revenue_qoq_pct'] is not None else '—'}{'%' if b['revenue_qoq_pct'] is not None else ''}</div></div>"
                f"<div class='card'><div class='k'>Profit QoQ</div>"
                f"<div class='v'>{b['profit_qoq_pct'] if b['profit_qoq_pct'] is not None else '—'}{'%' if b['profit_qoq_pct'] is not None else ''}</div></div>"
                "</div>" + (news or "<div class='card'><p>No related news.</p></div>"))


@app.get("/fo")
def fo_page():
    symbol = request.args.get("symbol", "HDFCBANK.NS")
    try:
        from finance_mcp.fo import pcr
        g = pcr(symbol)
    except Exception as e:
        g = {"available": False, "error": str(e)}
    if not g.get("available"):
        body = ("<div class='card'><p>No option chain — F&O gauge "
                "unavailable, nothing fabricated.</p></div>")
    else:
        badge = _badge(g["band"], "green" if "bullish" in g["band"]
                       else "red" if "bearish" in g["band"] else "grey")
        body = ("<div class='grid'>"
                f"<div class='card'><div class='k'>PCR (OI) · {g['expiry']}</div>"
                f"<div class='v'>{g['pcr_oi']}</div><div class='s'>{badge}</div></div>"
                f"<div class='card'><div class='k'>PCR (vol)</div>"
                f"<div class='v'>{g['pcr_vol']}</div>"
                f"<div class='s'>sentiment gauge only — never traded</div></div></div>")
    return page(f"F&O gauge — {symbol}", "put-call ratio, sentiment only",
                "/fo",
                f"<form class='card' method='get'>"
                f"<label>Symbol<input name='symbol' value='{symbol}'>"
                f"</label><button>Load</button></form>{body}")


@app.get("/api/screener")
def api_screener():
    from finance_mcp import screener
    top = int(request.args.get("top_n", "20"))
    board = screener.load_sweep()["board"]
    return jsonify({"as_of": screener.load_sweep()["as_of"],
                    "count": len(board), "top": board[:top]})


@app.post("/api/screener_run")
def api_screener_run():
    import datetime as _dt
    from finance_mcp import screener
    d = (request.get_json(force=True, silent=True) if request.is_json
         else request.form) or {}
    period = str(d.get("period", "1y"))
    if period not in ("3mo", "6mo", "1y", "2y"):
        period = "1y"
    try:
        syms = screener.nifty500()
        board = screener.screen(syms, period=period)
        screener.save_sweep(board, _dt.date.today().isoformat(), period)
        return jsonify({"ok": True, "screened": len(board),
                        "period": period, "top": board[:5]})
    except (ConnectionError, ValueError) as e:
        return jsonify({"error": str(e)}), 502


@app.get("/screener")
def screener_page():
    from finance_mcp import screener
    top = int(request.args.get("top_n", "20"))
    sweep = screener.load_sweep()
    trs = "".join(
        f"<tr><td>#{i + 1}</td><td><b>{r['symbol']}</b></td>"
        f"<td>{r['price']}</td><td>{r['ret_3m_pct']}%</td>"
        f"<td>{'▲' if r['above_200dma'] else ('▼' if r['above_200dma'] is False else '—')}</td>"
        f"<td>{r['screen_score']}</td>"
        f"<td><a href='/charts?symbol={r['symbol']}'>chart</a> · "
        f"<a href='/decision?thesis_id='>thesis</a></td></tr>"
        for i, r in enumerate(sweep["board"][:top]))
    return page("Screener", f"NIFTY 500 price screen · as of {sweep['as_of'] or 'never — run a sweep'} · period {sweep.get('period', '1y')}",
                "/screener",
                f"<form class='card' method='post' action='/api/screener_run'>"
                f"<label>Period<select name='period'>"
                f"<option>3mo</option><option>6mo</option>"
                f"<option selected>1y</option><option>2y</option>"
                f"</select></label> <button>Run full sweep (~1 min)</button> "
                f"<span class='sub'>one batch download, momentum + trend</span></form>"
                f"<form class='card' method='post' action='/api/promote'>"
                f"<label>Top stocks<input name='n_stocks' value='5'></label>"
                f"<label>Fund search<input name='fund_q' value='flexi cap'></label>"
                f"<label>Top funds<input name='n_mf' value='3'></label>"
                f"<button>Add leaders to Monitor</button></form>"
                f"<table><tr><th>#</th><th>Symbol</th><th>Price</th>"
                f"<th>3M %</th><th>200DMA</th><th>Score</th><th>Go</th></tr>"
                f"{trs or '<tr><td colspan=7>No sweep yet — run one.</td></tr>'}</table>"
                f"<p class='sub'>Price screen for attention only — file a thesis to score a call.</p>")


@app.get("/mf_search")
def mf_search_page():
    from finance_mcp import screener
    q = request.args.get("q", "")
    try:
        out = screener.mf_search(q) if q else []
    except ConnectionError:
        out = []
    trs = "".join(
        f"<tr><td><b>{s.get('schemeName', '')}</b></td>"
        f"<td>{s.get('schemeCode', '')}</td>"
        f"<td><a href='/charts?symbol=NAV:{s.get('schemeCode', '')}'>chart</a> · "
        f"<a href='/mf_peer?codes={s.get('schemeCode', '')}'>compare</a></td></tr>"
        for s in out)
    return page("MF search", f"{len(out)} matches for '{q}'",
                "/mf",
                f"<form class='card' method='get' action='/mf_search'>"
                f"<label>Scheme name<input name='q' value='{q}'>"
                f"</label><button>Search</button></form>"
                f"<table><tr><th>Scheme</th><th>Code</th><th>Go</th></tr>"
                f"{trs if q else '<tr><td colspan=3>Type a name to search 15,000 schemes.</td></tr>'}</table>")


def _top_brief(n_stocks: int = 10, n_mf: int = 5) -> dict:
    """Top stocks + MFs, fully enriched. Files nothing, scores nothing."""
    from finance_mcp import screener
    from finance_mcp.delivery import fetch_many
    from finance_mcp.smartmoney import check_many
    board = screener.load_sweep()["board"][:n_stocks]
    syms = [r["symbol"] for r in board]
    try:
        dlv = fetch_many(syms, cache=_cache)
    except Exception:
        dlv = {}
    try:
        sm = check_many(syms, cache=_cache)
    except Exception:
        sm = {}
    lists = _surv_lists()
    stocks = []
    for r in syms and board:
        sym, base = r["symbol"], r["symbol"].split(".")[0]
        try:
            hl = fetch_news(base, cache=_cache)[:1]
            hl = {"title": hl[0].title, "source": hl[0].source} if hl else None
        except Exception:
            hl = None
        flag = surveil.is_flagged(sym, lists)
        stocks.append({"symbol": sym, "price": r["price"],
                       "ret_3m_pct": r["ret_3m_pct"],
                       "above_200dma": r["above_200dma"],
                       "screen_score": r["screen_score"],
                       "delivery_pct": dlv.get(sym, (None, ""))[0],
                       "deal_date": sm.get(sym, ""),
                       "flag": flag, "headline": hl})
    funds = []
    try:
        seen: dict[int, str] = {}
        for q in ("flexi cap", "large cap"):
            for s in screener.mf_search(q)[:8]:
                seen.setdefault(int(s["schemeCode"]), s["schemeName"])
        for code, name in seen.items():
            try:
                bars = hist.series(f"NAV:{code}")
                if len(bars) < 30:
                    hist.backfill_nav(code, max_bars=120)
                    bars = hist.series(f"NAV:{code}")
                if len(bars) >= 30:
                    ret = ((bars[-1]["close"] - bars[0]["close"])
                           / bars[0]["close"] * 100)
                    funds.append({"code": code, "name": name,
                                  "ret_pct": round(ret, 1),
                                  "bars": len(bars),
                                  "span": f"{bars[0]['date']}→{bars[-1]['date']}"})
            except Exception:
                continue
    except Exception:
        pass
    funds.sort(key=lambda f: f["ret_pct"], reverse=True)
    return {"stocks": stocks, "funds": funds[:n_mf]}


@app.get("/api/toppers")
def api_toppers():
    return jsonify(_top_brief(
        int(request.args.get("n_stocks", "10")),
        int(request.args.get("n_mf", "5"))))


@app.get("/toppers")
def toppers_page():
    brief = _top_brief()
    srows = "".join(
        f"<tr><td><b>{s['symbol']}</b></td><td>{s['price']}</td>"
        f"<td>{s['ret_3m_pct']}%</td>"
        f"<td>{'▲' if s['above_200dma'] else ('▼' if s['above_200dma'] is False else '—')}</td>"
        f"<td>{s['delivery_pct'] if s['delivery_pct'] is not None else '—'}</td>"
        f"<td>{_badge('deal ' + s['deal_date'], 'blue') if s['deal_date'] else '—'}</td>"
        f"<td>{_badge(s['flag'] + '-FLAGGED', 'red') if s['flag'] else _badge('clean', 'green')}</td>"
        f"<td>{(s['headline']['title'][:60] + '…') if s['headline'] else '—'}</td>"
        f"<td><a href='/charts?symbol={s['symbol']}'>chart</a> · "
        f"<a href='/factors?instrument={s['symbol'].split('.')[0]}'>factors</a> · "
        f"<a href='/thesis?instrument={s['symbol'].split('.')[0]}'>file</a></td></tr>"
        for s in brief["stocks"])
    frows = "".join(
        f"<tr><td><b>{f['name'][:45]}</b></td><td>{f['code']}</td>"
        f"<td>{f['ret_pct']}%</td><td>{f['span']} ({f['bars']} bars)</td>"
        f"<td><a href='/charts?symbol=NAV:{f['code']}'>chart</a> · "
        f"<a href='/mf_peer?codes={f['code']}'>compare</a></td></tr>"
        for f in brief["funds"])
    return page("Top performers", "auto-briefed from the sweep · files nothing, scores nothing",
                "/toppers",
                f"<h3>Stocks</h3><table><tr><th>Symbol</th><th>Price</th>"
                f"<th>3M %</th><th>200DMA</th><th>Deliv %</th><th>Deals</th>"
                f"<th>Gate</th><th>Headline</th><th>Go</th></tr>"
                f"{srows or '<tr><td colspan=9>Run a sweep first.</td></tr>'}</table><br>"
                f"<h3>Mutual funds</h3><table><tr><th>Scheme</th><th>Code</th>"
                f"<th>Return %</th><th>Span</th><th>Go</th></tr>"
                f"{frows or '<tr><td colspan=5>No fund histories yet.</td></tr>'}</table>"
                f"<p class='sub'>A brief, not advice. File a thesis to put any of these on your measured record.</p>")


def _auto_picks(n_stocks: int = 5, n_mf: int = 3) -> dict:
    from finance_mcp import screener
    from finance_mcp.delivery import fetch_many
    from finance_mcp.smartmoney import check_many
    from finance_mcp.picks import workup, propose_plan
    board = screener.load_sweep()["board"][:n_stocks]
    syms = [r["symbol"] for r in board]
    try:
        dlv = fetch_many(syms, cache=_cache)
    except Exception:
        dlv = {}
    try:
        sm = check_many(syms, cache=_cache)
    except Exception:
        sm = {}
    try:
        import yfinance as yf
        nifty = yf.download("^NSEI", period="1y", progress=False,
                            auto_adjust=True)["Close"]["^NSEI"].dropna()
        regime = ("bull" if len(nifty) >= 200 and
                  nifty.iloc[-1] > nifty.rolling(200).mean().iloc[-1]
                  else "neutral")
    except Exception:
        regime = "neutral"
    lists = _surv_lists()
    b = hist.breadth(load_universe().get("stocks", []))
    b_score = round((b["ratio"] - 0.5) * 0.6, 3) if b["counted"] else 0.0
    picks = []
    for r in board:
        sym, base = r["symbol"], r["symbol"].split(".")[0]
        snap = dict(_snapshot())
        snap.update({"returns_3m": r["ret_3m_pct"],
                     "above_200dma": r["above_200dma"] is True,
                     "regime": regime, "_n": 1})
        if sym in dlv:
            snap["delivery_pct"] = dlv[sym][0]
        snap["insider_buying"] = sym in sm
        try:
            import yfinance as yf
            info = yf.Ticker(sym).info
            if info.get("trailingPE"):
                snap["pe"] = float(info["trailingPE"])
            if info.get("returnOnEquity"):
                snap["roe"] = float(info["returnOnEquity"]) * 100
        except Exception:
            pass
        w = workup(base, snap)
        try:
            live, _, _ = fetch_quote(sym, cache=_cache)
            plan = propose_plan(base, float(live), w["composite"])
            plan["live_price"] = float(live)
        except Exception:
            plan = propose_plan(base, float(r["price"]), w["composite"])
            plan["live_price"] = float(r["price"])
        flag = surveil.is_flagged(sym, lists)
        bars = hist.series(sym)
        monitored = (f"{len(bars)} bars · {bars[0]['date']}→{bars[-1]['date']}"
                     if bars else "no stored history")
        season = hist.seasonality(sym)["months"]
        import datetime as _dt
        cur = season.get(_dt.date.today().strftime("%Y-%m"))
        extra = [
            {"name": "breadth #17 (universe "
                     f"{b['advances']}↑/{b['declines']}↓)",
             "score": f"{b_score:+.3f}"},
            {"name": "seasonality #18 (this month)",
             "score": (f"{cur['avg_pct']:+.2f}% (n={cur['n']})"
                       if cur else "no data")},
        ]
        picks.append({"symbol": sym, "price": r["price"],
                      "composite": w["composite"],
                      "confidence": w["confidence"],
                      "alert_level": w["alert_level"], "factors": w["factors"],
                      "extra_factors": extra, "monitored": monitored,
                      "plan": plan, "flag": flag, "regime": regime})
    picks.sort(key=lambda p: p["composite"], reverse=True)
    from finance_mcp.picks import PLAN_RULES, FUND_RULES
    from finance_mcp.picks import fund_workup, propose_fund_plan
    funds = []
    for f in _top_brief(n_stocks, n_mf)["funds"]:
        bars = hist.series(f"NAV:{f['code']}")
        try:
            fw = fund_workup(f["code"], bars)
            plan = propose_fund_plan(f["code"], bars[-1]["close"],
                                     fw["composite"])
            plan["live_price"] = bars[-1]["close"]
        except (ValueError, IndexError):
            continue
        funds.append({**f, **fw, "plan": plan, "nav": bars[-1]["close"]})
    funds.sort(key=lambda f: f["composite"], reverse=True)
    return {"picks": picks, "funds": funds, "rules": PLAN_RULES,
            "fund_rules": FUND_RULES}


@app.get("/api/picks")
def api_picks():
    return jsonify(_auto_picks(
        int(request.args.get("n_stocks", "5")),
        int(request.args.get("n_mf", "3"))))


@app.post("/api/adopt")
def api_adopt():
    d = request.get_json(force=True) if request.is_json else request.form
    flag = surveil.is_flagged(str(d.get("instrument", "")), _surv_lists())
    if flag:
        out = {"error": f"{flag}-flagged: adopt refused"}
        return jsonify(out) if request.is_json else page(
            "Refused", "surveillance gate", "/picks",
            f"<div class='card'><p>{out['error']}</p></div>")
    try:
        t = capture_thesis(
            instrument=d["instrument"], direction=d.get("direction", "▲ UP"),
            buy_low=float(d["buy_low"]), buy_high=float(d["buy_high"]),
            target_low=float(d["target_low"]),
            target_high=float(d["target_high"]),
            hold_duration=d.get("hold_duration", "6M"),
            invalidation=float(d["invalidation"]),
            confidence_bucket=d.get("confidence_bucket", "moderate"),
            drivers="adopted-pick", evidence=d.get("evidence", ""),
            current_price=float(d["current_price"]) if d.get("current_price") else None)
        tid = _ledger.append(t)
        out = {"ok": True, "thesis_id": tid}
    except (ValueError, KeyError) as e:
        out = {"error": str(e)}
    if request.is_json:
        return jsonify(out)
    return page("Adopted", "pick filed to your measured record", "/picks",
                f"<div class='card'><p>{out}</p>"
                f"<p><a href='/ledger'>View ledger</a></p></div>")


@app.get("/picks")
def picks_page():
    brief = _auto_picks()
    legend = (
        "<div class='card'><div class='k'>How to read this</div>"
        "<p><b>Size</b> = % of capital to risk (from R:R math — e.g. 1.5 "
        "means risk 1.5% of capital). <b>Live</b> = current market price, "
        "fetched on this load. <b>Composite</b> = blended 18-factor score "
        "(−1…+1, higher is stronger). <b>Moderate/low</b> = confidence band "
        "from the composite (≥0.4 high, ≥0.25 moderate). "
        "<b>Clean</b> = not on any ASM/GSM surveillance list.</p>"
        "<p><b>Hold</b> = how long the call stays valid (stocks 6M, funds "
        "1Y). <b>Review by</b> = exit-or-review date. The target has no "
        "promised date — it is a level; the call lives until hold end, "
        "invalidation, or target, whichever comes first.</p>"
        "<p><b>Monitored</b> = stored history behind this pick (grows with "
        "every poll). Picks are NOT for today only — they stay valid "
        "through the hold window and recompute fresh on every load.</p>"
        "</div><br>")
    cards = ""
    for i, p in enumerate(brief["picks"]):
        frows = "".join(
            f"<tr><td>{f['name']}</td><td>{f['score']:+.3f}</td></tr>"
            for f in p["factors"])
        extra = "".join(
            f"<tr><td>{r['name']}</td><td>{r['score']}</td></tr>"
            for r in p.get("extra_factors", []))
        pl = p["plan"]
        gate = (_badge(p["flag"] + "-FLAGGED", "red") if p["flag"]
                else _badge("clean", "green"))
        conf = _badge(p["confidence"], "green" if p["confidence"] == "high"
                      else "amber" if p["confidence"] == "moderate" else "grey")
        adopt = "".join(
            f"<input type='hidden' name='{k}' value='{v}'>"
            for k, v in
            [("instrument", p["symbol"]),
             ("buy_low", pl["buy_low"]), ("buy_high", pl["buy_high"]),
             ("target_low", pl["target_low"]),
             ("target_high", pl["target_high"]),
             ("invalidation", pl["invalidation"]),
             ("confidence_bucket", pl["confidence_bucket"]),
             ("current_price", pl["live_price"])])
        cards += (
            f"<div class='card'><div class='k'>#{i + 1} {p['symbol']} · "
            f"composite {p['composite']} {conf} {gate}</div>"
            f"<p>Live {pl['live_price']} · Buy {pl['buy_low']}–{pl['buy_high']} · "
            f"Target {pl['target_low']}–{pl['target_high']} · "
            f"Stop {pl['invalidation']} · R:R {pl['risk_reward']} · "
            f"Size {pl['position_size']}%</p>"
            f"<p>Hold {pl['hold_duration']} · Review by {pl['review_by']} · "
            f"Monitored: {p['monitored']}</p>"
            f"<details><summary>All 18 factors + total score</summary>"
            f"<table><tr><th>Factor</th><th>Score</th></tr>{frows}{extra}"
            f"<tr><td><b>TOTAL (composite)</b></td>"
            f"<td><b>{p['composite']:+.3f}</b></td></tr></table></details>"
            f"<form method='post' action='/api/adopt'>{adopt}"
            f"<button>Adopt to my record</button></form></div><br>")
    fcards = ""
    for f in brief["funds"]:
        pl = f["plan"]
        conf = _badge(pl["confidence_bucket"],
                      "green" if pl["confidence_bucket"] == "high"
                      else "amber" if pl["confidence_bucket"] == "moderate"
                      else "grey")
        adopt = "".join(
            f"<input type='hidden' name='{k}' value='{v}'>"
            for k, v in
            [("instrument", f"NAV:{f['code']}"),
             ("buy_low", pl["buy_low"]), ("buy_high", pl["buy_high"]),
             ("target_low", pl["target_low"]),
             ("target_high", pl["target_high"]),
             ("invalidation", pl["invalidation"]),
             ("confidence_bucket", pl["confidence_bucket"]),
             ("current_price", f["nav"])])
        fcards += (
            f"<div class='card'><div class='k'>{f['name'][:50]} · "
            f"composite {f['composite']} {conf}</div>"
            f"<p>NAV {f['nav']} · "
            f"Buy {pl['buy_low']}–{pl['buy_high']} · "
            f"Target {pl['target_low']}–{pl['target_high']} · "
            f"Stop {pl['invalidation']} · R:R {pl['risk_reward']} · "
            f"Size {pl['position_size']}%</p>"
            f"<p>Return {f['ret_pct']}% over {f['span']} · "
            f"Hold {pl['hold_duration']} · Review by {pl['review_by']}</p>"
            f"<form method='post' action='/api/adopt'>{adopt}"
            f"<button>Adopt to my record</button></form></div><br>")
    return page("System picks", "full workup · files nothing until you adopt",
                "/picks", legend
                + (cards or "<div class='card'><p>Run a sweep first.</p></div>")
                + "<h3>Top funds — same rules, gentler bands</h3>"
                + (fcards or "<div class='card'><p>No fund histories yet.</p></div>")
                + f"<p class='sub'>Stock rules: {brief['rules']} "
                f"Fund rules: {brief.get('fund_rules', '')}</p>")


def _hooks() -> dict:
    from finance_mcp import screener as _scr
    return {
        "scorecard": lambda: {"hit_rate": round(_scorer.hit_rate(), 1),
                              "brier": round(_scorer.brier_score(), 4),
                              "counts": _scorer.count()},
        "ledger": lambda: {"total": len(_ledger.all()),
                           "pending": len(_ledger.pending()),
                           "resolved": len(_ledger.resolved())},
        "watchlist": lambda: [{"rank": c.rank, "instrument": c.instrument}
                              for c in _ranking.watchlist(10)],
        "alerts": lambda: _alerts.alert_summary(),
        "quote": lambda s: _quote_str(s),
        "news": lambda s: fetch_news(s, cache=_cache)[:3],
        "picks": lambda: [{"symbol": r["symbol"],
                           "composite": r["screen_score"]}
                          for r in _scr.load_sweep()["board"][:5]],
        "symbols": lambda: (list(load_universe().get("stocks", []))
                            + [r.instrument for r in _ledger.all()]),
    }


def _quote_str(symbol: str) -> str:
    for key in (symbol, symbol + ".NS"):
        try:
            v, src, _ = fetch_quote(key, cache=_cache)
            return f"{v} ({src})"
        except Exception:
            continue
    return "unavailable"


@app.get("/api/ask")
def api_ask():
    from finance_mcp.qa import answer
    return jsonify(answer(request.args.get("q", ""), _hooks()))


@app.get("/ask")
def ask_page():
    from finance_mcp.qa import answer
    q = request.args.get("q", "")
    card = ""
    if q:
        a = answer(q, _hooks())
        card = (f"<div class='card'><div class='k'>{a['intent']}</div>"
                f"<p>{a['answer']}</p></div><br>")
    return page("Ask", "plain-language questions over live state (no LLM, no hallucinations)",
                "/ask",
                f"<form class='card' method='get'>"
                f"<label>Type your question<input name='q' value='{q}'>"
                f"</label><button>Ask</button></form>{card}"
                f"<div class='card'><div class='k'>Try</div>"
                f"<p>what is my hit rate · best stocks now · watchlist · "
                f"alerts · why did HDFCBANK move · ledger</p></div>")


@app.post("/api/promote")
def api_promote():
    """Add top sweep stocks + searched funds into the monitored universe."""
    from finance_mcp import screener
    from finance_mcp.poller import add_symbol
    d = request.get_json(force=True, silent=True) if request.is_json else request.form
    n_stocks = int(d.get("n_stocks", 5) or 5)
    fund_q = str(d.get("fund_q", "flexi cap"))
    n_mf = int(d.get("n_mf", 3) or 3)
    uni = load_universe()
    added_stocks, added_mf = [], []
    for r in screener.load_sweep()["board"][:n_stocks]:
        if add_symbol(uni, "stock", r["symbol"]):
            added_stocks.append(r["symbol"])
    try:
        funds = []
        for s in screener.mf_search(fund_q)[:12]:
            code = int(s["schemeCode"])
            bars = hist.series(f"NAV:{code}")
            if len(bars) < 5:
                try:
                    hist.backfill_nav(code, max_bars=120)
                    bars = hist.series(f"NAV:{code}")
                except Exception:
                    continue
            if len(bars) >= 5 and bars[0]["close"]:
                funds.append((code, (bars[-1]["close"] - bars[0]["close"])
                              / bars[0]["close"]))
        funds.sort(key=lambda f: -f[1])
        for code, _ in funds[:n_mf]:
            if add_symbol(uni, "scheme", str(code)):
                added_mf.append(code)
    except ConnectionError:
        pass
    save_universe(uni)
    out = {"ok": True, "added_stocks": added_stocks,
           "added_schemes": added_mf, "universe": uni}
    if request.is_json:
        return jsonify(out)
    return page("Monitor", "universe grown from sweep leaders", "/poll",
                f"<div class='card'><p>Added stocks: {added_stocks or '—'} · "
                f"schemes: {added_mf or '—'}</p>"
                f"<p><a href='/poll'>Back to Monitor</a> · next poll picks them up.</p></div>")


@app.get("/api/paper")
def api_paper():
    from finance_mcp import paper
    book = paper.load_book()
    prices = {}
    for pos in book["positions"]:
        if pos["status"] != "open":
            continue
        for key in (pos["instrument"], pos["instrument"] + ".NS"):
            try:
                v, _, _ = fetch_quote(key, cache=_cache)
                prices[pos["instrument"]] = float(v)
                break
            except Exception:
                continue
    return jsonify({"cash": book["cash"],
                    "equity": paper.equity(book, prices),
                    "auto_buy": book.get("auto_buy", True),
                    "positions": book["positions"]})


@app.post("/api/paper_eval")
def api_paper_eval():
    return jsonify(_paper_cycle_result())


def _paper_cycle_result() -> dict:
    from finance_mcp import paper
    uni = load_universe()
    syms = list(uni.get("stocks", []))
    try:
        from finance_mcp import screener
        syms += [r["symbol"] for r in
                 screener.load_sweep()["board"][:10]]
    except Exception:
        pass
    prices: dict[str, float] = {}
    for sym in dict.fromkeys(syms):
        try:
            v, _, _ = fetch_quote(sym, cache=_cache)
            prices[sym] = float(v)
        except Exception:
            continue
    for key, nav in _poller.last_navs.items():
        prices.setdefault(key, nav)
    for code in uni.get("schemes", []):
        key = f"NAV:{code}"
        if key not in prices:
            try:
                v, _, _ = fetch_nav(int(code), cache=_cache)
                prices[key] = float(v)
            except Exception:
                continue
    book = paper.load_book()
    paper.price_open(book, prices, _open_price)
    fills = paper.evaluate(book, prices)
    auto = []
    if book.get("auto_buy", True):
        from finance_mcp import screener
        from finance_mcp.picks import quick_picks
        try:
            fpicks, fprices = _fund_picks()
            prices.update({k: v for k, v in fprices.items()
                           if k not in prices})
            auto = paper.auto_buy(
                book, quick_picks(screener.load_sweep()["board"],
                                  prices, live=True) + fpicks, prices)
        except Exception:
            pass
    paper.save_book(book)
    return {"fills": fills, "auto_opened": [p["id"] for p in auto],
            "cash": book["cash"], "equity": paper.equity(book, prices)}


@app.post("/api/paper_open")
def api_paper_open():
    """Manual paper position (stocks + NAV:codes)."""
    from finance_mcp import paper
    d = request.get_json(force=True) if request.is_json else request.form
    book = paper.load_book()
    inst = str(d.get("instrument", "")).upper()
    try:
        if inst.startswith("NAV:"):
            v, _, _ = fetch_nav(int(inst.split(":")[1]), cache=_cache)
        else:
            v, _, _ = fetch_quote(inst, cache=_cache)
        pos = paper.open_position(
            book, inst, float(v), float(d.get("qty", 1)),
            float(d["target"]), float(d["stop"]),
            {"manual": True}, note=str(d.get("note", "")))
        paper.save_book(book)
        out = {"ok": True, "id": pos["id"], "price": float(v)}
    except (ValueError, KeyError, ConnectionError) as e:
        out = {"error": str(e)}
    return jsonify(out) if request.is_json else page(
        "Paper", "manual position", "/paper",
        f"<div class='card'><p>{out}</p>"
        f"<p><a href='/paper'>Back</a></p></div>")


@app.post("/api/paper_toggle")
def api_paper_toggle():
    from finance_mcp import paper
    book = paper.load_book()
    book["auto_buy"] = not book.get("auto_buy", True)
    paper.save_book(book)
    out = {"ok": True, "auto_buy": book["auto_buy"]}
    if request.is_json:
        return jsonify(out)
    return page("Paper", "auto-buy toggled", "/paper",
                f"<div class='card'><p>{out}</p>"
                f"<p><a href='/paper'>Back</a></p></div>")


@app.get("/paper")
def paper_page():
    from finance_mcp import paper
    book = paper.load_book()
    prices = {}
    for pos in book["positions"]:
        if pos["status"] != "open":
            continue
        for key in (pos["instrument"], pos["instrument"] + ".NS"):
            try:
                v, _, _ = fetch_quote(key, cache=_cache)
                prices[pos["instrument"]] = float(v)
                break
            except Exception:
                continue
    eq = paper.equity(book, prices)
    import datetime as _dt
    today = _dt.date.today()

    def _age(p) -> str:
        try:
            d = _dt.date.fromisoformat(str(p.get("buy_date", "")))
            n = (today - d).days
            return f"{n}d" if n >= 0 else "—"
        except ValueError:
            return "— (pre-date)"

    op = "".join(
        f"<tr><td><code>{p['id']}</code></td><td><b>{p['instrument']}</b></td>"
        f"<td>{p['qty']}</td><td>{p['buy_price']}</td>"
        f"<td>{prices.get(p['instrument'], p['buy_price'])}</td>"
        f"<td>{p['target']}</td><td>{p['stop']}</td>"
        f"<td>{_age(p)}</td>"
        f"<td>{p['snapshot'].get('composite', '—') if isinstance(p.get('snapshot'), dict) else '—'}</td></tr>"
        for p in book["positions"] if p["status"] == "open")
    cl = "".join(
        f"<tr><td><code>{p['id']}</code></td><td><b>{p['instrument']}</b></td>"
        f"<td>{_badge(p.get('outcome', ''), 'green' if p.get('outcome') == 'WIN' else 'red')}</td>"
        f"<td>{p.get('pnl', 0):+.2f}</td></tr>"
        for p in book["positions"] if p["status"] != "open")
    wins = sum(1 for p in book["positions"] if p.get("outcome") == "WIN")
    closed = [p for p in book["positions"] if p["status"] != "open"]
    return page("Paper trading", "mock loop · auto-buys in buy zones, sells at target/stop",
                "/paper",
                "<div class='grid'>"
                f"<div class='card'><div class='k'>Equity (virtual)</div>"
                f"<div class='v'>₹{eq:,.0f}</div>"
                f"<div class='s'>cash ₹{book['cash']:,.0f}</div></div>"
                f"<div class='card'><div class='k'>Win rate</div>"
                f"<div class='v'>{round(wins / len(closed) * 100, 1) if closed else 0.0}%</div>"
                f"<div class='s'>{wins}/{len(closed)} closed</div></div>"
                f"<div class='card'><div class='k'>Auto-buy</div>"
                f"<div class='v'>{'ON' if book.get('auto_buy', True) else 'OFF'}</div>"
                f"<div class='s'>top sweep → buy zone → 1.5% size</div></div>"
                "</div>"
                f"<form class='card' method='post' action='/api/paper_eval'>"
                f"<button>Run paper cycle now</button></form> "
                f"<form class='card' method='post' action='/api/paper_toggle'>"
                f"<button>Toggle auto-buy</button></form>"
                f"<form class='card' method='post' action='/api/paper_open'>"
                f"<label>Instrument (or NAV:code)<input name='instrument'></label>"
                f"<label>Qty<input name='qty' value='1'></label>"
                f"<label>Target<input name='target'></label>"
                f"<label>Stop<input name='stop'></label>"
                f"<button>Open manual position</button></form>"
                f"<h3>Open</h3><table><tr><th>ID</th><th>Instrument</th>"
                f"<th>Qty</th><th>Buy</th><th>Live</th><th>Target</th>"
                f"<th>Stop</th><th>Held</th><th>Composite</th></tr>"
                f"{op or '<tr><td colspan=9>No open positions.</td></tr>'}</table><br>"
                f"<h3>Closed (the learning record)</h3><table><tr><th>ID</th>"
                f"<th>Instrument</th><th>Outcome</th><th>P&L ₹</th></tr>"
                f"{cl or '<tr><td colspan=4>Nothing closed yet.</td></tr>'}</table>")


_versus_jobs: dict[str, dict] = {}
_governed_jobs: dict[str, dict] = {}


@app.get("/api/versus")
def api_versus():
    from finance_mcp import versus
    return jsonify(versus.score())


@app.post("/api/versus_run")
def api_versus_run():
    import threading
    import uuid
    from finance_mcp import versus
    from finance_mcp.picks import workup
    d = request.get_json(force=True, silent=True) if request.is_json else request.form
    symbol = str(d.get("symbol", "HDFCBANK.NS")).upper()
    snap, _ = _live_snapshot(symbol.split(".")[0])
    w = workup(symbol.split(".")[0], snap)
    jid = "J" + uuid.uuid4().hex[:6]
    _versus_jobs[jid] = {"status": "running", "symbol": symbol}
    threading.Thread(
        target=lambda: _versus_jobs.update(
            {jid: {"status": "done", "bout": versus.run_bout(
                symbol, w["factors"], w["composite"])}}),
        daemon=True).start()
    out = {"ok": True, "job_id": jid, "ours": w["composite"],
           "note": "Laya handshake ~2min cold; poll status."}
    return jsonify(out) if request.is_json else page(
        "Versus", "bout started", "/versus",
        f"<div class='card'><p>{out}</p>"
        f"<p><a href='/versus'>Watch bouts</a></p></div>")


@app.get("/api/versus_status")
def api_versus_status():
    return jsonify(_versus_jobs.get(request.args.get("job_id", ""),
                                   {"status": "unknown"}))


@app.post("/api/versus_resolve")
def api_versus_resolve():
    from finance_mcp import versus
    d = request.get_json(force=True, silent=True) if request.is_json else request.form
    def _b(v):
        return None if v in (None, "") else str(v).lower() in ("1", "true", "yes")
    ok = versus.resolve_bout(str(d.get("bout_id", "")),
                             _b(d.get("ours_hit")), _b(d.get("laya_hit")))
    out = {"ok": ok}
    return jsonify(out) if request.is_json else page(
        "Versus", "resolved", "/versus",
        f"<div class='card'><p>{out}</p>"
        f"<p><a href='/versus'>Back</a></p></div>")


@app.get("/versus")
def versus_page():
    from finance_mcp import versus
    s = versus.score()
    rows = ""
    for b in versus.list_bouts()[::-1][:20]:
        laya = b.get("laya") or {}
        lpick = laya.get("direction", laya.get("text", "?")) if isinstance(laya, dict) else "?"
        if isinstance(laya, dict) and "error" in laya:
            lpick = "error"
        rows += (
            f"<tr><td><code>{b['id']}</code></td>"
            f"<td><b>{b['symbol']}</b></td>"
            f"<td>{b['ours']:+.3f}</td><td>{lpick}</td>"
            f"<td>{'✓' if b.get('ours_hit') else ('✗' if b.get('ours_hit') is False else '—')}</td>"
            f"<td>{'✓' if b.get('laya_hit') else ('✗' if b.get('laya_hit') is False else '—')}</td>"
            f"<td><form method='post' action='/api/versus_resolve'>"
            f"<input type='hidden' name='bout_id' value='{b['id']}'>"
            f"<select name='ours_hit'><option value=''>ours?</option>"
            f"<option value='1'>hit</option><option value='0'>miss</option></select>"
            f"<select name='laya_hit'><option value=''>laya?</option>"
            f"<option value='1'>hit</option><option value='0'>miss</option></select>"
            f"<button>Set</button></form></td></tr>")
    return page("Versus — us vs Laya", "same factors, two verdicts, logged",
                "/versus",
                "<div class='grid'>"
                f"<div class='card'><div class='k'>Bouts</div>"
                f"<div class='v'>{s['bouts']}</div></div>"
                f"<div class='card'><div class='k'>Ours</div>"
                f"<div class='v'>{s['ours']['hit_rate']}%</div>"
                f"<div class='s'>n={s['ours']['n']}</div></div>"
                f"<div class='card'><div class='k'>Laya</div>"
                f"<div class='v'>{s['laya']['hit_rate']}%</div>"
                f"<div class='s'>n={s['laya']['n']}</div></div>"
                "</div>"
                f"<form class='card' method='post' action='/api/versus_run'>"
                f"<label>Symbol<input name='symbol' value='HDFCBANK.NS'></label>"
                f"<button>Start bout (~2–5 min)</button></form>"
                f"<table><tr><th>ID</th><th>Symbol</th><th>Ours</th>"
                f"<th>Laya</th><th>Ours ✓</th><th>Laya ✓</th>"
                f"<th>Resolve</th></tr>"
                f"{rows or '<tr><td colspan=7>No bouts yet.</td></tr>'}</table>"
                f"<p class='sub'>Jev's classification is stored inside each bout. "
                f"Resolve when the outcome is known — same honesty rule as theses.</p>")


@app.post("/api/governed_run")
def api_governed_run():
    import threading
    import uuid
    from finance_mcp import governed
    from finance_mcp.picks import workup
    d = request.get_json(force=True, silent=True) if request.is_json else request.form
    symbol = str(d.get("symbol", "HDFCBANK.NS")).upper()
    snap, _ = _live_snapshot(symbol.split(".")[0])
    w = workup(symbol.split(".")[0], snap)
    jid = "G" + uuid.uuid4().hex[:6]
    _governed_jobs[jid] = {"status": "running", "symbol": symbol}

    def _job():
        env = governed.run_decision(
            symbol, {f["name"]: f["score"] for f in w["factors"]},
            {"composite": w["composite"]})
        bout = governed.log_decision(env)
        _governed_jobs[jid] = {"status": "done", "envelope": env,
                               "bout_id": bout["id"]}

    threading.Thread(target=_job, daemon=True).start()
    out = {"ok": True, "job_id": jid, "ours": w["composite"],
           "note": "pre-audit + direct Laya + post-audit, ~1 min"}
    return jsonify(out) if request.is_json else page(
        "Governed", "decision started", "/governed",
        f"<div class='card'><p>{out}</p>"
        f"<p><a href='/governed'>Watch decisions</a></p></div>")


@app.get("/api/governed_status")
def api_governed_status():
    return jsonify(_governed_jobs.get(request.args.get("job_id", ""),
                                      {"status": "unknown"}))


@app.get("/governed")
def governed_page():
    from finance_mcp import versus
    rows = ""
    for b in versus.list_bouts()[::-1][:20]:
        if not b.get("governed"):
            continue
        laya = b.get("laya") or {}
        rows += (
            f"<tr><td><code>{b['id']}</code></td>"
            f"<td><b>{b['symbol']}</b></td>"
            f"<td>{b['ours']:+.3f}</td>"
            f"<td>{laya.get('decision', laya.get('error', '?'))}</td>"
            f"<td>{'✓' if b.get('ours_hit') else ('✗' if b.get('ours_hit') is False else '—')}</td>"
            f"<td>{'✓' if b.get('laya_hit') else ('✗' if b.get('laya_hit') is False else '—')}</td></tr>")
    return page("Governed decisions", "Jev audits · Laya decides · ledger judges",
                "/governed",
                f"<form class='card' method='post' action='/api/governed_run'>"
                f"<label>Symbol<input name='symbol' value='HDFCBANK.NS'></label>"
                f"<button>Run governed decision (~1 min)</button></form>"
                f"<table><tr><th>ID</th><th>Symbol</th><th>Ours</th>"
                f"<th>Laya</th><th>Ours ✓</th><th>Laya ✓</th></tr>"
                f"{rows or '<tr><td colspan=6>No governed decisions yet.</td></tr>'}</table>"
                f"<p class='sub'>Laya confidence is UNCALIBRATED until our n≥20 remap. "
                f"Post-audit flags, never blocks. Resolve on /versus.</p>")


if __name__ == "__main__":
    _poller.start()
    app.run(debug=False, host="127.0.0.1", port=5001)
