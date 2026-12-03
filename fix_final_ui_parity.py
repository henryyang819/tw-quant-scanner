with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

start_idx = code.find("// 1. 精準修復前兩頁連續編號 (1, 2, 3, 4...)")
end_idx = code.find("enhanceSwingTables();", start_idx)
assert start_idx != -1 and end_idx != -1, "找不到目標區塊"

final_js = """// 1. 徹底統一前兩頁連續編號 (1..N) 與「盤前當沖」所有表頭/股名/內文字體規格
            (function syncAllTabsExactParity() {
                // (A) 強制重編前兩頁（「穩健波段」與「強勢衝刺」）所有可見與隱藏列表的圓圈編號為連續 1, 2, 3, 4...
                const fixSwingBadges = () => {
                    const verifyBtns = Array.from(document.querySelectorAll('a, button, span, div')).filter(
                        el => el.children.length === 0 && el.textContent.includes('檢核圖表')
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
                                el => el.children.length === 0 && /^\\d{1,2}$/.test(el.textContent.trim())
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
                    el.textContent.includes('排名 / 標的') &&
                    el.textContent.includes('信心總分') &&
                    !el.textContent.includes('檢核圖表')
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
                        el => el.children.length === 0 && el.textContent.trim().length > 0
                    );
                    const cEl = col0Leaves.find(el => /^\\d{4}$/.test(el.textContent.trim()));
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
                    el.textContent.includes('昨收價') &&
                    el.textContent.includes('昨低防守') &&
                    !el.textContent.includes('突破')
                );
                if (!dtHeader) return;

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
                    el.textContent.includes('量比') &&
                    el.textContent.includes('突破') &&
                    !el.textContent.includes('昨收價')
                );
                if (dataRows.length === 0) return;

                const listContainer = dataRows[0].parentElement;

                const scoredRows = dataRows.map(row => {
                    // 統一股名與代號的實際字體大小（強制覆寫內層元素的 fontSize）
                    const firstCol = row.children[0];
                    if (firstCol) {
                        const leaves = Array.from(firstCol.querySelectorAll('span, div')).filter(
                            el => el.children.length === 0 && el.textContent.trim().length > 0
                        );
                        leaves.forEach(el => {
                            const txt = el.textContent.trim();
                            if (/^\\d{1,2}$/.test(txt) || txt.includes('振幅') || txt.includes('量比')) return;
                            if (/^\\d{4}$/.test(txt)) {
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
                            el => el.children.length === 0 && /^\\d{1,2}$/.test(el.textContent.trim())
                        );
                        if (badge) badge.textContent = String(idx + 1);
                    }
                    if (listContainer) listContainer.appendChild(item.row);
                });
            })();
            """

code = code[:start_idx] + final_js + code[end_idx:]
with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已完成：1) 前兩頁圓圈連續編號 1..N 雙重鎖定；2) 當沖表頭/股名/內文字體 100% 複製前兩頁規格！")
