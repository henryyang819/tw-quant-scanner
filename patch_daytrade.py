import os, glob, json
import pandas as pd
import numpy as np
from kdj_utils import calc_kdj

def tick_align(price, direction="nearest"):
    if price < 10: step = 0.01
    elif price < 50: step = 0.05
    elif price < 100: step = 0.1
    elif price < 500: step = 0.5
    elif price < 1000: step = 1.0
    else: step = 5.0
    if direction == "up":
        return round(np.ceil(price / step) * step, 2)
    elif direction == "down":
        return round(np.floor(price / step) * step, 2)
    return round(round(price / step) * step, 2)

def run_daytrade_radar():
    csv_files = glob.glob("data/*.csv")
    candidates = []
    fallback_candidates = []
    for f in csv_files:
        base = os.path.basename(f)
        if any(k in base.lower() for k in ["market", "taiex", "index"]):
            continue
        try:
            df = pd.read_csv(f)
            cols = {c.lower(): c for c in df.columns}
            if not all(k in cols for k in ["open", "close", "high", "low", "volume"]):
                continue
            df = df.dropna(subset=[cols["open"], cols["close"], cols["high"], cols["low"], cols["volume"]])
            if len(df) < 12:
                continue

            open_p = df[cols["open"]].astype(float)
            close = df[cols["close"]].astype(float)
            high = df[cols["high"]].astype(float)
            low = df[cols["low"]].astype(float)
            vol = df[cols["volume"]].astype(float)

            last_open = open_p.iloc[-1]
            last_close = close.iloc[-1]
            prev_close = close.iloc[-2]
            last_high = high.iloc[-1]
            last_low = low.iloc[-1]
            last_vol = vol.iloc[-1]
            vol_lots = last_vol / 1000.0 if last_vol > 50000 else last_vol

            if not (20 <= last_close <= 300) or vol_lots < 3000:
                continue

            ma5 = close.tail(5).mean()
            vol_ma5 = vol.tail(5).mean()
            if last_close <= ma5 or vol_ma5 <= 0:
                continue

            # 【修正機制 1】乖離率過熱冷卻
            bias_5ma = (last_close - ma5) / ma5 * 100
            gain_3d = (last_close - close.iloc[-4]) / close.iloc[-4] * 100 if len(close) >= 4 else 0
            if bias_5ma > 6.5 or gain_3d >= 15.0:
                continue

            # 【修正機制 2】K線收盤強度檢核
            day_range = last_high - last_low
            close_pos = (last_close - last_low) / day_range if day_range > 0 else 0
            if last_close < last_open or close_pos < 0.60:
                continue

            # 【修正機制 3】健康量比區間
            vol_ratio = last_vol / vol_ma5
            if vol_ratio < 1.5 or vol_ratio > 4.5:
                continue

            # 【修正機制 4】KDJ(9,3,3) 動能與防 J 值破百倒貨濾網
            k_val, d_val, j_val, _, _ = calc_kdj(df, n=9)
            if k_val < d_val or j_val > 98.0:
                continue

            amp_5d = ((high.tail(5) - low.tail(5)) / close.shift(1).tail(5) * 100).mean()
            if amp_5d < 3.5:
                continue

            ticker = base.replace(".csv", "").replace(".TW", "").replace(".TWO", "")
            name = str(df[cols["name"]].iloc[-1]) if "name" in cols else ticker

            breakout = tick_align(last_high, "up")
            support = tick_align(last_low, "down")
            sl_price = tick_align(breakout * 0.985, "down")
            tp_price = tick_align(breakout * 1.025, "up")

            # 綜合動能品質評分（加入 KDJ 黃金開口加權）
            kd_spread = max(0.0, k_val - d_val)
            score = round(vol_ratio * 20 + amp_5d * 8 + close_pos * 22 + kd_spread * 0.8 - bias_5ma * 2, 1)

            candidates.append({
                "ticker": ticker,
                "name": name,
                "close": round(last_close, 2),
                "vol_lots": int(round(vol_lots)),
                "vol_ratio": round(vol_ratio, 2),
                "amp_5d": round(amp_5d, 2),
                "bias_5ma": round(bias_5ma, 1),
                "close_pos": int(round(close_pos * 100)),
                "k": k_val,
                "d": d_val,
                "j": j_val,
                "breakout": breakout,
                "support": support,
                "sl": sl_price,
                "tp": tp_price,
                "score": score
            })
        except Exception:
            continue

    candidates.sort(key=lambda x: x["score"], reverse=True)
    os.makedirs("data", exist_ok=True)
    with open("data/daytrade_candidates.json", "w", encoding="utf-8") as out:
        json.dump(candidates[:10], out, ensure_ascii=False, indent=2)
    print(f"⚡ 盤前當沖雷達（含 KDJ 9,3,3 動能與 J<=98 濾網）運算完成，共篩出 {len(candidates)} 檔標的。")

