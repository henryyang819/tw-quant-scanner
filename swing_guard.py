import os, re, json
import pandas as pd
from kdj_utils import calc_kdj

def get_stock_metrics():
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

def inject_swing_guard():
    metrics = get_stock_metrics()
    if not os.path.exists("index.html"):
        return
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    if "swing-guard-script" in html:
        start = html.find('<script id="swing-guard-script">')
        end = html.find('</script><!-- end-swing-guard -->') + len('</script><!-- end-swing-guard -->')
        if start != -1 and end > start:
            html = html[:start] + html[end:]

    metrics_json = json.dumps(metrics, ensure_ascii=False)
    guard_script = f"""<script id="swing-guard-script">
    (function() {{
        const SWING_METRICS = {metrics_json};

        function renumberFirstCell(firstTd, newRank) {{
            if (!firstTd) return;
            // 1. 優先尋找純數字子元素（圓圈徽章）
            const candidates = firstTd.querySelectorAll('*');
            for (const el of candidates) {{
                if (el.children.length === 0 && /^\\s*\\d+\\s*$/.test(el.textContent)) {{
                    el.textContent = String(newRank);
                    return;
                }}
            }}
            // 2. 備援：遍歷所有文字節點尋找獨立數字
            const walker = document.createTreeWalker(firstTd, NodeFilter.SHOW_TEXT, null, false);
            let node;
            while ((node = walker.nextNode())) {{
                if (/^\\s*\\d+\\s*$/.test(node.nodeValue)) {{
                    node.nodeValue = String(newRank);
                    return;
                }}
            }}
        }}

        function applySwingGuard() {{
            document.querySelectorAll('table').forEach(table => {{
                if (table.closest('#daytrade-tab-panel')) return;
                const tbody = table.querySelector('tbody');
                if (!tbody) return;
                const rows = Array.from(tbody.querySelectorAll('tr'));
                if (rows.length === 0) return;

                const activeTab = document.querySelector('button[class*="active"], div[class*="active"]');
                const isSprint = activeTab && activeTab.textContent && activeTab.textContent.includes('強勢衝刺');
                const jLimit = isSprint ? 112.0 : 105.0;

                let kept = [];
                let dropped = [];

                rows.forEach(tr => {{
                    const text = tr.textContent || "";
                    const match = text.match(/\\b(\\d{{4,6}})\\b/);
                    const info = match ? SWING_METRICS[match[1]] : null;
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
                    if (!info) {{
                        kept.push(tr);
                        return;
                    }}
                    const isBad = info.long_shadow || info.big_black || info.bias_5ma > 9.0 || info.j > jLimit || info.dead_cross;
                    if (!isBad) {{
                        kept.push(tr);
                    }} else {{
                        dropped.push({{ j: info.j, tr: tr }});
                    }}
                }});

                if (kept.length < 5 && dropped.length > 0) {{
                    dropped.sort((a, b) => a.j - b.j);
                    const need = 5 - kept.length;
                    kept = kept.concat(dropped.slice(0, need).map(x => x.tr));
                    dropped = dropped.slice(need);
                }}

                dropped.forEach(x => {{
                    x.tr.style.display = 'none';
                    x.tr.dataset.swingFiltered = "1";
                }});

                kept.forEach((tr, idx) => {{
                    tr.style.display = '';
                    delete tr.dataset.swingFiltered;
                    renumberFirstCell(tr.querySelector('td'), idx + 1);
                }});
            }});

            const filteredCount = document.querySelectorAll('table tbody tr[data-swing-filtered="1"]').length;
            const banner = document.getElementById('data-sync-banner');
            if (banner) {{
                let note = document.getElementById('swing-guard-note');
                if (!note) {{
                    note = document.createElement('div');
                    note.id = 'swing-guard-note';
                    note.style.cssText = 'padding:8px 18px;background:rgba(56,189,248,0.12);border:1px solid #38bdf8;border-left:5px solid #38bdf8;border-radius:8px;color:#e0f2fe;font-size:0.86rem;';
                    banner.appendChild(note);
                }}
                note.innerHTML = '<strong>🛡️ 波段與衝刺分級防殺過濾已啟動：</strong>穩健波段（J ≤ 105）／強勢衝刺（J ≤ 112），並啟用至少 5 檔保底遞補（本次攔截 ' + filteredCount + ' 筆極端過熱標的）。';
            }}
        }}

        if (document.readyState === 'loading') {{
            document.addEventListener('DOMContentLoaded', applySwingGuard);
        }} else {{
            applySwingGuard();
        }}

        document.addEventListener('click', () => setTimeout(applySwingGuard, 30));
        const observer = new MutationObserver(() => applySwingGuard());
        observer.observe(document.body || document.documentElement, {{ childList: true, subtree: true }});
    }})();
    </script><!-- end-swing-guard -->"""

    html = html.replace("</body>", guard_script + "\n</body>") if "</body>" in html else html + guard_script
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("🎨 已更新 swing_guard.py 並強制重編所有顯示列編號為 1, 2, 3...！")

if __name__ == "__main__":
    inject_swing_guard()
