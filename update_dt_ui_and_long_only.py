import os, re, json

# 1. 更新 patch_daytrade.py：嚴格限定「做多上漲當沖」（收紅K、站上5MA/20MA、K>=D、不做放空）並補齊中文股名
dt_logic = '''import os, re, json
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

                m = re.search(r"(\\d{4,6})", fname)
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
                    "tp": align_tw_tick(c * 1.025),
                    "sl": align_tw_tick(c * 0.985),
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
'''

with open("patch_daytrade.py", "w", encoding="utf-8") as f:
    f.write(dt_logic)
print("✅ 已更新 patch_daytrade.py 為純做多上漲當沖邏輯！")

# 2. 更新 apply_all_ui.py：統一三頁表格視覺（圓圈編號＋中文名在左代號在右）＋停利紅色/停損綠色互換
with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    ui_code = f.read()

new_builder = '''def build_daytrade_panel_html():
    dt_list = []
    if os.path.exists("data/daytrade_candidates.json"):
        with open("data/daytrade_candidates.json", "r", encoding="utf-8") as f:
            dt_list = json.load(f)

    rows_html = ""
    cards_html = ""
    if not dt_list:
        rows_html = '<tr><td colspan="8" style="text-align:center;padding:28px;color:#94a3b8;">今日無同時符合「站上雙均線＋收紅K＋K≥D 且 J≤96＋健康量增」之做多當沖標的，建議保留現金觀望。</td></tr>'
        cards_html = '<div style="background:rgba(15,23,42,0.9);border:1px solid #334155;border-radius:10px;padding:18px;text-align:center;color:#94a3b8;font-size:0.88rem;">今日無符合做多濾網之當沖標的，建議觀望。</div>'
    else:
        for idx, item in enumerate(dt_list, 1):
            kdj_str = f"{item.get('k', '-')} / {item.get('d', '-')} / {item.get('j', '-')}"
            display_name = item['name'] if item.get('name') else item['ticker']
            display_code = item['ticker'] if item.get('name') else ""
            rows_html += f"""
            <tr style="border-bottom:1px solid rgba(148,163,184,0.12);transition:background 0.15s;" onmouseover="this.style.background='rgba(30,41,59,0.45)'" onmouseout="this.style.background='transparent'">
                <td style="padding:16px 14px;text-align:left;white-space:nowrap;">
                    <div style="display:flex;align-items:center;gap:12px;">
                        <span style="display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:50%;background:#1e293b;border:1px solid #334155;color:#cbd5e1;font-size:0.82rem;font-weight:700;flex-shrink:0;">{idx}</span>
                        <div>
                            <div style="display:flex;align-items:baseline;gap:7px;">
                                <span style="font-size:1.05rem;font-weight:700;color:#f8fafc;">{display_name}</span>
                                <span style="font-size:0.86rem;color:#94a3b8;font-family:monospace;">{display_code}</span>
                            </div>
                            <div style="display:flex;gap:6px;margin-top:5px;">
                                <span style="font-size:0.72rem;padding:2px 7px;border-radius:5px;background:rgba(245,158,11,0.14);border:1px solid rgba(245,158,11,0.3);color:#fbbf24;">5日振幅 {item['amp_5d']}%</span>
                                <span style="font-size:0.72rem;padding:2px 7px;border-radius:5px;background:rgba(56,189,248,0.14);border:1px solid rgba(56,189,248,0.3);color:#38bdf8;">量比 {item['vol_ratio']}x</span>
                            </div>
                        </div>
                    </div>
                </td>
                <td style="padding:16px 12px;text-align:right;font-size:1.05rem;font-weight:700;color:#f8fafc;white-space:nowrap;">{item['close']:.2f}</td>
                <td style="padding:16px 12px;text-align:center;color:#c084fc;font-weight:700;font-size:0.95rem;white-space:nowrap;">{kdj_str}</td>
                <td style="padding:16px 12px;text-align:center;color:#cbd5e1;font-size:0.88rem;white-space:nowrap;">+{item.get('bias_5ma', 0)}% / {item.get('close_pos', 0)}%</td>
                <td style="padding:16px 14px;text-align:left;white-space:nowrap;">
                    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                        <span style="padding:4px 9px;border-radius:6px;background:#1e293b;border:1px solid #334155;color:#e2e8f0;font-size:0.8rem;font-weight:600;">突破 ≥ {item['breakout']}</span>
                        <span style="padding:4px 9px;border-radius:6px;background:rgba(244,63,94,0.16);border:1px solid rgba(244,63,94,0.38);color:#fda4af;font-size:0.8rem;font-weight:700;">停利 +2.5% {item['tp']}</span>
                        <span style="padding:4px 9px;border-radius:6px;background:rgba(16,185,129,0.16);border:1px solid rgba(16,185,129,0.38);color:#6ee7b7;font-size:0.8rem;font-weight:700;">停損 -1.5% {item['sl']}</span>
                    </div>
                </td>
                <td style="padding:16px 12px;text-align:right;color:#94a3b8;font-size:0.88rem;white-space:nowrap;">{item['support']}</td>
            </tr>"""
            cards_html += f"""
            <div style="background:rgba(15,23,42,0.92);border:1px solid #334155;border-radius:12px;padding:14px;color:#f8fafc;">
                <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:10px;margin-bottom:10px;">
                    <div style="display:flex;align-items:center;gap:10px;">
                        <span style="display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:50%;background:#1e293b;border:1px solid #334155;color:#cbd5e1;font-size:0.8rem;font-weight:700;">{idx}</span>
                        <span style="font-weight:700;font-size:1.05rem;">{display_name}</span>
                        <span style="font-size:0.85rem;color:#94a3b8;font-family:monospace;">{display_code}</span>
                    </div>
                    <div style="text-align:right;">
                        <span style="font-size:0.75rem;color:#94a3b8;">昨收</span>
                        <div style="font-weight:700;font-size:1rem;">{item['close']:.2f}</div>
                    </div>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 8px;font-size:0.79rem;color:#cbd5e1;background:rgba(30,41,59,0.6);padding:8px 10px;border-radius:8px;margin-bottom:10px;">
                    <span>5日振幅: <strong style="color:#fbbf24;">{item['amp_5d']}%</strong></span>
                    <span>量比: <strong style="color:#38bdf8;">{item['vol_ratio']}x</strong></span>
                    <span>K/D/J: <strong style="color:#c084fc;">{kdj_str}</strong></span>
                    <span>乖離/收高: <strong>+{item.get('bias_5ma', 0)}% / {item.get('close_pos', 0)}%</strong></span>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:0.85rem;">
                    <div style="background:rgba(30,41,59,0.85);border:1px solid #475569;padding:8px 10px;border-radius:8px;">
                        <div style="color:#cbd5e1;font-size:0.75rem;">🚀 突破買進點</div>
                        <div style="color:#f8fafc;font-weight:bold;font-size:1.05rem;margin-top:2px;">≥ {item['breakout']}</div>
                    </div>
                    <div style="background:rgba(30,41,59,0.55);border:1px solid #334155;padding:8px 10px;border-radius:8px;">
                        <div style="color:#94a3b8;font-size:0.75rem;">🛡️ 昨低防守點</div>
                        <div style="color:#cbd5e1;font-weight:bold;font-size:1.05rem;margin-top:2px;">{item['support']}</div>
                    </div>
                    <div style="background:rgba(244,63,94,0.14);border:1px solid rgba(244,63,94,0.4);padding:8px 10px;border-radius:8px;">
                        <div style="color:#fda4af;font-size:0.75rem;">🎯 停利 (+2.5%)</div>
                        <div style="color:#fb7185;font-weight:bold;font-size:1.05rem;margin-top:2px;">{item['tp']}</div>
                    </div>
                    <div style="background:rgba(16,185,129,0.14);border:1px solid rgba(16,185,129,0.4);padding:8px 10px;border-radius:8px;">
                        <div style="color:#6ee7b7;font-size:0.75rem;">🛑 停損 (-1.5%)</div>
                        <div style="color:#34d399;font-weight:bold;font-size:1.05rem;margin-top:2px;">{item['sl']}</div>
                    </div>
                </div>
            </div>"""

    return f"""
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
            <div style="font-size:0.86rem;color:#94a3b8;">
                做多當沖規則：<span style="color:#e2e8f0;">站上 5MA/20MA 且昨日收紅K</span> → <span style="color:#c084fc;">K≥D 且 J≤100</span> → <span style="color:#fbbf24;">突破昨高順勢做多（不做放空）</span>
            </div>
        </div>
        <div class="dt-desktop-table-wrap" style="overflow-x:auto;background:rgba(15,23,42,0.85);border:1px solid #1e293b;border-radius:12px;">
            <table style="width:100%;border-collapse:collapse;font-size:0.9rem;color:#f8fafc;">
                <thead>
                    <tr style="background:rgba(15,23,42,0.95);color:#94a3b8;border-bottom:1px solid #1e293b;font-size:0.84rem;">
                        <th style="padding:14px 14px;text-align:left;">排名 / 標的</th>
                        <th style="padding:14px 12px;text-align:right;">昨收價</th>
                        <th style="padding:14px 12px;text-align:center;color:#c084fc;">K / D / J (9,3,3)</th>
                        <th style="padding:14px 12px;text-align:center;">5MA乖離 / 收高</th>
                        <th style="padding:14px 14px;text-align:left;">Tick 對齊當沖限價參考（紅利綠損）</th>
                        <th style="padding:14px 12px;text-align:right;">昨低防守</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        <div class="dt-mobile-cards">{cards_html}</div>
    """
'''

start_idx = ui_code.find("def build_daytrade_panel_html():")
end_idx = ui_code.find("def run_all():")
assert start_idx != -1 and end_idx != -1, "未找到 build_daytrade_panel_html"
ui_code = ui_code[:start_idx] + new_builder + "\n" + ui_code[end_idx:]

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(ui_code)
print("✅ 已同步三頁視覺風格（圓圈編號＋中文股名代號排列＋停利紅/停損綠）！")
