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
        rows_html = '<tr><td colspan="6" style="text-align:center;padding:28px;color:#94a3b8;">今日無同時符合「站上雙均線＋收紅K＋K≥D 且 J≤100＋健康量增」之做多當沖標的，建議保留現金觀望。</td></tr>'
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
                    <div style="display:flex;align-items:center;gap:6px;flex-wrap:nowrap;">
                        <span style="padding:4px 9px;border-radius:6px;background:#1e293b;border:1px solid #334155;color:#e2e8f0;font-size:0.8rem;font-weight:600;">突破 ≥ {item['breakout']}</span>
                        <span style="padding:4px 9px;border-radius:6px;background:rgba(244,63,94,0.16);border:1px solid rgba(244,63,94,0.38);color:#fda4af;font-size:0.8rem;font-weight:700;">停利 +3.0%(含稅費) {item['tp']}</span>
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

JS_TEMPLATE = """<!-- UNIFIED-QUANT-UI -->
<style>
@media (max-width: 768px) {
    body { padding: 10px !important; overflow-x: hidden !important; }
    .dt-desktop-table-wrap { display: none !important; }
    .dt-mobile-cards { display: flex !important; flex-direction: column !important; gap: 12px !important; }
    table { font-size: 0.82rem !important; }
    th, td { padding: 8px 6px !important; white-space: nowrap !important; }
}
@media (min-width: 769px) {
    .dt-mobile-cards { display: none !important; }
}
</style>
<script>
(function() {
    const ALL_METRICS = __METRICS_JSON__;
    const DT_PANEL_HTML = __DT_PANEL_HTML__;

    function renumberFirstCell(firstTd, newRank) {
        if (!firstTd) return;
        const candidates = firstTd.querySelectorAll('*');
        for (const el of candidates) {
            if (el.children.length === 0 && /^[0-9]+$/.test((el.textContent || "").trim())) {
                (el.textContent || "").trim() = String(newRank);
                return;
            }
        }
        const walker = document.createTreeWalker(firstTd, NodeFilter.SHOW_TEXT, null, false);
        let node;
        while ((node = walker.nextNode())) {
            if (/^[0-9]+$/.test(node.nodeValue)) {
                node.nodeValue = String(newRank);
                return;
            }
        }
    }

    function setupDaytradeTab() {
        if (document.getElementById('daytrade-nav-btn')) return;
        const btns = Array.from(document.querySelectorAll('button, a, div[role="tab"], li, div'));
        const sprintBtn = btns.find(el => {
            const txt = ((el.textContent || "").trim() || "").trim();
            return txt.includes('強勢衝刺') && txt.length <= 20 && el.parentElement && el.parentElement.children.length >= 2;
        });
        if (!sprintBtn) return;

        const tabGroup = sprintBtn.parentElement;
        tabGroup.style.display = 'inline-flex';
        tabGroup.style.flexWrap = 'nowrap';
        tabGroup.style.alignItems = 'center';
        tabGroup.style.flexShrink = '0';

        const siblingBtns = Array.from(tabGroup.children).filter(el => ((el.textContent || "").trim() || "").trim().length > 0);
        if (siblingBtns.length < 2) return;
        siblingBtns.forEach(b => {
            b.style.whiteSpace = 'nowrap';
            b.style.flexShrink = '0';
        });

        const dtBtn = sprintBtn.cloneNode(true);
        dtBtn.id = 'daytrade-nav-btn';
        dtBtn.textContent = '⚡ 盤前當沖';
        dtBtn.removeAttribute('onclick');
        dtBtn.className = siblingBtns[siblingBtns.length - 1].className.replace(/active|selected|bg-sky-500|bg-blue-500/gi, '').trim();
        dtBtn.style.backgroundColor = 'transparent';
        dtBtn.style.color = '#cbd5e1';
        dtBtn.style.whiteSpace = 'nowrap';
        dtBtn.style.flexShrink = '0';
        tabGroup.appendChild(dtBtn);

        let headerBar = tabGroup;
        while (headerBar.parentElement && headerBar.parentElement !== document.body) {
            if (headerBar.parentElement.querySelector('table') !== null) {
                break;
            }
            headerBar = headerBar.parentElement;
        }

        const dtPanel = document.createElement('div');
        dtPanel.id = 'daytrade-tab-panel';
        dtPanel.style.display = 'none';
        dtPanel.style.width = '100%';
        dtPanel.style.clear = 'both';
        dtPanel.style.marginTop = '18px';
        dtPanel.innerHTML = DT_PANEL_HTML;

        if (headerBar.parentElement) {
            headerBar.parentElement.insertBefore(dtPanel, headerBar.nextSibling);
        } else {
            document.body.appendChild(dtPanel);
        }

        const activeBg = window.getComputedStyle(siblingBtns[0]).backgroundColor;
        const activeColor = window.getComputedStyle(siblingBtns[0]).color;

        dtBtn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            siblingBtns.forEach(b => {
                b.style.backgroundColor = 'transparent';
                b.style.color = '#cbd5e1';
            });
            dtBtn.style.backgroundColor = activeBg && activeBg !== 'rgba(0, 0, 0, 0)' ? activeBg : '#0284c7';
            dtBtn.style.color = activeColor || '#ffffff';

            document.querySelectorAll('table').forEach(tbl => {
                if (!tbl.closest('#daytrade-tab-panel')) {
                    let card = tbl;
                    while (card.parentElement && card.parentElement !== dtPanel.parentElement && !card.parentElement.contains(tabGroup)) {
                        card = card.parentElement;
                    }
                    card.dataset.prevDisplay = card.style.display || '';
                    card.style.display = 'none';
                }
            });
            dtPanel.style.display = 'block';
        });

        siblingBtns.forEach(b => {
            b.addEventListener('click', function() {
                dtPanel.style.display = 'none';
                dtBtn.style.backgroundColor = 'transparent';
                dtBtn.style.color = '#cbd5e1';
                b.style.backgroundColor = '';
                b.style.color = '';
                document.querySelectorAll('table').forEach(tbl => {
                    if (!tbl.closest('#daytrade-tab-panel')) {
                        let card = tbl;
                        while (card.parentElement && card.parentElement !== dtPanel.parentElement && !card.parentElement.contains(tabGroup)) {
                            card = card.parentElement;
                        }
                        card.style.display = card.dataset.prevDisplay || '';
                    }
                });
            }, true);
        });
    }

    function enhanceSwingTables() {
        
        document.querySelectorAll('table').forEach(table => {
            if (table.closest('#daytrade-tab-panel')) return;
            const theadRow = table.querySelector('thead tr');
            const tbody = table.querySelector('tbody');
            if (!theadRow || !tbody) return;

            const ths = Array.from(theadRow.children);
            let rsiIdx = ths.findIndex(th => th.textContent && th.textContent.includes('RSI'));
            if (rsiIdx === -1) rsiIdx = 3;

            if (!theadRow.querySelector('.kdj-col-th')) {
                const th = document.createElement('th');
                th.className = 'kdj-col-th';
                th.textContent = 'K / D / J (9,3,3)';
                th.style.cssText = 'padding:12px 10px;color:#c084fc;text-align:center;white-space:nowrap;';
                const refTh = ths[rsiIdx];
                if (refTh && refTh.nextSibling) theadRow.insertBefore(th, refTh.nextSibling);
                else theadRow.appendChild(th);
            }

            const rows = Array.from(tbody.querySelectorAll('tr'));
            if (rows.length === 0) return;

            const isSprint = Array.from(document.querySelectorAll('button, div')).some(el => {
                const t = ((el.textContent || "").trim() || "").trim();
                const bg = window.getComputedStyle(el).backgroundColor;
                return t.includes('強勢衝刺') && t.length <= 20 && bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent';
            });
            const jLimit = isSprint ? 112.0 : 105.0;

            let kept = [];
            let dropped = [];

            rows.forEach(tr => {
                const text = tr.textContent || "";
                const match = text.match(/\\b(\\d{4,6})\\b/);
                const info = match ? ALL_METRICS[match[1]] : null;

                if (!tr.querySelector('.kdj-col-td')) {
                    const tds = Array.from(tr.children);
                    if (tds.length > rsiIdx) {
                        const td = document.createElement('td');
                        td.className = 'kdj-col-td';
                        td.textContent = info ? info.kdj_str : '-';
                        td.style.cssText = 'padding:12px 10px;text-align:center;color:#c084fc;font-weight:bold;white-space:nowrap;';
                        const refTd = tds[rsiIdx];
                        if (refTd && refTd.nextSibling) tr.insertBefore(td, refTd.nextSibling);
                        else tr.appendChild(td);
                    }
                }

                if (info && !tr.dataset.kdjPenalized) {
                    tr.dataset.kdjPenalized = "1";
                    let penalty = 0;
                    let tag = "";
                    if (info.j > 105) { penalty = 10; tag = "🔥J極熱"; }
                    else if (info.j > 95) { penalty = 6; tag = "⚠️J偏熱"; }
                    else if (info.j > 85) { penalty = 3; }

                    if (penalty > 0) {
                        const tds = tr.querySelectorAll('td');
                        if (tds.length >= 3) {
                            const scoreEl = tds[2].querySelector('div, span, strong, b') || tds[2];
                            const rawScore = parseInt(scoreEl.textContent.trim(), 10);
                            if (!isNaN(rawScore)) {
                                const adjScore = Math.max(1, rawScore - penalty);
                                scoreEl.textContent = String(adjScore);
                                scoreEl.title = `原始信心分 ${rawScore}，因 J=${info.j} 過熱扣減 ${penalty} 分`;
                                if (tag) {
                                    const badge = document.createElement('div');
                                    badge.textContent = `${tag} (-${penalty})`;
                                    badge.style.cssText = 'font-size:0.7rem;color:#fbbf24;margin-top:3px;white-space:nowrap;';
                                    tds[2].appendChild(badge);
                                }
                            }
                        }
                    }
                }


                // 3. 以「買限價」為基準重新計算前兩頁的 +5%、+8%、+10%、-3.5%、-4.5% 並對齊台股 Tick
                if (!tr.dataset.limitRecalculated) {
                    const limitSpan = Array.from(tr.querySelectorAll('span, div')).find(el =>
                        el.children.length === 0 && /買限\s*[≤<=]\s*([\d.]+)/.test((el.textContent || "").trim() || "")
                    );
                    if (limitSpan) {
                        const mLim = (limitSpan.textContent || "").match(/買限\s*[≤<=]\s*([\d.]+)/);
                        if (mLim) {
                            const buyLimit = parseFloat(mLim[1]);
                            const alignTwTick = (p) => {
                                let step = 0.01;
                                if (p >= 1000) step = 5.0;
                                else if (p >= 500) step = 1.0;
                                else if (p >= 100) step = 0.5;
                                else if (p >= 50) step = 0.1;
                                else if (p >= 10) step = 0.05;
                                return Number((Math.round(p / step) * step).toFixed(2));
                            };
                            Array.from(tr.querySelectorAll('span, div')).forEach(pill => {
                                if (pill === limitSpan || pill.children.length > 0) return;
                                const txt = (pill.textContent || "").trim();
                                const mPct = txt.match(/^([+-]\d+(?:\.\d+)?)%\s+[\d.]+$/);
                                if (mPct) {
                                    const pct = parseFloat(mPct[1]);
                                    const newPrice = alignTwTick(buyLimit * (1 + pct / 100));
                                    pill.textContent = `${mPct[1]}% ${newPrice}`;
                                    pill.title = `已改以買限價 ${buyLimit} 為基準計算 (${mPct[1]}%)`;
                                }
                            });
                            tr.dataset.limitRecalculated = "1";
                            const limitTd = tr.children[5];
                            if (limitTd && !limitTd.dataset.twoRowFormatted) {
                                const pills = Array.from(limitTd.querySelectorAll('span, div')).filter(
                                    el => el.children.length === 0 && (el.textContent.includes('買限') || /^[+-]\d+(?:\.\d+)?%/.test((el.textContent || '').trim()))
                                );
                                if (pills.length >= 2) {
                                    const buyPill = pills.find(p => p.textContent.includes('買限'));
                                    const targetPills = pills.filter(p => p !== buyPill);
                                    const wrapper = document.createElement('div');
                                    wrapper.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5px;';
                                    if (buyPill) {
                                        const row1 = document.createElement('div');
                                        row1.style.cssText = 'display:flex;justify-content:center;';
                                        row1.appendChild(buyPill);
                                        wrapper.appendChild(row1);
                                    }
                                    if (targetPills.length > 0) {
                                        const row2 = document.createElement('div');
                                        row2.style.cssText = 'display:flex;justify-content:center;align-items:center;gap:6px;flex-wrap:nowrap;';
                                        targetPills.forEach(p => row2.appendChild(p));
                                        wrapper.appendChild(row2);
                                    }
                                    limitTd.innerHTML = '';
                                    limitTd.appendChild(wrapper);
                                    limitTd.dataset.twoRowFormatted = "1";
                                }
                            }
                        }
                    }
                }

                if (!info) {
                    kept.push(tr);
                    return;
                }
                const isBad = info.long_shadow || info.big_black || info.bias_5ma > 9.0 || info.j > jLimit || info.dead_cross;
                if (!isBad) kept.push(tr);
                else dropped.push({ j: info.j, tr: tr });
            });

            if (kept.length < 5 && dropped.length > 0) {
                dropped.sort((a, b) => a.j - b.j);
                const need = 5 - kept.length;
                kept = kept.concat(dropped.slice(0, need).map(x => x.tr));
                dropped = dropped.slice(need);
            }

            dropped.forEach(x => { x.tr.style.display = 'none'; });
            kept.sort((a, b) => {
                const getSc = (rowEl) => {
                    const tds = rowEl.querySelectorAll('td');
                    if (tds.length >= 3) {
                        const m = (tds[2].textContent || '').trim().match(/(\d+)/);
                        if (m) return parseInt(m[1], 10);
                    }
                    return 0;
                };
                return getSc(b) - getSc(a);
            });
            kept.forEach((tr, idx) => {
                tr.style.display = '';
                tbody.appendChild(tr);
                renumberFirstCell(tr.querySelector('td'), idx + 1);
            });
        });
    }

    let isUpdating = false;
    const observer = new MutationObserver(() => {
        if (isUpdating) return;
        safeRunAllUI();
    });

    function safeRunAllUI() {
        if (isUpdating) return;
        isUpdating = true;
        observer.disconnect();
        try {
            setupDaytradeTab();

            // 1. 徹底統一前兩頁連續編號 (1..N) 與「盤前當沖」所有表頭/股名/內文字體規格
            (function syncAllTabsExactParity() {
                // (A) 強制重編前兩頁（「穩健波段」與「強勢衝刺」）所有可見與隱藏列表的圓圈編號為連續 1, 2, 3, 4...
                const fixSwingBadges = () => {
                    const verifyBtns = Array.from(document.querySelectorAll('a, button, span, div')).filter(
                        el => el.children.length === 0 && (el.textContent || "").trim().includes('檢核圖表')
                    );
                    const rowList = [];
                    verifyBtns.forEach(btn => {
                        let cur = btn.parentElement;
                        while (cur && cur !== document.body) {
                            if (cur.textContent.includes('買限') && !cur.textContent.includes('排名 / 標的')) {
                                if (!rowList.includes(cur)) rowList.push(cur);
                                break;
                            }
                            cur = cur.parentElement;
                        }
                    });
                    const groups = new Map();
                    rowList.forEach(r => {
                        const p = r.parentElement;
                        if (!p) return;
                        if (!groups.has(p)) groups.set(p, []);
                        groups.get(p).push(r);
                    });
                    groups.forEach(rows => {
                        rows.forEach((r, idx) => {
                            const firstCol = r.children[0];
                            if (!firstCol) return;
                            const badge = Array.from(firstCol.querySelectorAll('span, div')).find(
                                el => el.children.length === 0 && /^\d{1,2}$/.test((el.textContent || "").trim().trim())
                            );
                            if (badge && badge.textContent.trim() !== String(idx + 1)) {
                                badge.textContent = String(idx + 1);
                            }
                        });
                    });
                    return rowList[0] || null;
                };

                const sampleSwingRow = fixSwingBadges();
                // 延遲 120ms 再補跑一次，確保切換分頁非同步重繪後也 100% 鎖定為 1, 2, 3, 4...
                setTimeout(fixSwingBadges, 120);

                // (B) 從前兩頁實際抽取計算後的字體樣式（表頭、股名、代號、數值）
                const allEls = Array.from(document.querySelectorAll('div, tr, header'));
                const swingHeader = allEls.find(el =>
                    el.children.length >= 5 &&
                    (el.textContent || "").trim().includes('排名 / 標的') &&
                    (el.textContent || "").trim().includes('信心總分') &&
                    !(el.textContent || "").trim().includes('檢核圖表')
                );

                let hdrFont = { fontSize: '13px', fontWeight: '600', color: '#94a3b8' };
                if (swingHeader && swingHeader.children[1]) {
                    const csH = window.getComputedStyle(swingHeader.children[1]);
                    hdrFont = { fontSize: csH.fontSize, fontWeight: csH.fontWeight, color: csH.color };
                }

                let nameFont = { fontSize: '15px', fontWeight: '700' };
                let codeFont = { fontSize: '13px', fontWeight: '500' };
                let numFont  = { fontSize: '15px', fontWeight: '700' };

                if (sampleSwingRow) {
                    const col0Leaves = Array.from(sampleSwingRow.children[0].querySelectorAll('span, div')).filter(
                        el => el.children.length === 0 && (el.textContent || "").trim().trim().length > 0
                    );
                    const cEl = col0Leaves.find(el => /^\d{4}$/.test((el.textContent || "").trim().trim()));
                    if (cEl) {
                        const csC = window.getComputedStyle(cEl);
                        codeFont = { fontSize: csC.fontSize, fontWeight: csC.fontWeight };
                        const nEl = cEl.previousElementSibling || col0Leaves[col0Leaves.indexOf(cEl) - 1];
                        if (nEl) {
                            const csN = window.getComputedStyle(nEl);
                            nameFont = { fontSize: csN.fontSize, fontWeight: csN.fontWeight };
                        }
                    }
                    if (sampleSwingRow.children[1]) {
                        const csNum = window.getComputedStyle(sampleSwingRow.children[1]);
                        numFont = { fontSize: csNum.fontSize, fontWeight: csNum.fontWeight };
                    }
                }

                // (C) 尋找「盤前當沖」表頭列並一比一套用前兩頁的樣式規格
                const dtHeader = allEls.find(el =>
                    el.children.length >= 5 &&
                    el.children.length <= 7 &&
                    (el.textContent || "").trim().includes('昨收價') &&
                    (el.textContent || "").trim().includes('昨低防守') &&
                    !(el.textContent || "").trim().includes('突破')
                );
                if (!dtHeader) return;

                const gridCols7 = '1.85fr 0.72fr 0.88fr 1.25fr 0.95fr 2.15fr 0.72fr';

                const applyUniformStyle = (rEl, isHeader) => {
                    rEl.style.display = 'grid';
                    rEl.style.gridTemplateColumns = gridCols7;
                    rEl.style.columnGap = '12px';
                    rEl.style.alignItems = 'center';
                    rEl.style.paddingLeft = '20px';
                    rEl.style.paddingRight = '20px';
                    rEl.style.boxSizing = 'border-box';
                    rEl.style.width = '100%';

                    Array.from(rEl.children).forEach((cell, idx) => {
                        cell.style.minWidth = '0';
                        cell.style.whiteSpace = 'nowrap';
                        if (isHeader) {
                            cell.style.fontSize = hdrFont.fontSize;
                            cell.style.fontWeight = hdrFont.fontWeight;
                            cell.style.color = hdrFont.color;
                            cell.style.textAlign = idx === 0 ? 'left' : 'center';
                        } else {
                            if (idx === 0) {
                                cell.style.textAlign = 'left';
                            } else {
                                cell.style.display = 'flex';
                                cell.style.flexDirection = 'column';
                                cell.style.alignItems = 'center';
                                cell.style.justifyContent = 'center';
                                cell.style.textAlign = 'center';
                            }
                            if (idx === 1 || idx === 3 || idx === 4 || idx === 6) {
                                cell.style.fontSize = numFont.fontSize;
                                cell.style.fontWeight = numFont.fontWeight;
                                cell.style.fontVariantNumeric = 'tabular-nums';
                                Array.from(cell.querySelectorAll('*')).forEach(ch => {
                                    ch.style.fontSize = numFont.fontSize;
                                    ch.style.fontWeight = numFont.fontWeight;
                                });
                            }
                        }
                    });
                };

                if (!dtHeader.textContent.includes('當沖信心值')) {
                    const refHeaderCell = dtHeader.children[2] || dtHeader.children[1];
                    const newHeaderCell = refHeaderCell.cloneNode(true);
                    newHeaderCell.textContent = '當沖信心值';
                    dtHeader.insertBefore(newHeaderCell, dtHeader.children[2]);
                }
                Array.from(dtHeader.children).forEach(th => {
                    if (th.textContent.includes('當沖信心')) th.textContent = '當沖信心值';
                    if (th.textContent.includes('昨低')) th.textContent = '昨低防守';
                    if (th.textContent.includes('Tick')) th.textContent = 'Tick 對齊當沖限價參考';
                });
                applyUniformStyle(dtHeader, true);

                const dataRows = allEls.filter(el =>
                    (el.children.length === 6 || el.children.length === 7) &&
                    (el.textContent || "").trim().includes('量比') &&
                    (el.textContent || "").trim().includes('突破') &&
                    !(el.textContent || "").trim().includes('昨收價')
                );
                if (dataRows.length === 0) return;

                const listContainer = dataRows[0].parentElement;

                const scoredRows = dataRows.map(row => {
                    // 統一股名與代號的實際字體大小（強制覆寫內層元素的 fontSize）
                    const firstCol = row.children[0];
                    if (firstCol) {
                        const leaves = Array.from(firstCol.querySelectorAll('span, div')).filter(
                            el => el.children.length === 0 && (el.textContent || "").trim().trim().length > 0
                        );
                        leaves.forEach(el => {
                            const txt = (el.textContent || "").trim().trim();
                            if (/^\d{1,2}$/.test(txt) || txt.includes('振幅') || txt.includes('量比')) return;
                            if (/^\d{4}$/.test(txt)) {
                                el.style.setProperty('font-size', codeFont.fontSize, 'important');
                                el.style.setProperty('font-weight', codeFont.fontWeight, 'important');
                            } else {
                                el.style.setProperty('font-size', nameFont.fontSize, 'important');
                                el.style.setProperty('font-weight', nameFont.fontWeight, 'important');
                            }
                        });
                    }

                    // 右側三顆價格膠囊維持與前兩頁一致的單排短標籤與字級
                    const pillCol = row.children[row.children.length - 2];
                    if (pillCol) {
                        const inner = pillCol.firstElementChild || pillCol;
                        inner.style.display = 'inline-flex';
                        inner.style.flexWrap = 'nowrap';
                        inner.style.alignItems = 'center';
                        inner.style.justifyContent = 'center';
                        inner.style.gap = '6px';
                        inner.style.maxWidth = 'none';

                        let refPillSize = '13px';
                        let refPillPad = '4px 10px';
                        if (sampleSwingRow && sampleSwingRow.children[5]) {
                            const refPill = Array.from(sampleSwingRow.children[5].querySelectorAll('span, div')).find(
                                el => el.children.length === 0 && (el.textContent || "").trim().includes('買限')
                            );
                            if (refPill) {
                                const csP = window.getComputedStyle(refPill);
                                refPillSize = csP.fontSize;
                                refPillPad = csP.padding;
                            }
                        }
                        Array.from(pillCol.querySelectorAll('span, div')).forEach(el => {
                            if (el.children.length === 0) {
                                let t = (el.textContent || "").trim().trim();
                                t = t.replace('停利 +3.0%(含稅費)', '+3%');
                                t = t.replace('停損 -1.5%', '-1.5%');
                                (el.textContent || "").trim() = t;
                                el.style.setProperty('font-size', refPillSize, 'important');
                                el.style.setProperty('padding', refPillPad, 'important');
                                el.style.fontWeight = '700';
                                el.style.whiteSpace = 'nowrap';
                            }
                        });
                    }

                    const existing = row.querySelector('.dt-conf-col');
                    if (existing && row.children.length === 7) {
                        applyUniformStyle(row, false);
                        const m = existing.textContent.match(/(\d+)/);
                        return { row, score: m ? parseInt(m[1], 10) : 75 };
                    }

                    const fullTxt = row.textContent;
                    const vrM = fullTxt.match(/量比\s*([\d.]+)x/);
                    const vr = vrM ? parseFloat(vrM[1]) : 1.5;

                    const kdjM = fullTxt.match(/([\d.]+)\s*\/\s*([\d.]+)\s*\/\s*([\d.-]+)/);
                    const jVal = kdjM ? parseFloat(kdjM[3]) : 75;

                    const closeHighM = fullTxt.match(/[+-][\d.]+%\s*\/\s*(\d+)%/);
                    const closeHighPct = closeHighM ? parseInt(closeHighM[1], 10) : 90;

                    let score = 52;
                    let tag = '⚡動能啟動';
                    let tagColor = '#38bdf8';

                    if (vr >= 1.5 && vr <= 3.5) {
                        score += 22;
                        tag = '🔥黃金量比';
                        tagColor = '#34d399';
                    } else if (vr > 3.5 && vr <= 6.0) {
                        score += 16;
                        tag = '🚀主力強攻';
                        tagColor = '#fbbf24';
                    } else if (vr > 6.0) {
                        score += 6;
                        tag = '⚠️爆量防洗';
                        tagColor = '#f87171';
                    } else {
                        score += 12;
                    }

                    if (closeHighPct >= 95) {
                        score += 14;
                        if (vr >= 1.5 && vr <= 3.5) tag = '🕯️光頭量增';
                    } else if (closeHighPct >= 85) {
                        score += 9;
                    } else {
                        score += 4;
                    }

                    if (jVal >= 60 && jVal <= 85) {
                        score += 10;
                    } else if (jVal > 85 && jVal <= 95) {
                        score += 4;
                        tag = '⚠️J偏熱(-4)';
                        tagColor = '#fbbf24';
                    } else if (jVal > 95) {
                        score -= 4;
                        tag = '🔥J極熱(-8)';
                        tagColor = '#f87171';
                    } else {
                        score += 6;
                    }

                    score = Math.min(98, Math.max(55, score));

                    const confCell = document.createElement('div');
                    confCell.className = 'dt-conf-col';
                    confCell.style.position = 'relative';
                    confCell.innerHTML = `<div style="display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:28px;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:0 10px;font-weight:700;color:#f8fafc;font-size:${numFont.fontSize};line-height:1;">${score}</div><div style="position:absolute;top:100%;left:50%;transform:translateX(-50%);margin-top:3px;font-size:11px;color:${tagColor};font-weight:600;white-space:nowrap;pointer-events:none;">${tag}</div>`;

                    row.insertBefore(confCell, row.children[2]);
                    applyUniformStyle(row, false);
                    return { row, score };
                });

                scoredRows.sort((a, b) => b.score - a.score);
                scoredRows.forEach((item, idx) => {
                    const firstCol = item.row.children[0];
                    if (firstCol) {
                        const badge = Array.from(firstCol.querySelectorAll('span, div')).find(
                            el => el.children.length === 0 && /^\d{1,2}$/.test((el.textContent || "").trim().trim())
                        );
                        if (badge) badge.textContent = String(idx + 1);
                    }
                    if (listContainer) listContainer.appendChild(item.row);
                });
            })();
            enhanceSwingTables();
            // 直接針對前兩頁 <table> 的 <tbody> <tr> 依扣分後最終信心總分由高到低重排，並把第一欄圓圈改為 1, 2, 3, 4...
            document.querySelectorAll('table').forEach(table => {
                if (table.closest('#daytrade-tab-panel')) return;
                const tbody = table.querySelector('tbody');
                if (!tbody) return;
                const rows = Array.from(tbody.querySelectorAll('tr'));
                if (rows.length === 0) return;

                const scored = rows.map(tr => {
                    const tds = Array.from(tr.children);
                    // 信心總分位於第 3 欄 (索引 2)
                    let sc = 0;
                    if (tds.length >= 3) {
                        const m = tds[2].textContent.trim().match(/(\d+)/);
                        if (m) sc = parseInt(m[1], 10);
                    }
                    return { tr, sc };
                });

                scored.sort((a, b) => b.sc - a.sc);

                scored.forEach((item, idx) => {
                    const newRank = String(idx + 1);
                    const firstTd = item.tr.children[0];
                    if (firstTd) {
                        // 尋找第一欄裡代表排名的葉節點數字 (1~99)
                        const leafNums = Array.from(firstTd.querySelectorAll('span, div, td')).filter(
                            el => el.children.length === 0 && /^\d{1,2}$/.test((el.textContent || "").trim().trim())
                        );
                        if (leafNums.length > 0) {
                            leafNums[0].textContent = newRank;
                        } else {
                            // 若數字是直接文字節點
                            const walker = document.createTreeWalker(firstTd, NodeFilter.SHOW_TEXT, null);
                            let n;
                            while ((n = walker.nextNode())) {
                                const t = n.nodeValue.trim();
                                if (/^\d{1,2}$/.test(t)) {
                                    n.nodeValue = n.nodeValue.replace(t, newRank);
                                    break;
                                }
                            }
                        }
                    }
                    tbody.appendChild(item.tr);
                });
            });
        } finally {
            isUpdating = false;
            if (document.body) {
                observer.observe(document.body, { childList: true, subtree: true });
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', safeRunAllUI);
    } else {
        safeRunAllUI();
    }
    document.addEventListener('click', () => setTimeout(safeRunAllUI, 50));
})();
</script>
<script id="final-three-tabs-layout-fix">
(function() {
    // 注入最高優先級 CSS：統一三頁表頭置中、防止前兩頁折行
    if (!document.getElementById('clean-3tabs-css')) {
        const st = document.createElement('style');
        st.id = 'clean-3tabs-css';
        st.textContent = `
            /* 1. 鎖定前兩頁表格為 fixed 等寬比例，切換 +5% 與 +10% 時欄位位置 0 像素位移 */
            table {
                table-layout: fixed !important;
                width: 100% !important;
            }
            /* 前兩頁（7欄）固定等寬比例 */
            table:not(#daytrade-tab-panel table) th:nth-child(1), table:not(#daytrade-tab-panel table) td:nth-child(1) { width: 23% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(2), table:not(#daytrade-tab-panel table) td:nth-child(2) { width: 8% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(3), table:not(#daytrade-tab-panel table) td:nth-child(3) { width: 9% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(4), table:not(#daytrade-tab-panel table) td:nth-child(4) { width: 11% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(5), table:not(#daytrade-tab-panel table) td:nth-child(5) { width: 14% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(6), table:not(#daytrade-tab-panel table) td:nth-child(6) { width: 26% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(7), table:not(#daytrade-tab-panel table) td:nth-child(7) { width: 9% !important; }

            /* 盤前當沖（7欄）固定等寬比例，與表頭 23% 8% 9% 14% 11% 26% 9% 100% 垂直對齊 */
            #daytrade-tab-panel table th:nth-child(1), #daytrade-tab-panel table td:nth-child(1) { width: 23% !important; text-align: left !important; }
            #daytrade-tab-panel table th:nth-child(2), #daytrade-tab-panel table td:nth-child(2) { width: 8% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(3), #daytrade-tab-panel table td:nth-child(3) { width: 9% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(4), #daytrade-tab-panel table td:nth-child(4) { width: 14% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(5), #daytrade-tab-panel table td:nth-child(5) { width: 11% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(6), #daytrade-tab-panel table td:nth-child(6) { width: 26% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(7), #daytrade-tab-panel table td:nth-child(7) { width: 9% !important; text-align: center !important; }

            /* 2. 全站三頁統一表頭字體與置中對齊 */
            table th {
                text-align: center !important;
                white-space: nowrap !important;
                vertical-align: middle !important;
                font-size: 13px !important;
                font-weight: 600 !important;
            }
            table th:first-child {
                text-align: left !important;
            }
            table td {
                vertical-align: middle !important;
                white-space: nowrap !important;
            }
            table th:nth-child(6),
            table td:nth-child(6) {
                text-align: center !important;
            }

            /* 3. 統一前兩頁數值欄位與膠囊字體大小 */
            table td:nth-child(2),
            table td:nth-child(3),
            table td:nth-child(4),
            table td:nth-child(5) {
                font-size: 14px !important;
                font-weight: 700 !important;
            }
            table td:nth-child(6) span,
            table td:nth-child(6) div {
                font-size: 12px !important;
            }
        `;
        document.head.appendChild(st);
    }

    function applyCleanLayout() {
        // (A) 前兩頁（<table>）：將第 6 欄「限價參考」拆成兩列（第1列買限、第2列所有停利停損）並置中
        document.querySelectorAll('table').forEach(tbl => {
            const theadThs = tbl.querySelectorAll('thead th');
            theadThs.forEach((th, idx) => {
                th.style.setProperty('text-align', idx === 0 ? 'left' : 'center', 'important');
            });

            tbl.querySelectorAll('tbody tr').forEach(tr => {
                const limitTd = tr.children[5];
                if (!limitTd || limitTd.dataset.splitTwoRows === '1') return;

                // 找出所有最內層包含「買限」或「+/-百分比」的膠囊元素
                const leafPills = Array.from(limitTd.querySelectorAll('span, div')).filter(el => {
                    if (el.children.length > 0) return false;
                    const t = (el.textContent || '').trim();
                    return t.includes('買限') || /^[+-]\d+(?:\.\d+)?%/.test(t);
                });

                if (leafPills.length >= 2) {
                    const buyPill = leafPills.find(p => p.textContent.includes('買限'));
                    const otherPills = leafPills.filter(p => p !== buyPill);

                    const box = document.createElement('div');
                    box.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;';

                    if (buyPill) {
                        const r1 = document.createElement('div');
                        r1.style.cssText = 'display:flex;justify-content:center;align-items:center;';
                        r1.appendChild(buyPill);
                        box.appendChild(r1);
                    }
                    if (otherPills.length > 0) {
                        const r2 = document.createElement('div');
                        r2.style.cssText = 'display:flex;justify-content:center;align-items:center;gap:6px;flex-wrap:nowrap;';
                        otherPills.forEach(p => r2.appendChild(p));
                        box.appendChild(r2);
                    }

                    limitTd.innerHTML = '';
                    limitTd.appendChild(box);
                    limitTd.style.textAlign = 'center';
                    limitTd.dataset.splitTwoRows = '1';
                }
            });
        });

        // (B) 第三頁（「⚡ 盤前當沖」DIV Grid）：精準抓取表頭與資料列，套用完全一致的 6 欄 Grid 並將限價參考拆為上下兩列
        const dtPanel = document.getElementById('daytrade-tab-panel') || document;
        const allNodes = Array.from(dtPanel.querySelectorAll('div, header, tr'));

        // 找出每一列資料（包含「量比」與「突破」且不包含「昨收價」表頭字樣）
        const dtRows = allNodes.filter(el =>
            (el.children.length === 6 || el.children.length === 7) &&
            el.textContent.includes('量比') &&
            el.textContent.includes('突破') &&
            !el.textContent.includes('昨收價')
        );

        // 直接從第一列資料的上方兄弟節點或同區容器找出真正的表頭列
        let dtHeader = null;
        if (dtRows.length > 0) {
            const listParent = dtRows[0].parentElement;
            if (listParent) {
                dtHeader = Array.from(listParent.children).find(
                    el => el !== dtRows[0] && el.textContent.includes('昨收價') && el.textContent.includes('昨低防守')
                ) || (listParent.previousElementSibling && listParent.previousElementSibling.textContent.includes('昨收價')
                    ? listParent.previousElementSibling : null);
            }
        }
        if (!dtHeader) {
            dtHeader = allNodes.find(el =>
                el.children.length >= 6 &&
                el.children.length <= 7 &&
                el.textContent.includes('昨收價') &&
                el.textContent.includes('昨低防守') &&
                !el.textContent.includes('突破')
            );
        }

        const colCount = dtRows.length > 0 ? dtRows[0].children.length : (dtHeader ? dtHeader.children.length : 6);
        const gridTemplate = colCount === 7
            ? '23% 8% 9% 14% 11% 26% 9%'
            : '23% 8% 9% 14% 11% 26% 9%';

        const formatGridRow = (rowEl, isHeader) => {
            if (!rowEl) return;
            const isNativeTableRow = rowEl.tagName === 'TR';
            if (isNativeTableRow) {
                rowEl.style.setProperty('display', 'table-row', 'important');
                rowEl.style.setProperty('width', '100%', 'important');
                Array.from(rowEl.children).forEach((cell, idx) => {
                    cell.style.setProperty('display', 'table-cell', 'important');
                    cell.style.setProperty('position', 'static', 'important');
                    cell.style.setProperty('transform', 'none', 'important');
                    cell.style.setProperty('vertical-align', 'middle', 'important');
                    cell.style.setProperty('white-space', 'nowrap', 'important');
                    cell.style.setProperty('text-align', idx === 0 ? 'left' : 'center', 'important');
                    if (isHeader) {
                        cell.style.setProperty('font-size', '13px', 'important');
                        cell.style.setProperty('font-weight', '600', 'important');
                    } else if (idx > 0 && idx !== rowEl.children.length - 2) {
                        cell.style.setProperty('font-size', '14px', 'important');
                        cell.style.setProperty('font-weight', '700', 'important');
                    }
                });
                return;
            }
            rowEl.style.setProperty('display', 'grid', 'important');
            rowEl.style.setProperty('grid-template-columns', gridTemplate, 'important');
            rowEl.style.setProperty('column-gap', '0px', 'important');
            rowEl.style.setProperty('align-items', 'center', 'important');
            rowEl.style.setProperty('width', '100%', 'important');
            rowEl.style.setProperty('min-width', '100%', 'important');
            rowEl.style.setProperty('padding-left', '20px', 'important');
            rowEl.style.setProperty('padding-right', '20px', 'important');
            rowEl.style.setProperty('box-sizing', 'border-box', 'important');
            rowEl.style.setProperty('position', 'relative', 'important');

            Array.from(rowEl.children).forEach((cell, idx) => {
                cell.style.setProperty('position', 'static', 'important');
                cell.style.setProperty('transform', 'none', 'important');
                cell.style.setProperty('left', 'auto', 'important');
                cell.style.setProperty('top', 'auto', 'important');
                cell.style.setProperty('width', 'auto', 'important');
                cell.style.setProperty('min-width', '0', 'important');
                cell.style.setProperty('overflow', 'hidden', 'important');
                cell.style.setProperty('white-space', 'nowrap', 'important');

                if (isHeader) {
                    cell.style.setProperty('display', 'block', 'important');
                    cell.style.setProperty('font-size', '13px', 'important');
                    cell.style.setProperty('font-weight', '600', 'important');
                    cell.style.setProperty('text-align', idx === 0 ? 'left' : 'center', 'important');
                } else {
                    if (idx === 0) {
                        cell.style.setProperty('text-align', 'left', 'important');
                        cell.style.setProperty('justify-content', 'flex-start', 'important');
                    } else {
                        cell.style.setProperty('display', 'flex', 'important');
                        cell.style.setProperty('flex-direction', 'column', 'important');
                        cell.style.setProperty('align-items', 'center', 'important');
                        cell.style.setProperty('justify-content', 'center', 'important');
                        cell.style.setProperty('text-align', 'center', 'important');
                    }
                    if (idx > 0 && idx !== rowEl.children.length - 2) {
                        cell.style.setProperty('font-size', '14px', 'important');
                        cell.style.setProperty('font-weight', '700', 'important');
                    }
                }
            });
        };

        // 1. 補回「當沖信心值」欄位並依分數排序，讓「表頭」與「資料列」同為 7 欄、共用完全一致的 7 欄網格比例
        if (dtHeader) {
            dtHeader.style.setProperty('display', 'none', 'important');
        }
        if (dtRows.length > 0) {
            const parentTbl = dtRows[0].closest('table');
            const tbodyEl = dtRows[0].parentElement;
            const anchorEl = parentTbl || tbodyEl;
            const outerContainer = anchorEl ? anchorEl.parentElement : null;

            // 先為每一列資料補回第 3 欄「當沖信心值」（若尚未插入），確保資料列也是 7 欄
            const scoredDt = dtRows.map(r => {
                let confTd = r.querySelector('.dt-conf-cell');
                if (!confTd && r.children.length === 6) {
                    const txt = r.textContent || '';
                    const vrM = txt.match(/量比\s*([0-9.]+)x/);
                    const vr = vrM ? parseFloat(vrM[1]) : 1.5;

                    const kdjM = txt.match(/([0-9.]+)\s*\/\s*([0-9.]+)\s*\/\s*([0-9.-]+)/);
                    const jVal = kdjM ? parseFloat(kdjM[3]) : 75;

                    const chM = txt.match(/[+-][0-9.]+%\s*\/\s*([0-9]+)%/);
                    const chPct = chM ? parseInt(chM[1], 10) : 90;

                    let sc = 52;
                    let tag = '⚡動能啟動';
                    let tagColor = '#38bdf8';

                    if (vr >= 1.5 && vr <= 3.5) {
                        sc += 22;
                        tag = '🔥黃金量比';
                        tagColor = '#34d399';
                    } else if (vr > 3.5 && vr <= 6.0) {
                        sc += 16;
                        tag = '🚀主力強攻';
                        tagColor = '#fbbf24';
                    } else if (vr > 6.0) {
                        sc += 6;
                        tag = '⚠️爆量防洗';
                        tagColor = '#f87171';
                    } else {
                        sc += 12;
                    }

                    if (chPct >= 95) {
                        sc += 14;
                        if (vr >= 1.5 && vr <= 3.5) tag = '🕯️光頭量增';
                    } else if (chPct >= 85) {
                        sc += 9;
                    } else {
                        sc += 4;
                    }

                    if (jVal >= 60 && jVal <= 85) {
                        sc += 10;
                    } else if (jVal > 85 && jVal <= 95) {
                        sc += 4;
                        tag = '⚠️J偏熱(-4)';
                        tagColor = '#fbbf24';
                    } else if (jVal > 95) {
                        sc -= 4;
                        tag = '🔥J極熱(-8)';
                        tagColor = '#f87171';
                    } else {
                        sc += 6;
                    }
                    sc = Math.min(98, Math.max(55, sc));

                    confTd = document.createElement(r.tagName === 'TR' ? 'td' : 'div');
                    confTd.className = 'dt-conf-cell';
                    confTd.style.position = 'relative';
                    confTd.innerHTML = `<div style="display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:28px;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:0 10px;font-weight:700;color:#f8fafc;font-size:14px;line-height:1;">${sc}</div><div style="position:absolute;top:100%;left:50%;transform:translateX(-50%);margin-top:3px;font-size:11px;color:${tagColor};font-weight:600;white-space:nowrap;pointer-events:none;">${tag}</div>`;
                    r.insertBefore(confTd, r.children[2]);
                }
                const mSc = confTd ? confTd.textContent.match(/([0-9]+)/) : null;
                return { row: r, score: mSc ? parseInt(mSc[1], 10) : 75 };
            });

            // 依當沖信心值由高到低排序並更新左側排名 1, 2, 3...
            scoredDt.sort((a, b) => b.score - a.score);
            scoredDt.forEach((item, idx) => {
                const col0 = item.row.children[0];
                if (col0) {
                    const badge = Array.from(col0.querySelectorAll('span, div')).find(
                        el => el.children.length === 0 && /^[0-9]{1,2}$/.test((el.textContent || '').trim())
                    );
                    if (badge) badge.textContent = String(idx + 1);
                }
                if (tbodyEl) tbodyEl.appendChild(item.row);
            });

            // 清除舊的自訂表頭，重建與 7 欄資料完全對應的滿版 7 欄表頭（23% 8% 9% 14% 11% 26% 9%）
            document.querySelectorAll('#clean-dt-custom-header').forEach(el => el.remove());
            if (outerContainer && anchorEl) {
                const customHdr = document.createElement('div');
                customHdr.id = 'clean-dt-custom-header';
                const titles = ['排名 / 標的', '昨收價', '當沖信心值', 'K / D / J (9,3,3)', '5MA乖離 / 收高', 'Tick 對齊當沖限價參考', '昨低防守'];
                titles.forEach((t, i) => {
                    const cell = document.createElement('div');
                    cell.textContent = t;
                    cell.style.cssText = `font-size:13px;font-weight:600;color:#94a3b8;white-space:nowrap;overflow:hidden;text-align:${i === 0 ? 'left' : 'center'};`;
                    customHdr.appendChild(cell);
                });
                customHdr.style.cssText = 'display:grid !important;grid-template-columns:23% 8% 9% 14% 11% 26% 9% !important;column-gap:0px !important;align-items:center !important;width:100% !important;padding:14px 16px !important;box-sizing:border-box !important;border-bottom:1px solid rgba(148,163,184,0.12) !important;';
                outerContainer.insertBefore(customHdr, anchorEl);
            }
        }

        // 2. 強制統一全站三個分頁所有股票的「股名 (15px)」與「代號 (13px)」字體大小，杜絕第一檔與第二三檔不同
        document.querySelectorAll('table tbody tr').forEach(tr => {
            const col0 = tr.children[0];
            if (!col0) return;
            const leaves = Array.from(col0.querySelectorAll('span, div, strong, b')).filter(
                el => el.children.length === 0 && (el.textContent || '').trim().length > 0
            );
            leaves.forEach(el => {
                const txt = (el.textContent || '').trim();
                if (/^[0-9]{1,2}$/.test(txt) || txt.includes('振幅') || txt.includes('量比') || txt.includes('勝率') || txt.includes('長紅') || txt.includes('影釘')) return;
                if (/^[0-9]{4,6}$/.test(txt)) {
                    el.style.setProperty('font-size', '13px', 'important');
                    el.style.setProperty('font-weight', '500', 'important');
                } else {
                    el.style.setProperty('font-size', '15px', 'important');
                    el.style.setProperty('font-weight', '700', 'important');
                }
            });
        });

        dtRows.forEach(r => {
            // 將倒數第 2 欄（Tick 對齊當沖限價參考）精簡文字並拆成上下兩列，徹底防止溢出撞到最右欄「昨低防守」
            const pillCol = r.children[r.children.length - 2];
            if (pillCol && pillCol.dataset.dtTwoRows !== '1') {
                const leafPills = Array.from(pillCol.querySelectorAll('span, div')).filter(el => {
                    if (el.children.length > 0) return false;
                    const t = (el.textContent || '').trim();
                    return t.includes('突破') || t.includes('停利') || t.includes('停損') || /^[+-]\d/.test(t);
                });

                if (leafPills.length >= 2) {
                    leafPills.forEach(p => {
                        let txt = (p.textContent || '').trim();
                        txt = txt.replace('停利 +3.0%(含稅費)', '+3%');
                        txt = txt.replace('停損 -1.5%', '-1.5%');
                        p.textContent = txt;
                        p.style.setProperty('font-size', '12px', 'important');
                        p.style.setProperty('font-weight', '700', 'important');
                        p.style.setProperty('white-space', 'nowrap', 'important');
                    });

                    const entryPill = leafPills.find(p => p.textContent.includes('突破'));
                    const exitPills = leafPills.filter(p => p !== entryPill);

                    const wrap = document.createElement('div');
                    wrap.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;';

                    if (entryPill) {
                        const topRow = document.createElement('div');
                        topRow.style.cssText = 'display:flex;justify-content:center;align-items:center;';
                        topRow.appendChild(entryPill);
                        wrap.appendChild(topRow);
                    }
                    if (exitPills.length > 0) {
                        const botRow = document.createElement('div');
                        botRow.style.cssText = 'display:flex;justify-content:center;align-items:center;gap:6px;flex-wrap:nowrap;';
                        exitPills.forEach(p => botRow.appendChild(p));
                        wrap.appendChild(botRow);
                    }

                    pillCol.innerHTML = '';
                    pillCol.appendChild(wrap);
                    pillCol.dataset.dtTwoRows = '1';
                }
            }
            formatGridRow(r, false);
        });
    }

    // 載入後立即執行，並在切換頁籤點擊時延遲 80ms 自動補跑
    applyCleanLayout();
    setTimeout(applyCleanLayout, 150);
    setTimeout(applyCleanLayout, 500);
    document.addEventListener('click', () => {
        setTimeout(applyCleanLayout, 50);
        setTimeout(applyCleanLayout, 200);
    });
})();
</script>

<!-- END-UNIFIED-QUANT-UI -->"""

def run_all():
    patch_daytrade.run_daytrade_radar()
    metrics = collect_all_metrics()
    panel_html = build_daytrade_panel_html()

    if not os.path.exists("index.html"):
        print("❌ 找不到 index.html")
        return

    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    if "<!-- UNIFIED-QUANT-UI -->" in html and "<!-- END-UNIFIED-QUANT-UI -->" in html:
        s = html.find("<!-- UNIFIED-QUANT-UI -->")
        e = html.find("<!-- END-UNIFIED-QUANT-UI -->") + len("<!-- END-UNIFIED-QUANT-UI -->")
        html = html[:s] + html[e:]

    injected = JS_TEMPLATE.replace("__METRICS_JSON__", json.dumps(metrics, ensure_ascii=False))
    injected = injected.replace("__DT_PANEL_HTML__", json.dumps(panel_html, ensure_ascii=False))

    html = html.replace("</body>", injected + "\n</body>") if "</body>" in html else html + injected
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"🎉 已無錯誤完整寫入 index.html（共 {len(metrics)} 檔指標＋純做多當沖＋全市場股名）！")

if __name__ == "__main__":
    run_all()
