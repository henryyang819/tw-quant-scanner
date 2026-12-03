with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

start_idx = code.find("// 精準針對「盤前當沖」7 欄表頭與資料列做 100% 像素級對齊並插入「當沖信心值」")
end_idx = code.find("enhanceSwingTables();", start_idx)
assert start_idx != -1 and end_idx != -1, "找不到目標區塊"

unified_js = """// 1. 統一「⚡ 盤前當沖」與前兩頁完全一致的單排精簡膠囊、字體大小、列高與 7 欄對齊
            (function unifyDaytradeAndSwingUI() {
                const allEls = Array.from(document.querySelectorAll('div, tr, header'));

                // 順便將前兩頁波段（DIV/Grid 結構）左側跳號圓圈 (如 1, 3, 7, 11) 重編為連續 1, 2, 3, 4...
                const swingRows = allEls.filter(el =>
                    (el.children.length === 6 || el.children.length === 7) &&
                    el.textContent.includes('買限') &&
                    el.textContent.includes('檢核圖表') &&
                    !el.textContent.includes('昨收價')
                );
                if (swingRows.length > 0) {
                    const groups = new Map();
                    swingRows.forEach(r => {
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
                                el => el.children.length === 0 && /^\\d{1,2}$/.test(el.textContent.trim())
                            );
                            if (badge) badge.textContent = String(idx + 1);
                        });
                    });
                }

                // 尋找「盤前當沖」表頭列
                const headerRow = allEls.find(el =>
                    el.children.length >= 5 &&
                    el.children.length <= 7 &&
                    el.textContent.includes('昨收價') &&
                    el.textContent.includes('昨低防守') &&
                    !el.textContent.includes('突破')
                );
                if (!headerRow) return;

                // 與前兩頁一致的 7 欄黃金比例（單排不換行、留白充裕不重疊）
                const gridCols7 = '230px 76px 96px 148px 112px minmax(265px, 1fr) 78px';

                const applyUniformStyle = (rEl, isHeader) => {
                    rEl.style.display = 'grid';
                    rEl.style.gridTemplateColumns = gridCols7;
                    rEl.style.columnGap = '12px';
                    rEl.style.alignItems = 'center';
                    rEl.style.paddingLeft = '20px';
                    rEl.style.paddingRight = '20px';
                    rEl.style.boxSizing = 'border-box';

                    Array.from(rEl.children).forEach((cell, idx) => {
                        cell.style.minWidth = '0';
                        cell.style.whiteSpace = 'nowrap';
                        if (isHeader) {
                            cell.style.fontSize = '12px';
                            cell.style.fontWeight = '600';
                            cell.style.color = '#94a3b8';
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
                            // 統一數值欄位字體大小與粗細（與前兩頁一致：14px 粗體等寬對齊）
                            if (idx === 1 || idx === 3 || idx === 4 || idx === 6) {
                                cell.style.fontSize = '14px';
                                cell.style.fontWeight = '700';
                                cell.style.fontVariantNumeric = 'tabular-nums';
                            }
                        }
                    });
                };

                // 更新表頭文字與樣式（「當沖信心值」與「昨低防守」單行不折行）
                if (!headerRow.textContent.includes('當沖信心值')) {
                    const refHeaderCell = headerRow.children[2] || headerRow.children[1];
                    const newHeaderCell = refHeaderCell.cloneNode(true);
                    newHeaderCell.textContent = '當沖信心值';
                    headerRow.insertBefore(newHeaderCell, headerRow.children[2]);
                }
                Array.from(headerRow.children).forEach(th => {
                    if (th.textContent.includes('當沖信心')) th.textContent = '當沖信心值';
                    if (th.textContent.includes('昨低')) th.textContent = '昨低防守';
                    if (th.textContent.includes('Tick')) th.textContent = 'Tick 對齊當沖限價參考';
                });
                applyUniformStyle(headerRow, true);

                // 找出所有當沖資料列
                const dataRows = allEls.filter(el =>
                    (el.children.length === 6 || el.children.length === 7) &&
                    el.textContent.includes('量比') &&
                    el.textContent.includes('突破') &&
                    !el.textContent.includes('昨收價')
                );
                if (dataRows.length === 0) return;

                const listContainer = dataRows[0].parentElement;

                const scoredRows = dataRows.map(row => {
                    // 先還原並精簡右側三個價格膠囊為與前兩頁完全一致的單排短標籤
                    const pillCol = row.children[row.children.length - 2];
                    if (pillCol) {
                        const inner = pillCol.firstElementChild || pillCol;
                        inner.style.display = 'inline-flex';
                        inner.style.flexWrap = 'nowrap';
                        inner.style.alignItems = 'center';
                        inner.style.justifyContent = 'center';
                        inner.style.gap = '6px';
                        inner.style.maxWidth = 'none';

                        Array.from(pillCol.querySelectorAll('span, div')).forEach(el => {
                            if (el.children.length === 0) {
                                let t = el.textContent.trim();
                                t = t.replace('停利 +3.0%(含稅費)', '+3%');
                                t = t.replace('停損 -1.5%', '-1.5%');
                                el.textContent = t;
                                el.style.fontSize = '12px';
                                el.style.fontWeight = '700';
                                el.style.whiteSpace = 'nowrap';
                            }
                        });
                    }

                    const existing = row.querySelector('.dt-conf-col');
                    if (existing && row.children.length === 7) {
                        applyUniformStyle(row, false);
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

                    // 分數框尺寸與字體完全比照前兩頁「信心總分」
                    const confCell = document.createElement('div');
                    confCell.className = 'dt-conf-col';
                    confCell.innerHTML = `<div style="display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:28px;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:0 10px;font-weight:700;color:#f8fafc;font-size:14px;">${score}</div><div style="font-size:11px;color:${tagColor};margin-top:4px;font-weight:600;white-space:nowrap;">${tag}</div>`;

                    row.insertBefore(confCell, row.children[2]);
                    applyUniformStyle(row, false);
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

code = code[:start_idx] + unified_js + code[end_idx:]
with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已完成三頁視覺規格、單排短標籤膠囊與波段連續編號 1..N 統一！")
