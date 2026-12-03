with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. 將「⚡ 盤前當沖」7 欄改為滿版 fr 比例分配（width: 100%），消除右側空白與中間擁擠
old_grid = "const gridCols7 = '265px 88px 108px 168px 124px 275px 82px';"
new_grid = "const gridCols7 = '1.85fr 0.72fr 0.88fr 1.25fr 0.95fr 2.15fr 0.72fr';"
assert old_grid in code, "找不到舊 gridCols7"
code = code.replace(old_grid, new_grid, 1)

old_box = "rEl.style.boxSizing = 'border-box';"
new_box = "rEl.style.boxSizing = 'border-box';\n                    rEl.style.width = '100%';"
code = code.replace(old_box, new_box, 1)

# 2. 直接在 enhanceSwingTables() 的最後，針對每個非當沖 <table> 的 tbody tr 依扣分後分數由高到低重排，
#    並精準修改第一個 <td> 裡的圓圈數字為連續 1, 2, 3, 4...
target_marker = "// 必須在 enhanceSwingTables() 之後執行"
end_marker = "})();\n            try {"
s_idx = code.find(target_marker)
e_idx = code.find("} finally {", s_idx)
assert s_idx != -1 and e_idx != -1, "找不到 post_swing_rank_fix 區塊"

exact_table_rank_fix = """// 直接針對前兩頁 <table> 的 <tbody> <tr> 依扣分後最終信心總分由高到低重排，並把第一欄圓圈改為 1, 2, 3, 4...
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
                        const m = tds[2].textContent.trim().match(/(\\d+)/);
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
                            el => el.children.length === 0 && /^\\d{1,2}$/.test(el.textContent.trim())
                        );
                        if (leafNums.length > 0) {
                            leafNums[0].textContent = newRank;
                        } else {
                            // 若數字是直接文字節點
                            const walker = document.createTreeWalker(firstTd, NodeFilter.SHOW_TEXT, null);
                            let n;
                            while ((n = walker.nextNode())) {
                                const t = n.nodeValue.trim();
                                if (/^\\d{1,2}$/.test(t)) {
                                    n.nodeValue = n.nodeValue.replace(t, newRank);
                                    break;
                                }
                            }
                        }
                    }
                    tbody.appendChild(item.tr);
                });
            });
        """

code = code[:s_idx] + exact_table_rank_fix + code[e_idx:]

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已從 <table> 源頭修正前兩頁排名編號 1..N 與分數排序，並將當沖 7 欄改為 100% 滿版比例分配！")
