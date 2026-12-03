with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

start_idx = code.find("// 精準針對「盤前當沖」DIV/Grid 列表插入「當沖信心值」欄位")
end_idx = code.find("enhanceSwingTables();", start_idx)
assert start_idx != -1 and end_idx != -1, "找不到區塊位置"

new_block = """// 精準針對「盤前當沖」7 欄表頭與資料列做 100% 像素級對齊並插入「當沖信心值」
            (function injectDaytradeConfidenceColumn() {
                const allEls = Array.from(document.querySelectorAll('div, tr, header'));
                const headerRow = allEls.find(el =>
                    el.children.length >= 5 &&
                    el.children.length <= 7 &&
                    el.textContent.includes('昨收價') &&
                    el.textContent.includes('昨低防守') &&
                    !el.textContent.includes('突破')
                );
                if (!headerRow) return;

                // 統一設定 7 欄比例，確保不擠壓右側「Tick 對齊當沖限價參考」與「昨低防守」
                const gridCols7 = '1.45fr 0.65fr 0.85fr 1.05fr 0.85fr 2.25fr 0.65fr';

                if (!headerRow.textContent.includes('當沖信心值')) {
                    const refHeaderCell = headerRow.children[2] || headerRow.children[1];
                    const newHeaderCell = refHeaderCell.cloneNode(true);
                    newHeaderCell.textContent = '當沖信心值';
                    newHeaderCell.style.textAlign = 'center';
                    headerRow.insertBefore(newHeaderCell, headerRow.children[2]);
                }
                headerRow.style.display = 'grid';
                headerRow.style.gridTemplateColumns = gridCols7;
                headerRow.style.alignItems = 'center';

                // 找出所有包含 6 個直接子欄位的當沖資料列（直接抓含「量比」與「突破」且 children.length === 6 或 7 的列）
                const dataRows = allEls.filter(el =>
                    (el.children.length === 6 || el.children.length === 7) &&
                    el.textContent.includes('量比') &&
                    el.textContent.includes('突破') &&
                    !el.textContent.includes('昨收價')
                );
                if (dataRows.length === 0) return;

                const listContainer = dataRows[0].parentElement;

                const scoredRows = dataRows.map(row => {
                    row.style.display = 'grid';
                    row.style.gridTemplateColumns = gridCols7;
                    row.style.alignItems = 'center';

                    const existing = row.querySelector('.dt-conf-col');
                    if (existing && row.children.length === 7) {
                        const m = existing.textContent.match(/(\\d+)/);
                        return { row, score: m ? parseInt(m[1], 10) : 75 };
                    }

                    const fullTxt = row.textContent;
                    const vrM = fullTxt.match(/量比\\s*([\\d.]+)x/);
                    const vr = vrM ? parseFloat(vrM[1]) : 1.5;

                    const kdjM = fullTxt.match(/([\\d.]+)\\s*\\/\\s*([\\d.]+)\\s*\\/\\s*([\\d.-]+)/);
                    const jVal = kdjM ? parseFloat(kdjM[3]) : 75;

                    const closeHighM = fullTxt.match(/[+-][\\d.]+%\\s*\\/\\s*(\\d+)%/);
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
                    confCell.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;';
                    confCell.innerHTML = `<div style="display:inline-block;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.28);border-radius:8px;padding:3px 11px;font-weight:700;color:#f8fafc;font-size:14px;line-height:1.3;">${score}</div><div style="font-size:11px;color:${tagColor};margin-top:4px;font-weight:600;white-space:nowrap;">${tag}</div>`;

                    row.insertBefore(confCell, row.children[2]);
                    return { row, score };
                });

                scoredRows.sort((a, b) => b.score - a.score);
                scoredRows.forEach((item, idx) => {
                    const firstCol = item.row.children[0];
                    if (firstCol) {
                        const badge = Array.from(firstCol.querySelectorAll('span, div')).find(
                            el => el.children.length === 0 && /^\\d{1,2}$/.test(el.textContent.trim())
                        );
                        if (badge) badge.textContent = String(idx + 1);
                    }
                    if (listContainer) listContainer.appendChild(item.row);
                });
            })();
            """

code = code[:start_idx] + new_block + code[end_idx:]
with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已修復當沖 7 欄垂直對齊與信心值排序！")
