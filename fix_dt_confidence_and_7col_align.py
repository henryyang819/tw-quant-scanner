with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

start_idx = code.find("// 1. 修正當沖表頭：絕對不能把 <div> 塞進 <tbody>")
end_idx = code.find("// 2. 強制統一全站三個分頁所有股票的", start_idx)
assert start_idx != -1 and end_idx != -1, "找不到目標區塊"

complete_7col_js = """// 1. 補回「當沖信心值」欄位並依分數排序，讓「表頭」與「資料列」同為 7 欄、共用完全一致的 7 欄網格比例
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
                    const vrM = txt.match(/量比\\s*([0-9.]+)x/);
                    const vr = vrM ? parseFloat(vrM[1]) : 1.5;

                    const kdjM = txt.match(/([0-9.]+)\\s*\\/\\s*([0-9.]+)\\s*\\/\\s*([0-9.-]+)/);
                    const jVal = kdjM ? parseFloat(kdjM[3]) : 75;

                    const chM = txt.match(/[+-][0-9.]+%\\s*\\/\\s*([0-9]+)%/);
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

        """

code = code[:start_idx] + complete_7col_js + code[end_idx:]

# 同步確保 #daytrade-tab-panel table 的 7 欄 CSS 與表頭 23% 8% 9% 14% 11% 26% 9% 完全一致
old_dt_css = """            /* 盤前當沖（6欄）固定等寬比例，與前兩頁完全一致 */
            #daytrade-tab-panel table th:nth-child(1), #daytrade-tab-panel table td:nth-child(1) { width: 24% !important; text-align: left !important; }
            #daytrade-tab-panel table th:nth-child(2), #daytrade-tab-panel table td:nth-child(2) { width: 9% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(3), #daytrade-tab-panel table td:nth-child(3) { width: 16% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(4), #daytrade-tab-panel table td:nth-child(4) { width: 12% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(5), #daytrade-tab-panel table td:nth-child(5) { width: 29% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(6), #daytrade-tab-panel table td:nth-child(6) { width: 10% !important; text-align: center !important; }"""

new_dt_css = """            /* 盤前當沖（7欄）固定等寬比例，與表頭 23% 8% 9% 14% 11% 26% 9% 100% 垂直對齊 */
            #daytrade-tab-panel table th:nth-child(1), #daytrade-tab-panel table td:nth-child(1) { width: 23% !important; text-align: left !important; }
            #daytrade-tab-panel table th:nth-child(2), #daytrade-tab-panel table td:nth-child(2) { width: 8% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(3), #daytrade-tab-panel table td:nth-child(3) { width: 9% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(4), #daytrade-tab-panel table td:nth-child(4) { width: 14% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(5), #daytrade-tab-panel table td:nth-child(5) { width: 11% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(6), #daytrade-tab-panel table td:nth-child(6) { width: 26% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(7), #daytrade-tab-panel table td:nth-child(7) { width: 9% !important; text-align: center !important; }"""

if old_dt_css in code:
    code = code.replace(old_dt_css, new_dt_css, 1)

# 同步確保 formatGridRow 在 7 欄時使用 23% 8% 9% 14% 11% 26% 9%
code = code.replace("? '23% 8% 9% 14% 11% 26% 9%'\n            : '24% 9% 16% 12% 29% 10%';",
                    "? '23% 8% 9% 14% 11% 26% 9%'\n            : '23% 8% 9% 14% 11% 26% 9%';")

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已補回「當沖信心值」內容與排序，並將表頭與資料列鎖定為完全一致的 7 欄網格！")
