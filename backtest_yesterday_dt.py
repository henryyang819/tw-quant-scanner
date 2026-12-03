import os, re
import pandas as pd
from kdj_utils import calc_kdj
from patch_daytrade import align_tw_tick, load_stock_name_map

def run_yesterday_backtest():
    name_map = load_stock_name_map()
    strict_list = []
    fallback_list = []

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
                if len(df) < 22:
                    continue

                m = re.search(r"(\d{4,6})", fname)
                if not m:
                    continue
                tk = m.group(1)

                # 切分資料：df_hist 為「截至昨天(12/2)」的歷史資料，today_row 為「今天(12/3)」實際盤面
                df_hist = df.iloc[:-1].copy()
                today_row = df.iloc[-1]

                t_open = float(today_row[cols["open"]])
                t_high = float(today_row[cols["high"]])
                t_low = float(today_row[cols["low"]])
                t_close = float(today_row[cols["close"]])
                t_date = str(today_row[cols["date"]]) if "date" in cols else "今日"

                # 以下全部使用「截至昨天(12/2)」的數據套用目前最新當沖選股標準
                o = float(df_hist[cols["open"]].iloc[-1])
                c = float(df_hist[cols["close"]].iloc[-1])
                h = float(df_hist[cols["high"]].iloc[-1])
                l = float(df_hist[cols["low"]].iloc[-1])
                prev_c = float(df_hist[cols["close"]].iloc[-2])
                vol = float(df_hist[cols["volume"]].iloc[-1])
                vol_ma5 = float(df_hist[cols["volume"]].astype(float).iloc[-6:-1].mean())

                if c < 15 or c > 500 or vol < 800000 or vol_ma5 <= 0:
                    continue
                if c <= o or c <= prev_c:
                    continue

                vol_ratio = vol / vol_ma5
                if vol_ratio > 5.0:
                    continue

                closes = df_hist[cols["close"]].astype(float)
                ma5 = float(closes.tail(5).mean())
                ma20 = float(closes.tail(20).mean())
                if c < ma5 or c < ma20:
                    continue

                bias_5ma = (c - ma5) / ma5 * 100 if ma5 > 0 else 0
                amp_5d = (df_hist[cols["high"]].astype(float).tail(5).max() - df_hist[cols["low"]].astype(float).tail(5).min()) / c * 100
                day_range = h - l
                close_pos = (c - l) / day_range if day_range > 0 else 0.5
                upper_shadow = h - max(o, c)
                if day_range > 0 and (upper_shadow / day_range) > 0.45:
                    continue

                k_val, d_val, j_val, _, _ = calc_kdj(df_hist, n=9)
                if k_val < d_val or j_val > 100:
                    continue

                raw_nm = str(df_hist[cols["name"]].iloc[-1]).strip() if "name" in cols else ""
                nm = raw_nm if (raw_nm and not raw_nm.isdigit() and raw_nm != tk) else name_map.get(tk, tk)

                entry_price = align_tw_tick(h)
                tp_price = align_tw_tick(entry_price * 1.0325)
                sl_price = align_tw_tick(entry_price * 0.985)

                item = {
                    "ticker": tk,
                    "name": nm,
                    "y_close": round(c, 2),
                    "vol_ratio": round(vol_ratio, 2),
                    "kdj": f"{k_val}/{d_val}/{j_val}",
                    "entry": entry_price,
                    "tp": tp_price,
                    "sl": sl_price,
                    "t_open": round(t_open, 2),
                    "t_high": round(t_high, 2),
                    "t_low": round(t_low, 2),
                    "t_close": round(t_close, 2),
                    "t_date": t_date,
                    "_score": min(vol_ratio, 4.0) * 12 + amp_5d + close_pos * 10 - max(0, j_val - 80) * 0.3
                }

                if 1.4 <= vol_ratio <= 4.5 and bias_5ma <= 6.5 and j_val <= 96 and close_pos >= 0.60:
                    strict_list.append(item)
                else:
                    fallback_list.append(item)
            except Exception:
                continue

    strict_list.sort(key=lambda x: x["_score"], reverse=True)
    fallback_list.sort(key=lambda x: x["_score"], reverse=True)

    final_list = strict_list[:8]
    if len(final_list) < 5:
        final_list.extend(fallback_list[:5 - len(final_list)])

    print("\n" + "="*98)
    print(f"📊 【回測驗證】以昨日收盤選股 ➔ 驗證今日 ({final_list[0]['t_date'] if final_list else '今日'}) 是否達標 +3.0%(含稅費)")
    print("="*98)
    header = f"{'排名':<4} {'代號名稱':<12} {'昨收':>7} {'量比':>6} {'突破買點':>8} {'停利(+3%)':>9} {'停損(-1.5%)':>10} {'今日開/高/低/收':<24} {'實戰驗證結果'}"
    print(header)
    print("-"*98)

    hit_tp = 0
    triggered = 0
    for idx, x in enumerate(final_list, 1):
        # 驗證邏輯：
        # 1. 若今日開盤直接跳空超過停利價，或今日最高價未觸及突破買進點，視為未觸發/觀望
        if x["t_high"] < x["entry"]:
            status = "⚪ 未達突破點 (空手觀望)"
        elif x["t_open"] >= x["tp"]:
            status = "⚠️ 開盤直接跳空越過停利 (不追)"
        else:
            triggered += 1
            actual_entry = max(x["entry"], x["t_open"])
            actual_tp = align_tw_tick(actual_entry * 1.0325)
            actual_sl = align_tw_tick(actual_entry * 0.985)
            max_gain = (x["t_high"] - actual_entry) / actual_entry * 100
            if x["t_high"] >= actual_tp:
                hit_tp += 1
                status = f"✅ 成功達標 +3% 停利! (盤中最高 +{max_gain:.1f}%)"
            elif x["t_low"] <= actual_sl:
                status = f"🛑 觸及 -1.5% 停損出場"
            else:
                end_pnl = (x["t_close"] - actual_entry) / actual_entry * 100
                status = f"🔵 尾盤平倉 ({end_pnl:+.2f}%, 盤中最高 +{max_gain:.1f}%)"

        ohlc = f"{x['t_open']}/{x['t_high']}/{x['t_low']}/{x['t_close']}"
        label = f"{x['ticker']} {x['name']}"
        print(f"#{idx:<3} {label:<12} {x['y_close']:>7.2f} {x['vol_ratio']:>5.2f}x {x['entry']:>8.2f} {x['tp']:>9.2f} {x['sl']:>10.2f} {ohlc:<24} {status}")

    print("-"*98)
    print(f"📈 總結：共推薦 {len(final_list)} 檔 ｜ 實際觸發突破進場 {triggered} 檔 ｜ 成功達標 +3% 停利 {hit_tp} 檔")
    print("="*98 + "\n")

if __name__ == "__main__":
    run_yesterday_backtest()
