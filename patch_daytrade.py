
def calc_dt_confidence(vol_ratio, rsi6, rsi12, close_p, high_p, low_p, open_p, prev_ret_3d=0.0):
    score = 50
    tags = []
    # 1. 量能點火 (最高 +25 / 過熱扣分)
    if 1.5 <= vol_ratio <= 3.5:
        score += 22
        tags.append("🔥黃金量比")
    elif 3.5 < vol_ratio <= 6.0:
        score += 15
        tags.append("⚡強勢爆量")
    elif vol_ratio > 6.0:
        score += 5
        tags.append("⚠️天量防倒貨(-8)")
    elif vol_ratio >= 1.1:
        score += 10

    # 2. 趨勢與雙 RSI 動能 (最高 +15)
    if rsi6 > rsi12 and 58 <= rsi6 <= 82:
        score += 15
        tags.append("📈動能黃金區")
    elif rsi6 > 88:
        score += 4
        tags.append("🔥RSI過熱(-6)")
    elif rsi6 > rsi12:
        score += 9

    # 3. K棒收高與空間延續性 (最高 +13)
    day_range = max(high_p - low_p, 0.01)
    close_pos = (close_p - low_p) / day_range
    if close_p > open_p and close_pos >= 0.80:
        score += 13
        tags.append("🕯️光頭收高")
    elif close_p > open_p and close_pos >= 0.60:
        score += 8

    score = max(45, min(98, int(round(score))))
    return score, " ".join(tags[:2])

import os, re, json
import pandas as pd
from kdj_utils import calc_kdj

def align_tw_tick(price):
    if price < 10: step = 0.01
    elif price < 50: step = 0.05
    elif price < 100: step = 0.1
    elif price < 500: step = 0.5
    elif price < 1000: step = 1.0
    else: step = 5.0
    return round(round(price / step) * step, 2)

def load_stock_name_map():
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
                            m = re.search(r"(\d{4,6})", tk)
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
                            m = re.search(r"(\d{4,6})", str(r[tk_col]))
                            nm = str(r[nm_col]).strip()
                            if m and nm and not nm.isdigit() and nm != m.group(1):
                                name_map[m.group(1)] = nm
                except Exception:
                    pass

    # 若本地檔案缺漏，自動從證交所/櫃買中心 OpenAPI 抓取全市場上市櫃中文股名並快取
    cache_file = "data/tw_stock_names.json"
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as cf:
                name_map.update(json.load(cf))
        except Exception:
            pass

    if len(name_map) < 1500:
        import urllib.request, ssl
        ctx = ssl._create_unverified_context()
        urls = [
            "https://openapi.twse.com.tw/v1/opendata/t187ap03_L",
            "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"
        ]
        fetched = {}
        for u in urls:
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                    rows = json.loads(resp.read().decode("utf-8"))
                    for r in rows:
                        tk = str(r.get("公司代號") or r.get("SecuritiesCompanyCode") or "").strip()
                        nm = str(r.get("公司簡稱") or r.get("CompanyAbbreviation") or "").strip()
                        if tk and nm:
                            fetched[tk] = nm
            except Exception:
                pass
        if fetched:
            name_map.update(fetched)
            os.makedirs("data", exist_ok=True)
            with open(cache_file, "w", encoding="utf-8") as cf:
                json.dump(name_map, cf, ensure_ascii=False, indent=2)

    return name_map

def run_daytrade_radar():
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
                if len(df) < 20:
                    continue

                m = re.search(r"(\d{4,6})", fname)
                if not m:
                    continue
                tk = m.group(1)

                o = float(df[cols["open"]].iloc[-1])
                c = float(df[cols["close"]].iloc[-1])
                h = float(df[cols["high"]].iloc[-1])
                l = float(df[cols["low"]].iloc[-1])
                prev_c = float(df[cols["close"]].iloc[-2])
                vol = float(df[cols["volume"]].iloc[-1])
                vol_ma5 = float(df[cols["volume"]].astype(float).iloc[-6:-1].mean())

                # 只做多頭上漲當沖：必須昨日收紅K且收漲，具備基本流動性，排除>5x爆量隔日沖
                if c < 15 or c > 500 or vol < 800000 or vol_ma5 <= 0:
                    continue
                if c <= o or c <= prev_c:
                    continue

                vol_ratio = vol / vol_ma5
                if vol_ratio > 5.0:
                    continue

                closes = df[cols["close"]].astype(float)
                ma5 = float(closes.tail(5).mean())
                ma20 = float(closes.tail(20).mean())
                # 均線多頭排列保護（不做空頭破線股）
                if c < ma5 or c < ma20:
                    continue

                bias_5ma = (c - ma5) / ma5 * 100 if ma5 > 0 else 0
                amp_5d = (df[cols["high"]].astype(float).tail(5).max() - df[cols["low"]].astype(float).tail(5).min()) / c * 100
                day_range = h - l
                close_pos = (c - l) / day_range if day_range > 0 else 0.5
                upper_shadow = h - max(o, c)
                if day_range > 0 and (upper_shadow / day_range) > 0.45:
                    continue

                k_val, d_val, j_val, _, _ = calc_kdj(df, n=9)
                # 只做多頭動能（K >= D 且 J 未極端超買）
                if k_val < d_val or j_val > 100:
                    continue

                raw_nm = str(df[cols["name"]].iloc[-1]).strip() if "name" in cols else ""
                nm = raw_nm if (raw_nm and not raw_nm.isdigit() and raw_nm != tk) else name_map.get(tk, "")

                item = {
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
                    "breakout": align_tw_tick(h),
                    "support": align_tw_tick(l),
                    "tp": align_tw_tick(align_tw_tick(h) * 1.0325),
                    "sl": align_tw_tick(align_tw_tick(h) * 0.985),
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
        need = 5 - len(final_list)
        final_list.extend(fallback_list[:need])

    for x in final_list:
        x.pop("_score", None)

    os.makedirs("data", exist_ok=True)
    with open("data/daytrade_candidates.json", "w", encoding="utf-8") as f:
        json.dump(final_list, f, ensure_ascii=False, indent=2)
    print(f"⚡ 做多上漲當沖雷達完成，共選出 {len(final_list)} 檔多頭標的！")

def ensure_min_5_daytrade():
    pass

def inject_daytrade_html(*args, **kwargs):
    pass
