"""Fetch TWSE closing prices for the tracked ETFs and write docs/prices.json."""
import json, urllib.request, datetime, pathlib

CODES = ["0050", "00878", "00919"]
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "prices.json"
URL = "https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY_ALL?response=json"

def num(s):
    s = str(s).replace(",", "").replace("+", "").strip()
    return float(s) if s not in ("", "--", "X0.00") else None

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("stat") != "OK":
        print("TWSE not OK:", data.get("stat")); return
    d = data["date"]  # YYYYMMDD
    date = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    f = data["fields"]
    ic, iclose, ichg = f.index("證券代號"), f.index("收盤價"), f.index("漲跌價差")
    p, prev = {}, {}
    for row in data["data"]:
        if row[ic] in CODES:
            close, chg = num(row[iclose]), num(row[ichg])
            if close is None: continue
            p[row[ic]] = close
            if chg is not None: prev[row[ic]] = round(close - chg, 2)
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
