with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 找出先前注入的 final-three-tabs-layout-fix 腳本並整段替換為乾淨無衝突的最終版
s_idx = code.find('<script id="final-three-tabs-layout-fix">')
e_idx = code.find('</script>', s_idx) + len('</script>')
assert s_idx != -1 and e_idx > s_idx, "找不到 final-three-tabs-layout-fix 區塊"

clean_unified_script = """<script id="final-three-tabs-layout-fix">
(function() {
    if (!document.getElementById('clean-3tabs-css')) {
        const st = document.createElement('style');
        st.id = 'clean-3tabs-css';
        st.textContent = `
            /* 三頁全部採用標準 fixed 表格佈局，欄位比例 100% 一致 */
            table {
                table-layout: fixed !important;
                width: 100% !important;
                border-collapse: collapse !important;
            }
            table thead {
                display: table-header-group !important;
            }
            table thead tr {
                display: table-row !important;
            }
            table tbody tr {
                display: table-row !important;
            }
            table th, table td {
                display: table-cell !important;
                vertical-align: middle !important;
                white-space: nowrap !important;
            }
            table th {
                text-align: center !important;
                font-size: 13px !important;
                font-weight: 600 !important;
                color: #94a3b8 !important;
                padding: 14px 8px !important;
            }
            table th:first-child, table td:first-child {
                text-align: left !important;
                padding-left: 20px !important;
            }
            table th:last-child, table td:last-child {
                padding-right: 20px !important;
            }

            /* 前兩頁（7欄）與盤前當沖（7欄）完全一致的欄位寬度分配 */
            table:not(#daytrade-tab-panel table) th:nth-child(1), table:not(#daytrade-tab-panel table) td:nth-child(1) { width: 23% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(2), table:not(#daytrade-tab-panel table) td:nth-child(2) { width: 8% !important; text-align: center !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(3), table:not(#daytrade-tab-panel table) td:nth-child(3) { width: 9% !important; text-align: center !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(4), table:not(#daytrade-tab-panel table) td:nth-child(4) { width: 11% !important; text-align: center !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(5), table:not(#daytrade-tab-panel table) td:nth-child(5) { width: 14% !important; text-align: center !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(6), table:not(#daytrade-tab-panel table) td:nth-child(6) { width: 26% !important; text-align: center !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(7), table:not(#daytrade-tab-panel table) td:nth-child(7) { width: 9% !important; text-align: center !important; }

            #daytrade-tab-panel table th:nth-child(1), #daytrade-tab-panel table td:nth-child(1) { width: 23% !important; }
            #daytrade-tab-panel table th:nth-child(2), #daytrade-tab-panel table td:nth-child(2) { width: 8% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(3), #daytrade-tab-panel table td:nth-child(3) { width: 9% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(4), #daytrade-tab-panel table td:nth-child(4) { width: 14% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(5), #daytrade-tab-panel table td:nth-child(5) { width: 11% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(6), #daytrade-tab-panel table td:nth-child(6) { width: 26% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(7), #daytrade-tab-panel table td:nth-child(7) { width: 9% !important; text-align: center !important; }

            /* 統一三頁數值與膠囊字體大小 */
            table td:nth-child(2),
            table td:nth-child(4),
            table td:nth-child(5),
            #daytrade-tab-panel table td:nth-child(7) {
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

    function enforceUnifiedTables() {
        // 清理任何殘留的外部自訂表頭
        document.querySelectorAll('#clean-dt-custom-header').forEach(el => el.remove());

        // (A) 處理前兩頁（「穩健波段」與「強勢衝刺」）：依扣分後最終信心總分由高到低排序、圓圈重編 1..N、限價參考拆兩列
        document.querySelectorAll('table').forEach(tbl => {
            if (tbl.closest('#daytrade-tab-panel')) return;
            const tbody = tbl.querySelector('tbody');
            if (!tbody) return;

            const visibleRows = Array.from(tbody.querySelectorAll('tr')).filter(tr => tr.style.display !== 'none');
            if (visibleRows.length === 0) return;

            // 讀取第 3 欄（信心總分）第一個數字（即扣分後最終分數），嚴格由高到低排序
            const withScores = visibleRows.map(tr => {
                const tdScore = tr.children[2];
                let sc = 0;
                if (tdScore) {
                    const topNode = tdScore.querySelector('div, span, strong, b') || tdScore;
                    const m = (topNode.textContent || '').trim().match(/^([0-9]+)/);
                    if (m) sc = parseInt(m[1], 10);
                }
                return { tr, sc };
            });

            withScores.sort((a, b) => b.sc - a.sc);

            withScores.forEach((item, idx) => {
                const tr = item.tr;
                // 重編第一欄圓圈編號為連續 1, 2, 3, 4...
                const col0 = tr.children[0];
                if (col0) {
                    const badge = Array.from(col0.querySelectorAll('span, div')).find(
                        el => el.children.length === 0 && /^[0-9]{1,2}$/.test((el.textContent || '').trim())
                    );
                    if (badge) badge.textContent = String(idx + 1);
                }
                tbody.appendChild(tr);

                // 將第 6 欄限價參考拆為上下兩列並置中
                const limitTd = tr.children[5];
                if (limitTd && limitTd.dataset.splitTwoRows !== '1') {
                    const leafPills = Array.from(limitTd.querySelectorAll('span, div')).filter(el => {
                        if (el.children.length > 0) return false;
                        const t = (el.textContent || '').trim();
                        return t.includes('買限') || /^[+-][0-9]+(?:\.[0-9]+)?%/.test(t);
                    });
                    if (leafPills.length >= 2) {
                        const buyPill = leafPills.find(p => p.textContent.includes('買限'));
                        const otherPills = leafPills.filter(p => p !== buyPill);
                        const box = document.createElement('div');
                        box.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;';
                        if (buyPill) {
                            const r1 = document.createElement('div');
                            r1.style.cssText = 'display:flex;justify-content:center;';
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
                        limitTd.dataset.splitTwoRows = '1';
                    }
                }
            });
        });

        // (B) 處理第三頁（「⚡ 盤前當沖」）：直接確保 <table> 擁有標準 <thead> 7 欄標題，且與 <tbody> 7 欄資料 100% 垂直對齊
        const dtPanel = document.getElementById('daytrade-tab-panel');
        if (dtPanel) {
            const dtTable = dtPanel.querySelector('table');
            if (dtTable) {
                let thead = dtTable.querySelector('thead');
                if (!thead) {
                    thead = document.createElement('thead');
                    dtTable.insertBefore(thead, dtTable.firstChild);
                }
                thead.style.setProperty('display', 'table-header-group', 'important');
                let headTr = thead.querySelector('tr');
                if (!headTr) {
                    headTr = document.createElement('tr');
                    thead.appendChild(headTr);
                }
                headTr.style.setProperty('display', 'table-row', 'important');
                const dtTitles = ['排名 / 標的', '昨收價', '當沖信心值', 'K / D / J (9,3,3)', '5MA乖離 / 收高', 'Tick 對齊當沖限價參考', '昨低防守'];
                if (headTr.children.length !== 7 || !headTr.textContent.includes('當沖信心值')) {
                    headTr.innerHTML = '';
                    dtTitles.forEach((title, idx) => {
                        const th = document.createElement('th');
                        th.textContent = title;
                        th.style.cssText = `text-align:${idx === 0 ? 'left' : 'center'};font-size:13px;font-weight:600;color:#94a3b8;padding:14px 8px;border-bottom:1px solid rgba(148,163,184,0.12);`;
                        headTr.appendChild(th);
                    });
                }

                const dtBody = dtTable.querySelector('tbody');
                if (dtBody) {
                    const dtRows = Array.from(dtBody.querySelectorAll('tr'));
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

                            let sc = 52, tag = '⚡動能啟動', tagColor = '#38bdf8';
                            if (vr >= 1.5 && vr <= 3.5) { sc += 22; tag = '🔥黃金量比'; tagColor = '#34d399'; }
                            else if (vr > 3.5 && vr <= 6.0) { sc += 16; tag = '🚀主力強攻'; tagColor = '#fbbf24'; }
                            else if (vr > 6.0) { sc += 6; tag = '⚠️爆量防洗'; tagColor = '#f87171'; }
                            else { sc += 12; }

                            if (chPct >= 95) { sc += 14; if (vr >= 1.5 && vr <= 3.5) tag = '🕯️光頭量增'; }
                            else if (chPct >= 85) { sc += 9; }
                            else { sc += 4; }

                            if (jVal >= 60 && jVal <= 85) { sc += 10; }
                            else if (jVal > 85 && jVal <= 95) { sc += 4; tag = '⚠️J偏熱(-4)'; tagColor = '#fbbf24'; }
                            else if (jVal > 95) { sc -= 4; tag = '🔥J極熱(-8)'; tagColor = '#f87171'; }
                            else { sc += 6; }
                            sc = Math.min(98, Math.max(55, sc));

                            confTd = document.createElement('td');
                            confTd.className = 'dt-conf-cell';
                            confTd.style.position = 'relative';
                            confTd.innerHTML = `<div style="display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:28px;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:0 10px;font-weight:700;color:#f8fafc;font-size:14px;line-height:1;">${sc}</div><div style="position:absolute;top:100%;left:50%;transform:translateX(-50%);margin-top:3px;font-size:11px;color:${tagColor};font-weight:600;white-space:nowrap;pointer-events:none;">${tag}</div>`;
                            r.insertBefore(confTd, r.children[2]);
                        }

                        // 將第 6 欄限價參考拆為兩列
                        const pillCol = r.children[5];
                        if (pillCol && pillCol.dataset.dtTwoRows !== '1') {
                            const leafPills = Array.from(pillCol.querySelectorAll('span, div')).filter(el => {
                                if (el.children.length > 0) return false;
                                const t = (el.textContent || '').trim();
                                return t.includes('突破') || t.includes('停利') || t.includes('停損') || /^[+-][0-9]/.test(t);
                            });
                            if (leafPills.length >= 2) {
                                leafPills.forEach(p => {
                                    let t = (p.textContent || '').trim();
                                    t = t.replace('停利 +3.0%(含稅費)', '+3%').replace('停損 -1.5%', '-1.5%');
                                    p.textContent = t;
                                    p.style.setProperty('font-size', '12px', 'important');
                                    p.style.setProperty('font-weight', '700', 'important');
                                });
                                const entryPill = leafPills.find(p => p.textContent.includes('突破'));
                                const exitPills = leafPills.filter(p => p !== entryPill);
                                const wrap = document.createElement('div');
                                wrap.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;';
                                if (entryPill) {
                                    const r1 = document.createElement('div');
                                    r1.style.cssText = 'display:flex;justify-content:center;';
                                    r1.appendChild(entryPill);
                                    wrap.appendChild(r1);
                                }
                                if (exitPills.length > 0) {
                                    const r2 = document.createElement('div');
                                    r2.style.cssText = 'display:flex;justify-content:center;align-items:center;gap:6px;';
                                    exitPills.forEach(p => r2.appendChild(p));
                                    wrap.appendChild(r2);
                                }
                                pillCol.innerHTML = '';
                                pillCol.appendChild(wrap);
                                pillCol.dataset.dtTwoRows = '1';
                            }
                        }

                        const mSc = confTd ? confTd.textContent.match(/([0-9]+)/) : null;
                        return { row: r, score: mSc ? parseInt(mSc[1], 10) : 75 };
                    });

                    scoredDt.sort((a, b) => b.score - a.score);
                    scoredDt.forEach((item, idx) => {
                        const col0 = item.row.children[0];
                        if (col0) {
                            const badge = Array.from(col0.querySelectorAll('span, div')).find(
                                el => el.children.length === 0 && /^[0-9]{1,2}$/.test((el.textContent || '').trim())
                            );
                            if (badge) badge.textContent = String(idx + 1);
                        }
                        dtBody.appendChild(item.row);
                    });
                }
            }
        }

        // (C) 統一全站三頁所有股票的「股名 (15px 粗體)」與「代號 (13px)」字體大小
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
    }

    enforceUnifiedTables();
    setTimeout(enforceUnifiedTables, 120);
    setTimeout(enforceUnifiedTables, 400);
    document.addEventListener('click', () => {
        setTimeout(enforceUnifiedTables, 60);
        setTimeout(enforceUnifiedTables, 220);
    });
})();
</script>"""

code = code[:s_idx] + clean_unified_script + code[e_idx:]

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已將三頁全部統一為原生 <thead> + <tbody> 架構，並鎖定前兩頁分數排序與連續編號 1..N！")