def inject_daytrade_html():
    if not os.path.exists("index.html"):
        return
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    if "daytrade-tab-panel" in html:
        return

    dt_list = []
    if os.path.exists("data/daytrade_candidates.json"):
        with open("data/daytrade_candidates.json", "r", encoding="utf-8") as f:
            dt_list = json.load(f)

    rows_html = ""
    if not dt_list:
        rows_html = '<tr><td colspan="11" style="text-align:center;padding:24px;color:#94a3b8;">今日無同時通過「健康量增＋低乖離＋K≥D 且 J≤98＋強勢收紅」濾網之當沖標的，建議觀望。</td></tr>'
    else:
        for idx, item in enumerate(dt_list, 1):
            kdj_str = f"{item.get('k', '-')}/{item.get('d', '-')}/{item.get('j', '-')}"
            rows_html += f"""
            <tr style="border-bottom:1px solid rgba(148,163,184,0.15);">
                <td style="padding:12px 8px;font-weight:bold;color:#38bdf8;">#{idx}</td>
                <td style="padding:12px 8px;font-weight:bold;">{item['ticker']} {item['name']}</td>
                <td style="padding:12px 8px;text-align:right;">{item['close']}</td>
                <td style="padding:12px 8px;text-align:right;color:#f59e0b;font-weight:bold;">{item['amp_5d']}%</td>
                <td style="padding:12px 8px;text-align:right;color:#34d399;font-weight:bold;">{item['vol_ratio']}x</td>
                <td style="padding:12px 8px;text-align:right;color:#c084fc;font-weight:bold;">{kdj_str}</td>
                <td style="padding:12px 8px;text-align:right;color:#cbd5e1;">+{item.get('bias_5ma', 0)}% / {item.get('close_pos', 0)}%</td>
                <td style="padding:12px 8px;text-align:right;color:#fbbf24;font-weight:bold;">{item['breakout']}</td>
                <td style="padding:12px 8px;text-align:right;color:#94a3b8;">{item['support']}</td>
                <td style="padding:12px 8px;text-align:right;color:#f87171;">{item['sl']}</td>
                <td style="padding:12px 8px;text-align:right;color:#4ade80;font-weight:bold;">{item['tp']}</td>
            </tr>"""

    panel_inner = f"""
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:16px;">
            <h2 style="margin:0;font-size:1.25rem;color:#fbbf24;">⚡ 盤前當沖雷達（KDJ 動能＋防隔日沖版）</h2>
            <span style="font-size:0.83rem;background:rgba(30,41,59,0.9);border:1px solid #334155;padding:5px 12px;border-radius:20px;color:#cbd5e1;">濾網：K≥D 且 J≤98 ｜ 量比 1.5~4.5x ｜ 5MA乖離 ≤ 6.5% ｜ 紅K收高 ≥ 60%</span>
        </div>
        <div style="background:rgba(30,41,59,0.75);border-left:4px solid #fbbf24;padding:12px 16px;border-radius:6px;margin-bottom:18px;font-size:0.9rem;line-height:1.65;color:#e2e8f0;">
            <strong>📋 防追高修正機制與開盤紀律：</strong><br>
            1. <strong>四道防殺濾網：</strong>已整合 <strong>KDJ(9,3,3)</strong> 濾網（要求 K≥D 多頭開口且 <strong>J ≤ 98</strong> 防極端超買反轉），並剔除 5MA 乖離 &gt; 6.5%、量比 &gt; 4.5x 及長上影線股。<br>
            2. <strong>開盤進場確認：</strong>09:00–09:15 觀察股價<strong>站穩「昨高突破點」</strong>且<strong>內外盤比 &gt; 1.2</strong> 再順勢切入，開高走低跌破開盤 15 分鐘低點直接放棄。<br>
            3. <strong>風控與帳戶規則：</strong>觸及<strong>停損（-1.5%）</strong>無條件市價停損；達<strong>停利（+2.5%）</strong>分批獲利。現股當沖享證交稅減半；同日二次進出券商採「先進先出」計算均價。
        </div>
        <div style="overflow-x:auto;background:rgba(15,23,42,0.85);border:1px solid #334155;border-radius:10px;">
            <table style="width:100%;border-collapse:collapse;font-size:0.9rem;color:#f8fafc;">
                <thead>
                    <tr style="background:rgba(30,41,59,0.95);color:#94a3b8;text-align:right;border-bottom:2px solid #334155;">
                        <th style="padding:12px 8px;text-align:left;">排名</th>
                        <th style="padding:12px 8px;text-align:left;">代號名稱</th>
                        <th style="padding:12px 8px;">昨收</th>
                        <th style="padding:12px 8px;">5日振幅</th>
                        <th style="padding:12px 8px;">量比</th>
                        <th style="padding:12px 8px;color:#c084fc;">K / D / J</th>
                        <th style="padding:12px 8px;">5MA乖離/收高</th>
                        <th style="padding:12px 8px;color:#fbbf24;">昨高突破</th>
                        <th style="padding:12px 8px;">昨低防守</th>
                        <th style="padding:12px 8px;color:#f87171;">停損(-1.5%)</th>
                        <th style="padding:12px 8px;color:#4ade80;">停利(+2.5%)</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>
    """

    panel_json = json.dumps(panel_inner)

    tab_script = f"""
    <script>
    (function() {{
        function setupDayTradeTab() {{
            const candidates = Array.from(document.querySelectorAll('button, a, div[role="tab"], span, li'));
            const sprintBtn = candidates.find(el => el.children.length === 0 && el.textContent && el.textContent.includes('強勢衝刺'));
            if (!sprintBtn) return;

            const tabGroup = sprintBtn.parentElement;
            const siblingBtns = Array.from(tabGroup.children).filter(el => el.textContent.trim().length > 0);
            if (siblingBtns.length < 2) return;

            const dtBtn = sprintBtn.cloneNode(true);
            dtBtn.id = 'daytrade-nav-btn';
            dtBtn.textContent = '⚡ 盤前當沖';
            dtBtn.removeAttribute('onclick');
            dtBtn.className = siblingBtns[siblingBtns.length - 1].className.replace(/active|selected/gi, '').trim();
            tabGroup.appendChild(dtBtn);

            let container = tabGroup.parentElement;
            let contentSiblings = [];
            while (container && container !== document.body) {{
                const blocks = Array.from(container.children).filter(el => el !== tabGroup && !el.contains(tabGroup) && el.offsetHeight > 40);
                if (blocks.length >= 1) {{
                    contentSiblings = blocks;
                    break;
                }}
                container = container.parentElement;
            }}

            const dtPanel = document.createElement('div');
            dtPanel.id = 'daytrade-tab-panel';
            dtPanel.style.display = 'none';
            dtPanel.style.marginTop = '18px';
            dtPanel.innerHTML = {panel_json};

            if (contentSiblings.length > 0) {{
                const lastBlock = contentSiblings[contentSiblings.length - 1];
                lastBlock.parentElement.insertBefore(dtPanel, lastBlock.nextSibling);
            }} else {{
                tabGroup.parentElement.appendChild(dtPanel);
            }}

            const activeClasses = Array.from(siblingBtns[0].classList).filter(c => !siblingBtns[1].classList.contains(c));
            const inactiveClasses = Array.from(siblingBtns[1].classList).filter(c => !siblingBtns[0].classList.contains(c));
            const activeBg = window.getComputedStyle(siblingBtns[0]).backgroundColor;
            const activeColor = window.getComputedStyle(siblingBtns[0]).color;
            const inactiveBg = window.getComputedStyle(siblingBtns[1]).backgroundColor;
            const inactiveColor = window.getComputedStyle(siblingBtns[1]).color;

            let savedDisplays = [];

            dtBtn.addEventListener('click', function(e) {{
                e.preventDefault();
                e.stopPropagation();

                siblingBtns.forEach(b => {{
                    activeClasses.forEach(c => b.classList.remove(c));
                    inactiveClasses.forEach(c => b.classList.add(c));
                    b.style.backgroundColor = inactiveBg;
                    b.style.color = inactiveColor;
                }});
                inactiveClasses.forEach(c => dtBtn.classList.remove(c));
                activeClasses.forEach(c => dtBtn.classList.add(c));
                dtBtn.style.backgroundColor = activeBg;
                dtBtn.style.color = activeColor;

                if (savedDisplays.length === 0) {{
                    savedDisplays = contentSiblings.map(el => el.style.display);
                }}
                contentSiblings.forEach(el => {{ el.style.display = 'none'; }});
                dtPanel.style.display = 'block';
            }});

            siblingBtns.forEach(b => {{
                b.addEventListener('click', function() {{
                    dtPanel.style.display = 'none';
                    activeClasses.forEach(c => dtBtn.classList.remove(c));
                    inactiveClasses.forEach(c => dtBtn.classList.add(c));
                    dtBtn.style.backgroundColor = inactiveBg;
                    dtBtn.style.color = inactiveColor;

                    contentSiblings.forEach((el, i) => {{
                        el.style.display = savedDisplays[i] !== undefined ? savedDisplays[i] : '';
                    }});
                    savedDisplays = [];
                }}, true);
            }});
        }}

        if (document.readyState === 'loading') {{
            document.addEventListener('DOMContentLoaded', setupDayTradeTab);
        }} else {{
            setupDayTradeTab();
        }}
    }})();
    </script>
    """

    if "</body>" in html:
        html = html.replace("</body>", tab_script + "\n</body>")
    else:
        html += tab_script

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("🎨 已將含 KDJ(9,3,3) 數值之「⚡ 盤前當沖」寫入 index.html！")

if __name__ == "__main__":
    run_daytrade_radar()
    inject_daytrade_html()


def ensure_min_5_daytrade():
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
                m = re.search(r"(\d{4,6})", fname)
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
