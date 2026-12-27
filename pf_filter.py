"""
P&F Filter - Upstox Version
Uses UPSTOX_ACCESS_TOKEN from GitHub Secrets (env var)
Fallback to yfinance if token missing
Input: hilega_milega_tomorrow.csv
Output: pf_filtered_tomorrow.csv
"""
import pandas as pd
import os, sys, requests, io, gzip
from datetime import datetime, timedelta

CAPITAL = 500000
RISK_PER_TRADE = 5000
BOX_PCT = 0.01
REVERSAL = 3
ANCHOR_MIN = 15
PULLBACK_MAX = 4
MAX_SL_PCT = 0.10

TOKEN = os.environ.get("UPSTOX_ACCESS_TOKEN", "")
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}

# --- Upstox Instruments Cache ---
_instruments = None
def get_instrument_key(symbol):
    global _instruments
    if _instruments is None:
        # Upstox master file
        url = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.csv.gz"
        try:
            r = requests.get(url, timeout=30)
            _instruments = pd.read_csv(io.BytesIO(gzip.decompress(r.content)))
        except Exception as e:
            print(f"Instruments load fail: {e}")
            return None
    # NSE_EQ, trading_symbol = e.g. GRANULES
    row = _instruments[(_instruments['exchange'] == 'NSE_EQ') & (_instruments['tradingsymbol'] == symbol)]
    if row.empty:
        # Try with .NS stripped, try NSE_EQ
        return None
    return row.iloc[0]['instrument_key']

