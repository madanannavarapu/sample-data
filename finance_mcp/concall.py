"""Con-call brief — quarterly snapshot + related news, no LLM.

BSE hosts transcripts as messy PDFs (arch doc: fallback is quarterly
results + news). This builds that fallback honestly: earnings date,
quarterly revenue/profit QoQ from yfinance financials, top news
headlines. Every section reports its own availability.
"""

from __future__ import annotations


def get_brief(symbol: str, news_fn=None) -> dict:
    """Return earnings brief. Missing pieces are None, never invented."""
    out: dict = {"symbol": symbol, "earnings_date": None,
                 "revenue_qoq_pct": None, "profit_qoq_pct": None,
                 "news": [], "sources": {}}
    try:
        import yfinance as yf
        t = yf.Ticker(symbol)
        try:
            cal = t.calendar
            out["earnings_date"] = str(
                cal.get("Earnings Date") if isinstance(cal, dict)
                else cal)
            out["sources"]["calendar"] = "yfinance"
        except Exception:
            pass
        try:
            q = t.quarterly_income_stmt
            rev = q.loc["Total Revenue"].dropna() if "Total Revenue" in q.index else None
            ni = None
            for k in ("Net Income", "Net Income Common Stockholders"):
                if k in q.index:
                    ni = q.loc[k].dropna()
                    break
            if rev is not None and len(rev) >= 2 and rev.iloc[1]:
                out["revenue_qoq_pct"] = round(
                    (rev.iloc[0] - rev.iloc[1]) / abs(rev.iloc[1]) * 100, 1)
                out["sources"]["financials"] = "yfinance-quarterly"
            if ni is not None and len(ni) >= 2 and ni.iloc[1]:
                out["profit_qoq_pct"] = round(
                    (ni.iloc[0] - ni.iloc[1]) / abs(ni.iloc[1]) * 100, 1)
        except Exception:
            pass
    except Exception:
        pass
    if news_fn is not None:
        try:
            items = news_fn(symbol.split(".")[0])
            out["news"] = [{"title": i.title, "source": i.source,
                            "link": i.link} for i in items[:5]]
            out["sources"]["news"] = "gnews-rss"
        except Exception:
            pass
    return out
