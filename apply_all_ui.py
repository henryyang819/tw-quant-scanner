import os, re, json
import pandas as pd
import patch_daytrade
from kdj_utils import calc_kdj

def collect_all_metrics():
    metrics = {}
    for root, dirs, files in os.walk("data"):
        for fname in files:
            if not fname.endswith(".csv"):
                continue
            low_name = fname.lower()
            if any(k in low_name for k in ["market", "taiex", "index", "daily", "disposal"]):
                continue
            fpath = os.path.join(root, fname)
            try:
                df = pd.read_csv(fpath)
                cols = {c.lower(): c for c in df.columns}
                if not all(k in cols for k in ["open", "close", "high", "low"]):
                    continue
                df = df.dropna(subset=[cols["open"], cols["close"], cols["high"], cols["low"]])
                if len(df) < 10:
                    continue

                m = re.search(r"(\d{4,6})", fname)
                if not m:
                    continue
                ticker = m.group(1)

                o = float(df[cols["open"]].iloc[-1])
                c = float(df[cols["close"]].iloc[-1])
                h = float(df[cols["high"]].iloc[-1])
                l = float(df[cols["low"]].iloc[-1])
                ma5 = float(df[cols["close"]].astype(float).tail(5).mean())

                day_range = h - l
                upper_shadow = h - max(o, c)
                bias_5ma = (c - ma5) / ma5 * 100 if ma5 > 0 else 0
                k_val, d_val, j_val, _, _ = calc_kdj(df, n=9)

                metrics[ticker] = {
                    "kdj_str": f"{k_val} / {d_val} / {j_val}",
                    "k": k_val,
                    "d": d_val,
                    "j": j_val,
                    "bias_5ma": bias_5ma,
                    "long_shadow": (day_range > 0 and (upper_shadow / day_range) > 0.55),
                    "big_black": (c < o and ((o - c) / o * 100) >= 3.0),
                    "dead_cross": (k_val < d_val and k_val > 65.0)
                }
            except Exception:
                continue
    return metrics

def build_daytrade_panel_html():
    dt_list = []
    if os.path.exists("data/daytrade_candidates.json"):
        with open("data/daytrade_candidates.json", "r", encoding="utf-8") as f:
            dt_list = json.load(f)

    rows_html = ""
    cards_html = ""
    if not dt_list:
        rows_html = '<tr><td colspan="11" style="text-align:center;padding:24px;color:#94a3b8;">今日無同時通過「健康量增＋低乖離＋K≥D 且 J≤98＋強勢收紅」濾網之當沖標的，建議觀望。</td></tr>'
        cards_html = '<div style="background:rgba(15,23,42,0.9);border:1px solid #334155;border-radius:10px;padding:18px;text-align:center;color:#94a3b8;font-size:0.88rem;">今日無符合嚴格濾網之當沖標的，建議觀望。</div>'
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
            cards_html += f"""
            <div style="background:rgba(15,23,42,0.92);border:1px solid #334155;border-radius:12px;padding:14px;color:#f8fafc;">
                <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:10px;margin-bottom:10px;">
                    <div>
                        <span style="background:rgba(56,189,248,0.18);color:#38bdf8;font-weight:bold;padding:2px 8px;border-radius:6px;font-size:0.82rem;margin-right:6px;">#{idx}</span>
                        <span style="font-weight:bold;font-size:1.05rem;">{item['ticker']} {item['name']}</span>
                    </div>
                    <div style="text-align:right;">
                        <span style="font-size:0.78rem;color:#94a3b8;">昨收</span>
                        <div style="font-weight:bold;font-size:1rem;">{item['close']}</div>
                    </div>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 8px;font-size:0.79rem;color:#cbd5e1;background:rgba(30,41,59,0.6);padding:8px 10px;border-radius:8px;margin-bottom:10px;">
                    <span>5日振幅: <strong style="color:#f59e0b;">{item['amp_5d']}%</strong></span>
                    <span>量比: <strong style="color:#34d399;">{item['vol_ratio']}x</strong></span>
                    <span>K/D/J: <strong style="color:#c084fc;">{kdj_str}</strong></span>
                    <span>乖離/收高: <strong>+{item.get('bias_5ma', 0)}% / {item.get('close_pos', 0)}%</strong></span>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:0.85rem;">
                    <div style="background:rgba(251,191,36,0.12);border:1px solid rgba(251,191,36,0.35);padding:8px 10px;border-radius:8px;">
                        <div style="color:#fde68a;font-size:0.75rem;">🚀 昨高突破點</div>
                        <div style="color:#fbbf24;font-weight:bold;font-size:1.05rem;margin-top:2px;">{item['breakout']}</div>
                    </div>
                    <div style="background:rgba(148,163,184,0.1);border:1px solid rgba(148,163,184,0.25);padding:8px 10px;border-radius:8px;">
                        <div style="color:#94a3b8;font-size:0.75rem;">🛡️ 昨低防守點</div>
                        <div style="color:#e2e8f0;font-weight:bold;font-size:1.05rem;margin-top:2px;">{item['support']}</div>
                    </div>
                    <div style="background:rgba(248,113,113,0.12);border:1px solid rgba(248,113,113,0.35);padding:8px 10px;border-radius:8px;">
                        <div style="color:#fecaca;font-size:0.75rem;">🛑 停損 (-1.5%)</div>
                        <div style="color:#f87171;font-weight:bold;font-size:1.05rem;margin-top:2px;">{item['sl']}</div>
                    </div>
                    <div style="background:rgba(74,222,128,0.12);border:1px solid rgba(74,222,128,0.35);padding:8px 10px;border-radius:8px;">
                        <div style="color:#bbf7d0;font-size:0.75rem;">🎯 停利 (+2.5%)</div>
                        <div style="color:#4ade80;font-weight:bold;font-size:1.05rem;margin-top:2px;">{item['tp']}</div>
                    </div>
                </div>
            </div>"""

    return f"""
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
        <div class="dt-desktop-table-wrap" style="overflow-x:auto;background:rgba(15,23,42,0.85);border:1px solid #334155;border-radius:10px;">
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
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        <div class="dt-mobile-cards">{cards_html}</div>
    """

