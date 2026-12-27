"""
Hilega Scan - Mobile / GitHub Version
Uses UPSTOX_ACCESS_TOKEN, fallback yfinance
Universe: nifty500_list.csv from repo
Output: hilega_milega_tomorrow.csv
Paper Only
"""
import pandas as pd, os, requests, io, gzip, urllib.parse
from datetime import datetime, timedelta
import numpy as np

TOKEN = os.environ.get("UPSTOX_ACCESS_TOKEN", "")
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}
_instruments = None

def get_instruments():
    global _instruments
    if _instruments is None:
        url = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.csv.gz"
        r = requests.get(url, timeout=60)
        _instruments = pd.read_csv(io.BytesIO(gzip.decompress(r.content)))
    return _instruments

def get_key(symbol):
    df = get_instruments()
    row = df[(df['exchange'] == 'NSE_EQ') & (df['tradingsymbol'] == symbol)]
    if row.empty:
        return None
    return row.iloc[0]['instrument_key']

def fetch_upstox(symbol, days=400):
    key = get_key(symbol)
    if not key:
        return pd.DataFrame()
    to_date = datetime.now().strftime("%Y-%m-%d")
    from_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    key_enc = urllib.parse.quote(key, safe='')
    url = f"https://api.upstox.com/v2/historical-candle/{key_enc}/day/{to_date}/{from_date}"
    r = requests.get(url, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        return pd.DataFrame()
    data = r.json().get('data', {}).get('candles', [])
    data = sorted(data, key=lambda x: x[0])
    df = pd.DataFrame(data, columns=['ts','open','high','low','close','vol','oi'])
    df['date'] = pd.to_datetime(df['ts'])
    return df

def rsi(series, period=9):
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = -delta.clip(upper=0).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def adx(df, period=14):
    high, low, close = df['high'], df['low'], df['close']
    tr = pd.concat([high-low, (high-close.shift()).abs(), (low-close.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    up = high - high.shift()
    down = low.shift() - low
    plus_dm = np.where((up > down) & (up > 0), up, 0)
    minus_dm = np.where((down > up) & (down > 0), down, 0)
    plus_di = 100 * pd.Series(plus_dm).rolling(period).mean() / atr
    minus_di = 100 * pd.Series(minus_dm).rolling(period).mean() / atr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.rolling(period).mean()

def get_universe():
    # Use existing repo file - nifty500_list.csv
    try:
        df = pd.read_csv("nifty500_list.csv")
        col = None
        for c in df.columns:
            if c.strip().lower() in ['symbol', 'symbols', 'tradingsymbol', 'ticker']:
                col = c
                break
        if col is None:
            col = df.columns[0]
        syms = df[col].astype(str).str.strip().str.upper().tolist()
        syms = [s.replace(".NS", "") for s in syms if s and s != 'NAN']
        print(f"Universe from nifty500_list.csv: {len(syms)}")
        return syms[:350]
    except Exception as e:
        print(f"nifty500_list.csv fail {e}")
        return []

def scan_one(sym):
    try:
        df = fetch_upstox(sym, 400)
        if df.empty or len(df) < 120:
            return None
        df['wma21'] = df['close'].rolling(21).mean()
        df['low10'] = df['low'].rolling(10).min()
        df['rsi9'] = rsi(df['close'], 9)
        df['adx'] = adx(df, 14)
        monthly = df.set_index('date')['close'].resample('ME').last()
        mrsi = rsi(monthly, 9)
        monthly_rsi = float(mrsi.iloc[-1]) if len(mrsi) > 0 else 0

        last = df.iloc[-1]
        prev = df.iloc[-2]
        close = float(last['close'])
        entry = float(prev['high'])
        wma21 = float(last['wma21'])
        low10 = float(last['low10'])
        sl_base = min(wma21, low10)
        sl = round(sl_base * 0.995, 2)
        risk = (entry - sl) / entry * 100 if entry else 999
        rsi9 = float(last['rsi9'])
        adx_v = float(last['adx']) if not pd.isna(last['adx']) else 0
        dist = (close - entry) / entry * 100

        if not (55 <= rsi9 <= 70):
            return None
        if monthly_rsi < 65:
            return None
        if adx_v < 20:
            return None
        if abs(dist) > 1.0:
            return None
        if not (4 <= risk <= 9):
            return None
        if close < 100:
            return None

        t1 = round(entry + 1.5 * (entry - sl), 2)
        t2 = round(entry + 2.5 * (entry - sl), 2)
        return {"Symbol": sym, "Close": close, "Entry": entry, "SL": sl, "Risk": round(risk, 2), "RSI9": round(rsi9, 1), "MonthlyRSI": round(monthly_rsi, 1), "ADX": round(adx_v, 1), "Dist": round(dist, 2), "T1": t1, "T2": t2}
    except Exception as e:
        print(f"{sym} err {e}")
        return None

def main():
    syms = get_universe()
    out = []
    for i, s in enumerate(syms):
        if i % 50 == 0:
            print(f"Scanning {i}/{len(syms)}...")
        r = scan_one(s)
        if r:
            out.append(r)
    df = pd.DataFrame(out).sort_values("Risk")
    df.to_csv("hilega_milega_tomorrow.csv", index=False)
    print(f"Found {len(df)} candidates")
    print(df.to_string())
    print("Saved hilega_milega_tomorrow.csv")

if __name__ == "__main__":
    main()
