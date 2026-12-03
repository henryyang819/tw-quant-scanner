import os, re, json

with open("fix_dt_fallback.py", "r", encoding="utf-8") as f:
    code = f.read()

# 升級 ensure_min_5_daytrade：從全目錄 JSON/CSV 建立代號->中文名稱字典，並限制量比 <= 5.0x
new_func = '''def ensure_min_5_daytrade():
    import os, re, json
    import pandas as pd
    from kdj_utils import calc_kdj

    # 1. 從專案現有 JSON / CSV 建立「代號 -> 中文股名」對照表
    name_map = {}
    for root, dirs, files in os.walk("."):
        if ".git" in root or "venv" in root:
            continue
        for fname in files:
            fpath = os.path.join(root, fname)
            if fname.endswith(".json"):
                try:
                    with open(fpath, "r", encoding="utf-8") as jf:
                        obj = json.load(jf)
                    def scan_obj(o):
                        if isinstance(o, dict):
                            tk = str(o.get("ticker") or o.get("code") or o.get("symbol") or "")
                            nm = str(o.get("name") or o.get("stock_name") or "")
                            m = re.search(r"(\\d{4,6})", tk)
                            if m and nm and not nm.isdigit() and nm != m.group(1):
                                name_map[m.group(1)] = nm.strip()
                            for v in o.values():
                                scan_obj(v)
                        elif isinstance(o, list):
                            for item in o:
                                scan_obj(item)
                    scan_obj(obj)
                except Exception:
                    pass
            elif fname.endswith(".csv"):
                try:
                    df_n = pd.read_csv(fpath, nrows=5000)
                    cols = {c.lower(): c for c in df_n.columns}
                    tk_col = next((cols[k] for k in ["ticker", "code", "symbol", "代號", "股票代號"] if k in cols), None)
                    nm_col = next((cols[k] for k in ["name", "stock_name", "名稱", "股票名稱", "股名"] if k in cols), None)
                    if tk_col and nm_col:
                        for _, r in df_n[[tk_col, nm_col]].dropna().iterrows():
                            m = re.search(r"(\\d{4,6})", str(r[tk_col]))
                            nm = str(r[nm_col]).strip()
                            if m and nm and not nm.isdigit() and nm != m.group(1):
                                name_map[m.group(1)] = nm
                except Exception:
                    pass

    out_path = "data/daytrade_candidates.json"
    existing = []
    if os.path.exists(out_path):
        with open(out_path, "r", encoding="utf-8") as f:
            existing = json.load(f)

    # 先修正既有名單的中文名稱
    for item in existing:
        tk = str(item.get("ticker", ""))
        if (not item.get("name") or str(item.get("name")) == tk) and tk in name_map:
            item["name"] = name_map[tk]

    if len(existing) >= 5:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
        return

    existing_tickers = {str(x.get("ticker")) for x in existing}
    pool = []
    for root, dirs, files in os.walk("data"):
        for fname in files:
            if not fname.endswith(".csv"):
                continue
            if any(k in fname.lower() for k in ["market", "taiex", "index", "daily", "disposal"]):
                continue
            fpath = os.path.join(root, fname)
            try:
                df = pd.read_csv(fpath)
                cols = {c.lower(): c for c in df.columns}
                if not all(k in cols for k in ["open", "close", "high", "low", "volume"]):
                    continue
                df = df.dropna(subset=[cols["open"], cols["close"], cols["high"], cols["low"], cols["volume"]])
                if len(df) < 15:
                    continue
                m = re.search(r"(\\d{4,6})", fname)
                if not m:
                    continue
                tk = m.group(1)
                if tk in existing_tickers:
                    continue

                o = float(df[cols["open"]].iloc[-1])
                c = float(df[cols["close"]].iloc[-1])
                h = float(df[cols["high"]].iloc[-1])
                l = float(df[cols["low"]].iloc[-1])
                vol = float(df[cols["volume"]].iloc[-1])
                vol_ma5 = float(df[cols["volume"]].astype(float).iloc[-6:-1].mean())
                if c < 15 or c > 500 or vol < 800000 or vol_ma5 <= 0 or c <= o:
                    continue

                vol_ratio = vol / vol_ma5
                # 嚴格排除 > 5.0 倍極端爆量隔日沖倒貨股
                if vol_ratio > 5.0:
                    continue

                ma5 = float(df[cols["close"]].astype(float).tail(5).mean())
                bias_5ma = (c - ma5) / ma5 * 100 if ma5 > 0 else 0
                amp_5d = (df[cols["high"]].astype(float).tail(5).max() - df[cols["low"]].astype(float).tail(5).min()) / c * 100
                close_pos = (c - l) / (h - l) if (h - l) > 0 else 0.5
                k_val, d_val, j_val, _, _ = calc_kdj(df, n=9)

                if k_val >= d_val and j_val <= 102 and bias_5ma <= 8.0:
                    raw_nm = str(df[cols["name"]].iloc[-1]).strip() if "name" in cols else ""
                    nm = raw_nm if (raw_nm and not raw_nm.isdigit() and raw_nm != tk) else name_map.get(tk, "")
                    pool.append({
                        "ticker": tk,
                        "name": nm,
                        "close": round(c, 2),
                        "amp_5d": round(amp_5d, 1),
                        "vol_ratio": round(vol_ratio, 2),
                        "k": k_val,
                        "d": d_val,
                        "j": j_val,
                        "bias_5ma": round(bias_5ma, 1),
                        "close_pos": int(round(close_pos * 100)),
                        "breakout": round(h, 2),
                        "support": round(l, 2),
                        "sl": round(c * 0.985, 2),
                        "tp": round(c * 1.025, 2),
                        "_rank_score": min(vol_ratio, 4.0) * 12 + amp_5d - max(0, j_val - 80) * 0.4
                    })
            except Exception:
                continue

    pool.sort(key=lambda x: x["_rank_score"], reverse=True)
    need = 5 - len(existing)
    for item in pool[:need]:
        item.pop("_rank_score", None)
        existing.append(item)

    os.makedirs("data", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    print(f"⚡ 盤前當沖名單已更新至 {len(existing)} 檔（已補齊中文股名並剔除 >5x 爆量股）！")
'''

with open("patch_daytrade.py", "r", encoding="utf-8") as f:
    pt = f.read()

if "def ensure_min_5_daytrade():" in pt:
    pt = pt.split("def ensure_min_5_daytrade():")[0] + new_func
else:
    pt += "\n" + new_func

with open("patch_daytrade.py", "w", encoding="utf-8") as f:
    f.write(pt)
print("✅ 已更新 patch_daytrade.py！")