def run_all():
    patch_daytrade.run_daytrade_radar()
    if hasattr(patch_daytrade, "ensure_min_5_daytrade"): patch_daytrade.ensure_min_5_daytrade()
    metrics = collect_all_metrics()
    panel_html = build_daytrade_panel_html()

    if not os.path.exists("index.html"):
        print("❌ 找不到 index.html")
        return

    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    # 移除舊版零散區塊避免衝突
    for start_tag, end_tag in [
        ("<!-- UNIFIED-QUANT-UI -->", "<!-- END-UNIFIED-QUANT-UI -->"),
        ('<script id="swing-guard-script">', '</script><!-- end-swing-guard -->'),
        ('<script id="all-tabs-kdj-script">', '</script><!-- end-all-tabs-kdj -->'),
        ("<!-- mobile-rwd-enhancer -->", "<!-- end-mobile-rwd-enhancer -->")
    ]:
        if start_tag in html and end_tag in html:
            s = html.find(start_tag)
            e = html.find(end_tag) + len(end_tag)
            if e > s:
                html = html[:s] + html[e:]

    metrics_json = json.dumps(metrics, ensure_ascii=False)
    panel_json = json.dumps(panel_html, ensure_ascii=False)

    unified_block = f"""<!-- UNIFIED-QUANT-UI -->
<style>
@media (max-width: 768px) {{
    body {{ padding: 10px !important; overflow-x: hidden !important; }}
    .dt-desktop-table-wrap {{ display: none !important; }}
    .dt-mobile-cards {{ display: flex !important; flex-direction: column !important; gap: 12px !important; }}
    table {{ font-size: 0.82rem !important; }}
    th, td {{ padding: 8px 6px !important; white-space: nowrap !important; }}
}}
@media (min-width: 769px) {{
    .dt-mobile-cards {{ display: none !important; }}
}}
</style>
<script>
(function() {{
    const ALL_METRICS = {metrics_json};
    const DT_PANEL_HTML = {panel_json};

    function renumberFirstCell(firstTd, newRank) {{
        if (!firstTd) return;
        const candidates = firstTd.querySelectorAll('*');
        for (const el of candidates) {{
            if (el.children.length === 0 && /^\\s*\\d+\\s*$/.test(el.textContent)) {{
                el.textContent = String(newRank);
                return;
            }}
        }}
        const walker = document.createTreeWalker(firstTd, NodeFilter.SHOW_TEXT, null, false);
        let node;
        while ((node = walker.nextNode())) {{
            if (/^\\s*\\d+\\s*$/.test(node.nodeValue)) {{
                node.nodeValue = String(newRank);
                return;
            }}
        }}
    }}

    function setupDaytradeTab() {{
        if (document.getElementById('daytrade-nav-btn')) return;
        // 放寬比對：尋找包含「強勢衝刺」的 button 或可點擊標籤（即使內部包有 span/icon 也抓得到）
        const btns = Array.from(document.querySelectorAll('button, a, div[role="tab"], li, div'));
        const sprintBtn = btns.find(el => {{
            const txt = (el.textContent || "").trim();
            return txt.includes('強勢衝刺') && txt.length <= 20 && el.parentElement && el.parentElement.children.length >= 2;
        }});
        if (!sprintBtn) return;

        const tabGroup = sprintBtn.parentElement;
        const siblingBtns = Array.from(tabGroup.children).filter(el => (el.textContent || "").trim().length > 0);
        if (siblingBtns.length < 2) return;

        const dtBtn = sprintBtn.cloneNode(true);
        dtBtn.id = 'daytrade-nav-btn';
        dtBtn.textContent = '⚡ 盤前當沖';
        dtBtn.removeAttribute('onclick');
        dtBtn.className = siblingBtns[siblingBtns.length - 1].className.replace(/active|selected|bg-sky-500|bg-blue-500/gi, '').trim();
        dtBtn.style.backgroundColor = 'transparent';
        dtBtn.style.color = '#cbd5e1';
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
        dtPanel.innerHTML = DT_PANEL_HTML;

        if (contentSiblings.length > 0) {{
            const lastBlock = contentSiblings[contentSiblings.length - 1];
            lastBlock.parentElement.insertBefore(dtPanel, lastBlock.nextSibling);
        }} else {{
            tabGroup.parentElement.appendChild(dtPanel);
        }}

        const activeBg = window.getComputedStyle(siblingBtns[0]).backgroundColor;
        const activeColor = window.getComputedStyle(siblingBtns[0]).color;
        let savedDisplays = [];

        dtBtn.addEventListener('click', function(e) {{
            e.preventDefault();
            e.stopPropagation();
            siblingBtns.forEach(b => {{
                b.style.backgroundColor = 'transparent';
                b.style.color = '#cbd5e1';
            }});
            dtBtn.style.backgroundColor = activeBg && activeBg !== 'rgba(0, 0, 0, 0)' ? activeBg : '#0284c7';
            dtBtn.style.color = activeColor || '#ffffff';

            if (savedDisplays.length === 0) {{
                savedDisplays = contentSiblings.map(el => el.style.display);
            }}
            contentSiblings.forEach(el => {{ el.style.display = 'none'; }});
            // 額外確保所有非當沖表格及其外層包裹區塊一併隱藏，避免上下重疊
            document.querySelectorAll('table').forEach(tbl => {{
                if (!tbl.closest('#daytrade-tab-panel')) {{
                    const wrap = tbl.parentElement || tbl;
                    wrap.dataset.prevDisplay = wrap.style.display || '';
                    wrap.style.display = 'none';
                }}
            }});
            dtPanel.style.display = 'block';
        }});

        siblingBtns.forEach(b => {{
            b.addEventListener('click', function() {{
                dtPanel.style.display = 'none';
                dtBtn.style.backgroundColor = 'transparent';
                dtBtn.style.color = '#cbd5e1';
                b.style.backgroundColor = '';
                b.style.color = '';
                contentSiblings.forEach((el, i) => {{
                    el.style.display = savedDisplays[i] !== undefined ? savedDisplays[i] : '';
                }});
                document.querySelectorAll('table').forEach(tbl => {{
                    if (!tbl.closest('#daytrade-tab-panel')) {{
                        const wrap = tbl.parentElement || tbl;
                        wrap.style.display = wrap.dataset.prevDisplay || '';
                    }}
                }});
                savedDisplays = [];
            }}, true);
        }});
    }}

    function enhanceSwingTables() {{
        document.querySelectorAll('table').forEach(table => {{
            if (table.closest('#daytrade-tab-panel')) return;
            const theadRow = table.querySelector('thead tr');
            const tbody = table.querySelector('tbody');
            if (!theadRow || !tbody) return;

            const ths = Array.from(theadRow.children);
            let rsiIdx = ths.findIndex(th => th.textContent && th.textContent.includes('RSI'));
            if (rsiIdx === -1) rsiIdx = 3;

            if (!theadRow.querySelector('.kdj-col-th')) {{
                const th = document.createElement('th');
                th.className = 'kdj-col-th';
                th.textContent = 'K / D / J (9,3,3)';
                th.style.cssText = 'padding:12px 10px;color:#c084fc;text-align:center;white-space:nowrap;';
                const refTh = ths[rsiIdx];
                if (refTh && refTh.nextSibling) theadRow.insertBefore(th, refTh.nextSibling);
                else theadRow.appendChild(th);
            }}

            const rows = Array.from(tbody.querySelectorAll('tr'));
            if (rows.length === 0) return;

            const isSprint = Array.from(document.querySelectorAll('button, div')).some(el => {{
                const t = (el.textContent || "").trim();
                const bg = window.getComputedStyle(el).backgroundColor;
                return t.includes('強勢衝刺') && t.length <= 20 && bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent';
            }});
            const jLimit = isSprint ? 112.0 : 105.0;

            let kept = [];
            let dropped = [];

            rows.forEach(tr => {{
                const text = tr.textContent || "";
                const match = text.match(/\\b(\\d{{4,6}})\\b/);
                const info = match ? ALL_METRICS[match[1]] : null;

                // 1. 插入紫色 K / D / J 欄位緊鄰 RSI 右側
                if (!tr.querySelector('.kdj-col-td')) {{
                    const tds = Array.from(tr.children);
                    if (tds.length > rsiIdx) {{
                        const td = document.createElement('td');
                        td.className = 'kdj-col-td';
                        td.textContent = info ? info.kdj_str : '-';
                        td.style.cssText = 'padding:12px 10px;text-align:center;color:#c084fc;font-weight:bold;white-space:nowrap;';
                        const refTd = tds[rsiIdx];
                        if (refTd && refTd.nextSibling) tr.insertBefore(td, refTd.nextSibling);
                        else tr.appendChild(td);
                    }}
                }}

                // 2. J 值過熱動態扣分（>85扣3分 / >95扣6分 / >105扣10分）
                if (info && !tr.dataset.kdjPenalized) {{
                    tr.dataset.kdjPenalized = "1";
                    let penalty = 0;
                    let tag = "";
                    if (info.j > 105) {{ penalty = 10; tag = "🔥J極熱"; }}
                    else if (info.j > 95) {{ penalty = 6; tag = "⚠️J偏熱"; }}
                    else if (info.j > 85) {{ penalty = 3; }}

                    if (penalty > 0) {{
                        const tds = tr.querySelectorAll('td');
                        if (tds.length >= 3) {{
                            const scoreEl = tds[2].querySelector('div, span, strong, b') || tds[2];
                            const rawScore = parseInt(scoreEl.textContent.trim(), 10);
                            if (!isNaN(rawScore)) {{
                                const adjScore = Math.max(1, rawScore - penalty);
                                scoreEl.textContent = String(adjScore);
                                scoreEl.title = `原始信心分 ${{rawScore}}，因 J=${{info.j}} 過熱扣減 ${{penalty}} 分`;
                                if (tag) {{
                                    const badge = document.createElement('div');
                                    badge.textContent = `${{tag}} (-${{penalty}})`;
                                    badge.style.cssText = 'font-size:0.7rem;color:#fbbf24;margin-top:3px;white-space:nowrap;';
                                    tds[2].appendChild(badge);
                                }}
                            }}
                        }}
                    }}
                }}

                if (!info) {{
                    kept.push(tr);
                    return;
                }}
                const isBad = info.long_shadow || info.big_black || info.bias_5ma > 9.0 || info.j > jLimit || info.dead_cross;
                if (!isBad) kept.push(tr);
                else dropped.push({{ j: info.j, tr: tr }});
            }});

            // 3. 5 檔保底機制
            if (kept.length < 5 && dropped.length > 0) {{
                dropped.sort((a, b) => a.j - b.j);
                const need = 5 - kept.length;
                kept = kept.concat(dropped.slice(0, need).map(x => x.tr));
                dropped = dropped.slice(need);
            }}

            dropped.forEach(x => {{ x.tr.style.display = 'none'; }});
            kept.forEach((tr, idx) => {{
                tr.style.display = '';
                renumberFirstCell(tr.querySelector('td'), idx + 1);
            }});
        }});
    }}

    function runAllUI() {{
        setupDaytradeTab();
        enhanceSwingTables();
    }}

    let isUpdating = false;
    const observer = new MutationObserver(() => {{
        if (isUpdating) return;
        safeRunAllUI();
    }});

    function safeRunAllUI() {{
        if (isUpdating) return;
        isUpdating = true;
        observer.disconnect();
        try {{
            runAllUI();
        }} finally {{
            isUpdating = false;
            if (document.body) {{
                observer.observe(document.body, {{ childList: true, subtree: true }});
            }}
        }}
    }}

    if (document.readyState === 'loading') {{
        document.addEventListener('DOMContentLoaded', safeRunAllUI);
    }} else {{
        safeRunAllUI();
    }}
    document.addEventListener('click', () => setTimeout(safeRunAllUI, 50));
}})();
</script>
<!-- END-UNIFIED-QUANT-UI -->"""

    html = html.replace("</body>", unified_block + "\n</body>") if "</body>" in html else html + unified_block
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"🎉 已成功將統合版 UI 與 KDJ 引擎（共 {len(metrics)} 檔指標）寫入 index.html！")

if __name__ == "__main__":
    run_all()
