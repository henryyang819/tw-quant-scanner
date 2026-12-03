with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. 調整當沖 7 欄寬度分配：縮小第 6 欄限價參考為剛好貼合三顆膠囊的 275px，將寬度釋放給前 5 欄徹底消除擁擠
old_grid = "const gridCols7 = '230px 76px 96px 148px 112px minmax(265px, 1fr) 78px';"
new_grid = "const gridCols7 = '265px 88px 108px 168px 124px 275px 82px';"
assert old_grid in code, "找不到舊 gridCols7"
code = code.replace(old_grid, new_grid, 1)

# 2. 讓當沖限價膠囊字體大小與內距直接複製前兩頁價格膠囊（不再寫死 12px）
old_pill_block = """                        Array.from(pillCol.querySelectorAll('span, div')).forEach(el => {
                            if (el.children.length === 0) {
                                let t = el.textContent.trim();
                                t = t.replace('停利 +3.0%(含稅費)', '+3%');
                                t = t.replace('停損 -1.5%', '-1.5%');
                                el.textContent = t;
                                el.style.fontSize = '12px';
                                el.style.fontWeight = '700';
                                el.style.whiteSpace = 'nowrap';
                            }
                        });"""

new_pill_block = """                        let refPillSize = '13px';
                        let refPillPad = '4px 10px';
                        if (sampleSwingRow && sampleSwingRow.children[5]) {
                            const refPill = Array.from(sampleSwingRow.children[5].querySelectorAll('span, div')).find(
                                el => el.children.length === 0 && el.textContent.includes('買限')
                            );
                            if (refPill) {
                                const csP = window.getComputedStyle(refPill);
                                refPillSize = csP.fontSize;
                                refPillPad = csP.padding;
                            }
                        }
                        Array.from(pillCol.querySelectorAll('span, div')).forEach(el => {
                            if (el.children.length === 0) {
                                let t = el.textContent.trim();
                                t = t.replace('停利 +3.0%(含稅費)', '+3%');
                                t = t.replace('停損 -1.5%', '-1.5%');
                                el.textContent = t;
                                el.style.setProperty('font-size', refPillSize, 'important');
                                el.style.setProperty('padding', refPillPad, 'important');
                                el.style.fontWeight = '700';
                                el.style.whiteSpace = 'nowrap';
                            }
                        });"""

assert old_pill_block in code, "找不到舊 pill_block"
code = code.replace(old_pill_block, new_pill_block, 1)

# 3. 在 enhanceSwingTables(); 執行完畢的「最後一步」強制把前兩頁波段列表的圓圈編號壓成連續 1, 2, 3, 4...
post_swing_rank_fix = """enhanceSwingTables();
            // 必須在 enhanceSwingTables() 之後執行，確保前兩頁波段列表的圓圈編號不被原始索引覆蓋，永遠為連續 1, 2, 3, 4...
            (function enforceContinuousSwingRanks() {
                const verifyBtns = Array.from(document.querySelectorAll('a, button, span, div')).filter(
                    el => el.children.length === 0 && el.textContent.includes('檢核圖表')
                );
                const groups = new Map();
                verifyBtns.forEach(btn => {
                    let cur = btn.parentElement;
                    while (cur && cur !== document.body) {
                        if (cur.textContent.includes('買限') && !cur.textContent.includes('排名 / 標的')) {
                            const p = cur.parentElement;
                            if (p) {
                                if (!groups.has(p)) groups.set(p, []);
                                if (!groups.get(p).includes(cur)) groups.get(p).push(cur);
                            }
                            break;
                        }
                        cur = cur.parentElement;
                    }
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
            })();"""

assert "enhanceSwingTables();" in code, "找不到 enhanceSwingTables();"
code = code.replace("enhanceSwingTables();", post_swing_rank_fix, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已完成：1) 當沖限價膠囊字級複製前兩頁並縮小欄寬釋放前五欄空間；2) 前兩頁連續編號 1..N 鎖定在最後一步執行！")
