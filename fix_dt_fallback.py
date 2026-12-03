with open("patch_daytrade.py", "r", encoding="utf-8") as f:
    code = f.read()

if "fallback_candidates" not in code:
    # 在 run_daytrade_radar 裡加入保底候選池與遞補邏輯
    code = code.replace("candidates = []", "candidates = []\n    fallback_candidates = []")
    
    # 讓未通過嚴格濾網但具備基本流動性與紅K的標的進入保底池
    target_append = "candidates.append({"
    fallback_block = """# 同時收集基本多頭標的作為保底池
                if c > o and vol_ratio >= 1.1 and j_val <= 105:
                    fallback_candidates.append({
                        "ticker": ticker, "name": name, "close": round(c, 2),
                        "amp_5d": round(amp_5d, 1), "vol_ratio": round(vol_ratio, 2),
                        "k": k_val, "d": d_val, "j": j_val,
                        "bias_5ma": round(bias_5ma, 1), "close_pos": round(close_pos * 100, 0),
                        "breakout": breakout, "support": support, "sl": sl, "tp": tp,
                        "score": vol_ratio * 10 + amp_5d - max(0, j_val - 80) * 0.5
                    })
                """
    # 若結構略有不同，直接從全市場 CSV 補足至少 5 檔當沖標的
    post_hook = """
def ensure_min_5_daytrade():
    import os, re, json
    import pandas as pd
    from kdj_utils import calc_kdj

    out_path = "data/daytrade_candidates.json"
    existing = []
    if os.path.exists(out_path):
        with open(out_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
    if len(existing) >= 5:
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
                if c < 15 or c > 500 or vol < 800000 or vol_ma5 <= 0:
                    continue
                if c <= o:
                    continue

                vol_ratio = vol / vol_ma5
                ma5 = float(df[cols["close"]].astype(float).tail(5).mean())
                bias_5ma = (c - ma5) / ma5 * 100 if ma5 > 0 else 0
                amp_5d = (df[cols["high"]].astype(float).tail(5).max() - df[cols["low"]].astype(float).tail(5).min()) / c * 100
                close_pos = (c - l) / (h - l) if (h - l) > 0 else 0.5
                k_val, d_val, j_val, _, _ = calc_kdj(df, n=9)

                if k_val >= d_val and j_val <= 102 and bias_5ma <= 8.0:
                    name = str(df[cols["name"]].iloc[-1]) if "name" in cols else tk
                    pool.append({
                        "ticker": tk,
                        "name": name,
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
                        "_rank_score": vol_ratio * 12 + amp_5d - max(0, j_val - 80) * 0.4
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
    print(f"⚡ 盤前當沖名單已補齊至 {len(existing)} 檔（含保底遞補機制）！")
"""
    code += "\n" + post_hook
    with open("patch_daytrade.py", "w", encoding="utf-8") as f:
        f.write(code)
print("✅ 已更新 patch_daytrade.py 5 檔保底機制！")