def fetch_upstox(symbol):
    key = get_instrument_key(symbol)
    if not key:
        return []
    # Last 6 months daily candles
    to_date = datetime.now().strftime("%Y-%m-%d")
    from_date = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%d")
    # instrument_key contains |, need URL encode
    import urllib.parse
    key_enc = urllib.parse.quote(key, safe='')
    url = f"https://api.upstox.com/v2/historical-candle/{key_enc}/day/{to_date}/{from_date}"
    r = requests.get(url, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        print(f"Upstox {symbol} fail {r.status_code}: {r.text[:200]}")
        return []
    data = r.json().get('data', {}).get('candles', [])
    # candles: [timestamp, open, high, low, close, volume, oi] - newest first, reverse
    data = sorted(data, key=lambda x: x[0])
    return [float(c[4]) for c in data]  # closes

def fetch_yfinance(symbol):
    try:
        import yfinance as yf
        df = yf.download(symbol + ".NS", period="6mo", interval="1d", progress=False, auto_adjust=True)
        if df.empty: return []
        return [float(x) for x in df['Close'].tolist()]
    except:
        return []

def build_pf(prices):
    if len(prices) < 50:
        return []
    columns = []
    curr_type = None
    curr_top = prices[0]
    curr_bottom = prices[0]
    curr_boxes = 0
    for p in prices[1:]:
        b = p * BOX_PCT
        if curr_type is None:
            if p >= curr_top + b:
                curr_type = 'X'; curr_top = p; curr_boxes = 1
            elif p <= curr_bottom - b:
                curr_type = 'O'; curr_bottom = p; curr_boxes = 1
            continue
        if curr_type == 'X':
            if p >= curr_top + b:
                add = int((p - curr_top) / b)
                curr_boxes += max(1, add); curr_top = p
            elif p <= curr_top - (REVERSAL * b):
                columns.append((curr_type, curr_boxes, curr_top, curr_bottom))
                curr_type = 'O'; curr_bottom = p; curr_boxes = REVERSAL
        else:
            if p <= curr_bottom - b:
                add = int((curr_bottom - p) / b)
                curr_boxes += max(1, add); curr_bottom = p
            elif p >= curr_bottom + (REVERSAL * b):
                columns.append((curr_type, curr_boxes, curr_top, curr_bottom))
                curr_type = 'X'; curr_top = p; curr_boxes = REVERSAL
    if curr_type:
        columns.append((curr_type, curr_boxes, curr_top, curr_bottom))
    return columns

def check_symbol(symbol, entry, sl, close):
    prices = []
    source = "Upstox"
    if TOKEN:
        prices = fetch_upstox(symbol)
    if not prices:
        source = "yfinance-fallback"
        prices = fetch_yfinance(symbol)
    if len(prices) < 60:
        return {"Source": source, "PF_Clean_45": "No Data", "Anchor_15": "No", "Super_Pattern": "No", "PF_SL": sl, "PF_T1": "", "PF_T2": "", "PF_Qty": "", "Verdict": "SKIP - No Data"}
    cols = build_pf(prices)
    if len(cols) < 5:
        return {"Source": source, "PF_Clean_45": "No", "Anchor_15": "No", "Super_Pattern": "No", "PF_SL": sl, "PF_T1": "", "PF_T2": "", "PF_Qty": "", "Verdict": "SKIP - Not Clean"}
    last_cols = cols[-12:]
    anchor = any(c[0] == 'X' and c[1] >= ANCHOR_MIN for c in last_cols)
    super_pat = "No"
    for i in range(len(cols)-2):
        if cols[i][0] == 'X' and cols[i][1] >= ANCHOR_MIN:
            if cols[i+1][0] == 'O' and cols[i+1][1] <= PULLBACK_MAX:
                if cols[i+2][0] == 'X' and cols[i+2][2] > cols[i][2]:
                    super_pat = "Yes"
    x_tops = [c[2] for c in cols if c[0] == 'X']
    clean = "Yes" if len(x_tops) >= 3 and close >= max(x_tops[:-1]) * 0.99 else "No"
    risk_pct = (entry - sl) / entry if entry else 0
    pf_sl = sl
    if risk_pct > MAX_SL_PCT:
        pf_sl = round(entry * (1 - MAX_SL_PCT), 2)
        risk_pct = MAX_SL_PCT
    r = entry - pf_sl
    t1 = round(entry + 1.5 * r, 2)
    t2 = round(entry + 2.5 * r, 2)
    qty = int(RISK_PER_TRADE / r) if r > 0 else 0
    verdict = "TAKE - Paper Only" if (super_pat == "Yes" and clean == "Yes") else "SKIP - Filter Fail"
    if super_pat == "Yes" and clean == "No":
        verdict = "WATCH - Super but Not Clean"
    if super_pat == "No" and clean == "Yes":
        verdict = "WATCH - Clean but No Super"
    return {"Source": source, "PF_Clean_45": clean, "Anchor_15": "Yes" if anchor else "No", "Super_Pattern": super_pat, "PF_SL": pf_sl, "PF_T1": t1, "PF_T2": t2, "PF_Qty": qty, "Verdict": verdict}

def main():
    inp = "hilega_milega_tomorrow.csv"
    if not os.path.exists(inp):
        print(f"Missing {inp}")
        sys.exit(1)
    df = pd.read_csv(inp)
    df.columns = [c.strip() for c in df.columns]
    results = []
    for _, row in df.iterrows():
        sym = str(row.get('Symbol', '')).strip()
        entry = float(row.get('Entry', row.get('Close', 0)))
        sl = float(row.get('SL', entry * 0.93))
        close = float(row.get('Close', entry))
        print(f"Checking {sym}...")
        results.append(check_symbol(sym, entry, sl, close))
    out = pd.concat([df, pd.DataFrame(results)], axis=1)
    out.to_csv("pf_filtered_tomorrow.csv", index=False)
    print(out[['Symbol', 'Source', 'PF_Clean_45', 'Anchor_15', 'Super_Pattern', 'Verdict']].to_string())
    print("Saved pf_filtered_tomorrow.csv")
    # --- Telegram message ---
    lines = ["PF Filter - Tomorrow Paper\n"]
    for _, r in out.iterrows():
        lines.append(f"{r['Symbol']}: {r['Verdict']} | Clean:{r['PF_Clean_45']} Anchor:{r['Anchor_15']} Super:{r['Super_Pattern']} | Entry:{r.get('Entry','')} SL:{r['PF_SL']} T1:{r['PF_T1']} T2:{r['PF_T2']} Qty:{r['PF_Qty']} | Source:{r['Source']}")
    lines.append("\nRule: Only TAKE = Paper Trade. No TAKE = No Trade.")
    msg = "\n".join(lines)
    with open("telegram_message.txt", "w") as f:
        f.write(msg)
    print(msg)
if __name__ == "__main__":
    main()
