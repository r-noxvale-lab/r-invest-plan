"""Fetch TWSE closing prices for the tracked ETFs and write docs/prices.json."""
import json, urllib.request, datetime, pathlib

CODES = ["0050", "00878", "00919", "0056"]
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "prices.json"
URL = "https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY_ALL?response=json"

def num(s):
    s = str(s).replace(",", "").replace("+", "").strip()
    return float(s) if s not in ("", "--", "X0.00") else None

OPEN_URL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def from_rwd():
    data = get(URL)
    if data.get("stat") != "OK":
        raise RuntimeError("TWSE stat " + str(data.get("stat")))
    d = data["date"]  # YYYYMMDD
    f = data["fields"]
    ic, iclose, ichg = f.index("證券代號"), f.index("收盤價"), f.index("漲跌價差")
    p, prev = {}, {}
    for row in data["data"]:
        if row[ic] in CODES:
            close, chg = num(row[iclose]), num(row[ichg])
            if close is None: continue
            p[row[ic]] = close
            if chg is not None: prev[row[ic]] = round(close - chg, 2)
    return d, p, prev

def from_openapi():
    rows = get(OPEN_URL)
    p, prev, d = {}, {}, None
    for r in rows:
        if r.get("Code") in CODES:
            close, chg = num(r.get("ClosingPrice")), num(r.get("Change"))
            if close is None: continue
            p[r["Code"]] = close
            if chg is not None: prev[r["Code"]] = round(close - chg, 2)
            rd = str(r.get("Date", ""))
            if len(rd) == 7:  # ROC date, e.g. 1151120
                d = f"{int(rd[:3]) + 1911}{rd[3:]}"
    if d is None:
        raise RuntimeError("openapi has no date field")
    return d, p, prev

def main():
    try:
        d, p, prev = from_rwd()
    except Exception as e:
        print("rwd failed:", e)
        d, p, prev = from_openapi()
    date = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    if set(p) != set(CODES):
        print("missing codes", p); return
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if old.get("date", "") >= date:
        print("already up to date", old.get("date")); return
    OUT.write_text(json.dumps({"date": date, "p": p, "prev": prev or None,
        "source": f"臺灣證券交易所 {d[4:6]}/{d[6:]} 收盤",
        "updatedAt": datetime.datetime.utcnow().isoformat() + "Z"}, ensure_ascii=False), encoding="utf-8")
    print("updated", date, p)

if __name__ == "__main__":
    main()
