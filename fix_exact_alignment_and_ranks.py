with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

start_idx = code.find("// 1. 統一「⚡ 盤前當沖」與前兩頁完全一致的單排精簡膠囊")
end_idx = code.find("enhanceSwingTables();", start_idx)
assert start_idx != -1 and end_idx != -1, "找不到目標區塊"

exact_js = """// 1. 精準修復前兩頁連續編號 (1, 2, 3, 4...)，並讓「盤前當沖」股名字體、昨收價與信心值方框水平基線與前兩頁 100% 一致
            (function exactAlignAllTabs() {
                // (A) 修正前兩頁（「穩健波段」與「強勢衝刺」）的圓圈編號為連續 1, 2, 3, 4...
                // 直接從「檢核圖表」按鈕往上找共同列表容器，逐列重編第一個純數字圓圈
                const verifyBtns = Array.from(document.querySelectorAll('a, button, span, div')).filter(
                    el => el.children.length === 0 && el.textContent.includes('檢核圖表')
                );
                const swingRowSet = new Set();
                verifyBtns.forEach(btn => {
                    let cur = btn.parentElement;
                    while (cur && cur !== document.body) {
                        if (cur.textContent.includes('買限') && !cur.textContent.includes('排名 / 標的')) {
                            swingRowSet.add(cur);
                            break;
                        }
                        cur = cur.parentElement;
                    }
                });
                const swingGroups = new Map();
                swingRowSet.forEach(rowEl => {
                    const p = rowEl.parentElement;
                    if (!p) return;
                    if (!swingGroups.has(p)) swingGroups.set(p, []);
                    swingGroups.get(p).push(rowEl);
                });
                swingGroups.forEach(rows => {
                    rows.forEach((r, idx) => {
                        const numBadge = Array.from(r.querySelectorAll('span, div')).find(el => {
                            if (el.children.length !== 0) return false;
                            const t = el.textContent.trim();
                            if (!/^\\d{1,2}$/.test(t)) return false;
                            // 排除信心總分方框（信心總分通常 >= 50 且在中間，圓圈在最左側且有圓角或較小寬度）
                            const rect = el.getBoundingClientRect();
                            return rect.width > 0 && rect.width <= 36;
                        });
                        if (numBadge) numBadge.textContent = String(idx + 1);
                    });
                });

                // 從前兩頁抽取實際的「股名」與「代號」計算字體樣式，供盤前當沖一比一套用
                let refNameStyle = { fontSize: '15px', fontWeight: '700' };
                let refCodeStyle = { fontSize: '13px', fontWeight: '500' };
                const firstSwingRow = Array.from(swingRowSet)[0];
                if (firstSwingRow) {
                    const leafTexts = Array.from(firstSwingRow.querySelectorAll('span, div')).filter(
                        el => el.children.length === 0 && el.textContent.trim().length > 0
                    );
                    const codeEl = leafTexts.find(el => /^\\d{4}$/.test(el.textContent.trim()));
                    if (codeEl) {
                        const csC = window.getComputedStyle(codeEl);
                        refCodeStyle = { fontSize: csC.fontSize, fontWeight: csC.fontWeight };
                        const nameEl = codeEl.previousElementSibling || leafTexts[leafTexts.indexOf(codeEl) - 1];
                        if (nameEl) {
                            const csN = window.getComputedStyle(nameEl);
                            refNameStyle = { fontSize: csN.fontSize, fontWeight: csN.fontWeight };
                        }
                    }
                }

                // (B) 尋找「盤前當沖」表頭列
                const allEls = Array.from(document.querySelectorAll('div, tr, header'));
                const headerRow = allEls.find(el =>
                    el.children.length >= 5 &&
                    el.children.length <= 7 &&
                    el.textContent.includes('昨收價') &&
                    el.textContent.includes('昨低防守') &&
                    !el.textContent.includes('突破')
                );
                if (!headerRow) return;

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
                            if (idx === 1 || idx === 3 || idx === 4 || idx === 6) {
                                cell.style.fontSize = '14px';
                                cell.style.fontWeight = '700';
                                cell.style.fontVariantNumeric = 'tabular-nums';
                            }
                        }
                    });
                };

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

                const dataRows = allEls.filter(el =>
                    (el.children.length === 6 || el.children.length === 7) &&
                    el.textContent.includes('量比') &&
                    el.textContent.includes('突破') &&
                    !el.textContent.includes('昨收價')
                );
                if (dataRows.length === 0) return;

                const listContainer = dataRows[0].parentElement;

                const scoredRows = dataRows.map(row => {
                    // 1) 同步縮小「盤前當沖」的股名與代號字體，使其與前兩頁完全一致
                    const firstCol = row.children[0];
                    if (firstCol) {
                        const leafNodes = Array.from(firstCol.querySelectorAll('span, div')).filter(
                            el => el.children.length === 0 && el.textContent.trim().length > 0
                        );
                        leafNodes.forEach(el => {
                            const txt = el.textContent.trim();
                            // 排除左側圓圈數字(1~2碼)與底部膠囊(含 5日振幅 或 量比)
                            if (/^\\d{1,2}$/.test(txt) || txt.includes('振幅') || txt.includes('量比')) return;
                            if (/^\\d{4}$/.test(txt)) {
                                el.style.fontSize = refCodeStyle.fontSize;
                                el.style.fontWeight = refCodeStyle.fontWeight;
                            } else if (txt.includes(' ')) {
                                // 若股名與代號包在同一個元素（如 "宏碁 2353"），套用股名字級並縮小代號
                                el.style.fontSize = refNameStyle.fontSize;
                                el.style.fontWeight = refNameStyle.fontWeight;
                            } else {
                                el.style.fontSize = refNameStyle.fontSize;
                                el.style.fontWeight = refNameStyle.fontWeight;
                            }
                        });
                    }

                    // 2) 右側三顆價格膠囊維持單排精簡短標籤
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

                    // 3) 讓信心值方框（93 / 92）與左右兩側「昨收價」「K/D/J」處於同一條水平中線，
                    //    下方提示標籤用絕對定位懸掛在方框正下方，不把方框往上推擠！
                    const confCell = document.createElement('div');
                    confCell.className = 'dt-conf-col';
                    confCell.style.position = 'relative';
                    confCell.innerHTML = `<div style="display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:28px;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:0 10px;font-weight:700;color:#f8fafc;font-size:14px;line-height:1;">${score}</div><div style="position:absolute;top:100%;left:50%;transform:translateX(-50%);margin-top:3px;font-size:11px;color:${tagColor};font-weight:600;white-space:nowrap;pointer-events:none;">${tag}</div>`;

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

code = code[:start_idx] + exact_js + code[end_idx:]
with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已完成：1) 昨收價與信心值方框水平基線對齊；2) 股名/代號字級同步；3) 前兩頁編號 1..N 連續重編！")
