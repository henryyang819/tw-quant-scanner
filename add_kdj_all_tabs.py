import os, re, json
import pandas as pd
from kdj_utils import calc_kdj

def export_all_kdj():
    kdj_map = {}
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
                k_val, d_val, j_val, _, _ = calc_kdj(df, n=9)
                kdj_map[ticker] = f"{k_val} / {d_val} / {j_val}"
            except Exception:
                continue

    os.makedirs("data", exist_ok=True)
    with open("data/all_kdj.json", "w", encoding="utf-8") as out:
        json.dump(kdj_map, out, ensure_ascii=False)
    print(f"📊 已計算並匯出 {len(kdj_map)} 檔個股的 K / D / J 指標。")
    return kdj_map

def inject_kdj_columns():
    kdj_map = export_all_kdj()
    if not os.path.exists("index.html"):
        return
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    if "all-tabs-kdj-script" in html:
        start = html.find('<script id="all-tabs-kdj-script">')
        end = html.find('</script><!-- end-all-tabs-kdj -->') + len('</script><!-- end-all-tabs-kdj -->')
        if start != -1 and end > start:
            html = html[:start] + html[end:]

    kdj_json = json.dumps(kdj_map, ensure_ascii=False)
    script = f"""<script id="all-tabs-kdj-script">
    (function() {{
        const ALL_KDJ = {kdj_json};
        function addKdjNextToRsi() {{
            document.querySelectorAll('table').forEach(table => {{
                if (table.closest('#daytrade-tab-panel')) return;

                const theadRow = table.querySelector('thead tr');
                if (!theadRow) return;

                const ths = Array.from(theadRow.children);
                let rsiIdx = ths.findIndex(th => th.textContent && th.textContent.includes('RSI'));
                if (rsiIdx === -1) rsiIdx = 3;

                if (!theadRow.querySelector('.kdj-col-th')) {{
                    const th = document.createElement('th');
                    th.className = 'kdj-col-th';
                    th.textContent = 'K / D / J (9,3,3)';
                    th.style.cssText = 'padding:12px 10px;color:#c084fc;text-align:center;white-space:nowrap;';
                    const refTh = ths[rsiIdx];
                    if (refTh && refTh.nextSibling) {{
                        theadRow.insertBefore(th, refTh.nextSibling);
                    }} else {{
                        theadRow.appendChild(th);
                    }}
                }}

                table.querySelectorAll('tbody tr').forEach(tr => {{
                    if (tr.querySelector('.kdj-col-td')) return;
                    const tds = Array.from(tr.children);
                    if (tds.length <= rsiIdx) return;

                    const text = tr.textContent || "";
                    const match = text.match(/\\b(\\d{{4,6}})\\b/);
                    const kdjVal = (match && ALL_KDJ[match[1]]) ? ALL_KDJ[match[1]] : '-';

                    const td = document.createElement('td');
                    td.className = 'kdj-col-td';
                    td.textContent = kdjVal;
                    td.style.cssText = 'padding:12px 10px;text-align:center;color:#c084fc;font-weight:bold;white-space:nowrap;';

                    const refTd = tds[rsiIdx];
                    if (refTd && refTd.nextSibling) {{
                        tr.insertBefore(td, refTd.nextSibling);
                    }} else {{
                        tr.appendChild(td);
                    }}
                }});
            }});
        }}

        if (document.readyState === 'loading') {{
            document.addEventListener('DOMContentLoaded', addKdjNextToRsi);
        }} else {{
            addKdjNextToRsi();
        }}

        const observer = new MutationObserver(() => addKdjNextToRsi());
        observer.observe(document.body || document.documentElement, {{ childList: true, subtree: true }});
    }})();
    </script><!-- end-all-tabs-kdj -->"""

    html = html.replace("</body>", script + "\n</body>") if "</body>" in html else html + script
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("🎨 已修復 K / D / J 數值讀取並移至「雙RSI (6/12)」緊鄰右側！")

if __name__ == "__main__":
    inject_kdj_columns()
