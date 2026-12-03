with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

s_idx = code.find("// 隱藏原本被包在窄框裡裁切掉的舊表頭")
e_idx = code.find("dtRows.forEach(r => {", s_idx)
assert s_idx != -1 and e_idx != -1, "找不到目標區塊"

fixed_header_js = """// 1. 修正當沖表頭：絕對不能把 <div> 塞進 <tbody>（會被瀏覽器擠進第1欄糊在一起！）
        // 直接把表頭放在 <table> 的正上方（與 <table> 同層同寬 100%），並隱藏舊殘缺表頭
        if (dtHeader) {
            dtHeader.style.setProperty('display', 'none', 'important');
        }
        if (dtRows.length > 0) {
            const parentTbl = dtRows[0].closest('table');
            const anchorEl = parentTbl || dtRows[0].parentElement;
            const outerContainer = anchorEl ? anchorEl.parentElement : null;

            // 清除先前誤塞進 tbody 裡的舊自訂表頭
            document.querySelectorAll('#clean-dt-custom-header').forEach(el => {
                if (el.parentElement !== outerContainer) el.remove();
            });

            if (outerContainer && anchorEl) {
                let customHdr = outerContainer.querySelector('#clean-dt-custom-header');
                if (!customHdr) {
                    customHdr = document.createElement('div');
                    customHdr.id = 'clean-dt-custom-header';
                    const titles = ['排名 / 標的', '昨收價', 'K / D / J (9,3,3)', '5MA乖離 / 收高', 'Tick 對齊當沖限價參考', '昨低防守'];
                    titles.forEach((t, i) => {
                        const cell = document.createElement('div');
                        cell.textContent = t;
                        cell.style.cssText = `font-size:13px;font-weight:600;color:#94a3b8;white-space:nowrap;text-align:${i === 0 ? 'left' : 'center'};`;
                        customHdr.appendChild(cell);
                    });
                    outerContainer.insertBefore(customHdr, anchorEl);
                }
                customHdr.style.cssText = 'display:grid !important;grid-template-columns:24% 9% 16% 12% 29% 10% !important;column-gap:0px !important;align-items:center !important;width:100% !important;padding:14px 16px !important;box-sizing:border-box !important;border-bottom:1px solid rgba(148,163,184,0.12) !important;';
            }
        }

        // 2. 強制統一全站三個分頁所有股票的「股名 (15px)」與「代號 (13px)」字體大小，杜絕第一檔與第二三檔不同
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

        """

code = code[:s_idx] + fixed_header_js + code[e_idx:]

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已將當沖表頭移出 <tbody> 並與表格同寬展開，同時統一全站所有股名字級為 15px！")
