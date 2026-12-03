with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

s_idx = code.find("if (dtHeader) {")
e_idx = code.find("dtRows.forEach(r => {", s_idx)
assert s_idx != -1 and e_idx != -1, "找不到 dtHeader 區塊"

clean_header_rebuild = """// 隱藏原本被包在窄框裡裁切掉的舊表頭，直接在資料列表正上方建立與資料列同容器、同 6 欄 Grid 的乾淨滿版表頭
        if (dtHeader) {
            dtHeader.style.setProperty('display', 'none', 'important');
        }
        if (dtRows.length > 0) {
            const listWrap = dtRows[0].parentElement;
            if (listWrap) {
                let customHdr = listWrap.querySelector('#clean-dt-custom-header');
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
                    listWrap.insertBefore(customHdr, dtRows[0]);
                }
                customHdr.style.cssText = 'display:grid !important;grid-template-columns:24% 9% 16% 12% 29% 10% !important;column-gap:0px !important;align-items:center !important;width:100% !important;padding:14px 20px !important;box-sizing:border-box !important;border-bottom:1px solid rgba(148,163,184,0.12) !important;';
            }
        }

        """

code = code[:s_idx] + clean_header_rebuild + code[e_idx:]

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已移除被裁切的舊表頭，並直接在當沖資料列正上方建立 100% 滿版對齊的 6 欄表頭！")
