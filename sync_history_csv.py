import os, re
import pandas as pd
import yfinance as yf
from datetime import datetime

def sync_all_csv_to_latest():
    print("🔄 正在檢查並更新本地個股歷史 K 線 CSV 至最新交易日...")
    # 找出 data/ 下所有個股歷史 CSV（排除 twse_daily, tpex_daily, twse_punish）
    csv_files = []
    for root, dirs, files in os.walk("data"):
        for f in files:
            if not f.endswith(".csv"):
                continue
            if any(k in f.lower() for k in ["twse_", "tpex_", "market", "taiex", "index", "disposal"]):
                continue
            m = re.search(r"(\d{4,6})", f)
            if m:
                csv_files.append((m.group(1), os.path.join(root, f)))

    if not csv_files:
        print("⚠️ 找不到本地個股歷史 CSV，正在從 twse_daily / tpex_daily 建立...")
        return

    # 讀取最新全市場收盤行情作為交易日基準與快速補齊來源
    latest_quotes = {}
    latest_date_str = datetime.now().strftime("%Y-%m-%d")
    for market_file, suffix in [("data/twse_daily.csv", ".TW"), ("data/tpex_daily.csv", ".TWO")]:
        if os.path.exists(market_file):
            try:
                mdf = pd.read_csv(market_file)
                code_col = next((c for c in mdf.columns if c in ["Code", "SecuritiesCompanyCode", "代號", "公司代號"]), None)
                name_col = next((c for c in mdf.columns if c in ["Name", "CompanyAbbreviation", "名稱", "公司簡稱"]), None)
                open_col = next((c for c in mdf.columns if c in ["OpeningPrice", "Open", "開盤價"]), None)
                high_col = next((c for c in mdf.columns if c in ["HighestPrice", "High", "最高價"]), None)
                low_col = next((c for c in mdf.columns if c in ["LowestPrice", "Low", "最低價"]), None)
                close_col = next((c for c in mdf.columns if c in ["ClosingPrice", "Close", "收盤價"]), None)
                vol_col = next((c for c in mdf.columns if c in ["TradeVolume", "TradingShares", "成交股數"]), None)
                date_col = next((c for c in mdf.columns if c in ["Date", "日期"]), None)

                if date_col and len(mdf) > 0:
                    raw_d = str(mdf[date_col].iloc[0]).strip()
                    if len(raw_d) == 7 and raw_d.isdigit():
                        y = int(raw_d[:3]) + 1911
                        latest_date_str = f"{y}-{raw_d[3:5]}-{raw_d[5:7]}"
                    elif len(raw_d) == 8 and raw_d.isdigit():
                        latest_date_str = f"{raw_d[:4]}-{raw_d[4:6]}-{raw_d[6:8]}"

                if code_col and close_col:
                    for _, r in mdf.iterrows():
                        tk = str(r[code_col]).strip()
                        if not re.match(r"^\d{4,6}$", tk):
                            continue
                        def to_f(val):
                            try:
                                return float(str(val).replace(",", "").strip())
                            except Exception:
                                return None
                        c_val = to_f(r[close_col])
                        o_val = to_f(r[open_col]) if open_col else c_val
                        h_val = to_f(r[high_col]) if high_col else c_val
                        l_val = to_f(r[low_col]) if low_col else c_val
                        v_val = to_f(r[vol_col]) if vol_col else 0
                        if c_val and c_val > 0:
                            latest_quotes[tk] = {
                                "suffix": suffix,
                                "name": str(r[name_col]).strip() if name_col else "",
                                "open": o_val or c_val,
                                "high": h_val or c_val,
                                "low": l_val or c_val,
                                "close": c_val,
                                "volume": v_val or 0
                            }
            except Exception:
                pass

    # 針對所有日期落後的個股 CSV，使用 yfinance 批次補齊 11/18 至今的完整區間（含昨日 12/2 與今日 12/3）
    outdated = []
    for tk, fpath in csv_files:
        try:
            df = pd.read_csv(fpath)
            d_col = next((c for c in df.columns if c.lower() == "date"), None)
            if d_col and len(df) > 0:
                last_d = str(df[d_col].iloc[-1])[:10]
                if last_d < latest_date_str:
                    suffix = latest_quotes.get(tk, {}).get("suffix", ".TW")
                    outdated.append((tk, fpath, suffix, last_d))
        except Exception:
            pass

    print(f"📊 共發現 {len(outdated)} 檔個股歷史 CSV 需補齊至 {latest_date_str}，正在批次下載更新...")
    batch_size = 80
    updated_count = 0
    for i in range(0, len(outdated), batch_size):
        batch = outdated[i:i+batch_size]
        symbols = [f"{tk}{suf}" for tk, _, suf, _ in batch]
        try:
            hist_all = yf.download(symbols, period="1mo", group_by="ticker", progress=False, threads=True)
            for tk, fpath, suf, _ in batch:
                sym = f"{tk}{suf}"
                try:
                    sub = hist_all[sym] if len(symbols) > 1 else hist_all
                    sub = sub.dropna(subset=["Close"])
                    if len(sub) == 0:
                        continue
                    df_old = pd.read_csv(fpath)
                    d_col = next((c for c in df_old.columns if c.lower() == "date"), "Date")
                    df_old["_d10"] = df_old[d_col].astype(str).str[:10]

                    new_rows = []
                    for idx_dt, row in sub.iterrows():
                        d10 = str(idx_dt)[:10]
                        if d10 not in set(df_old["_d10"]):
                            new_row = {c: "" for c in df_old.columns if c != "_d10"}
                            for c in new_row:
                                cl = c.lower()
                                if cl == "date": new_row[c] = str(idx_dt)
                                elif cl == "open": new_row[c] = round(float(row["Open"]), 2)
                                elif cl == "high": new_row[c] = round(float(row["High"]), 2)
                                elif cl == "low": new_row[c] = round(float(row["Low"]), 2)
                                elif cl == "close": new_row[c] = round(float(row["Close"]), 2)
                                elif cl == "volume": new_row[c] = int(row["Volume"])
                                elif cl == "name": new_row[c] = latest_quotes.get(tk, {}).get("name", "")
                            new_rows.append(new_row)

                    df_old = df_old.drop(columns=["_d10"])
                    if new_rows:
                        df_merged = pd.concat([df_old, pd.DataFrame(new_rows)], ignore_index=True)
                        df_merged.to_csv(fpath, index=False)
                        updated_count += 1
                except Exception:
                    continue
        except Exception:
            continue
        print(f"   已處理 {min(i+batch_size, len(outdated))}/{len(outdated)} 檔...")

    print(f"✅ 成功將 {updated_count} 檔個股歷史 CSV 補齊至最新交易日 ({latest_date_str})！")

if __name__ == "__main__":
    sync_all_csv_to_latest()
