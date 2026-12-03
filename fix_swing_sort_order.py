with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 在 apply_all_ui.py 處理完每一列波段卡片並扣分後，強制依最新信心總分降冪排序並重編左側排名圓圈
old_marker = "# 同步更新 HTML 中已存在卡片的"
target_snippet = """for tr in tbody.find_all("tr", recursive=False):"""

sort_patch = """
        # 依扣分後的最新信心總分由高到低重新排序，並同步重編左側排名圓圈 (1, 2, 3...)
        rows_with_score = []
        for r_tr in tbody.find_all("tr", recursive=False):
            sc_el = r_tr.select_one(".score-num, .conf-score, td:nth-child(3) div, td:nth-child(3) span")
            sc_val = 0
            if sc_el:
                import re as _re
                m_sc = _re.search(r"(\\d+)", sc_el.get_text(strip=True))
                if m_sc:
                    sc_val = int(m_sc.group(1))
            rows_with_score.append((sc_val, r_tr))

        if rows_with_score:
            rows_with_score.sort(key=lambda x: x[0], reverse=True)
            for new_rank, (_, r_tr) in enumerate(rows_with_score, 1):
                badge = r_tr.select_one("td:first-child span, td:first-child div > span, .rank-badge")
                if badge and badge.get_text(strip=True).isdigit():
                    badge.string = str(new_rank)
                tbody.append(r_tr)
"""

if "rows_with_score.sort" not in code:
    # 插入在處理完波段 tbody 的迴圈後方
    anchor = "tbody.append(tr)"
    if anchor in code:
        parts = code.rsplit(anchor, 1)
        code = parts[0] + anchor + "\n" + sort_patch + parts[1]
    else:
        # 若結構不同，直接附加在 HTML 寫入前針對所有波段 table 重排
        inject_before = 'with open("index.html", "w"'
        helper_block = """
for tbl in soup.find_all("table"):
    if "信心總分" in tbl.get_text():
        tb = tbl.find("tbody")
        if tb:
            trs = tb.find_all("tr", recursive=False)
            scored = []
            for r in trs:
                tds = r.find_all("td", recursive=False)
                sc = 0
                if len(tds) >= 3:
                    import re as _re
                    m_s = _re.search(r"(\\d+)", tds[2].get_text(" ", strip=True))
                    if m_s:
                        sc = int(m_s.group(1))
                scored.append((sc, r))
            scored.sort(key=lambda x: x[0], reverse=True)
            for idx_r, (_, r) in enumerate(scored, 1):
                first_td = r.find("td")
                if first_td:
                    for sp in first_td.find_all(["span", "div"]):
                        if sp.get_text(strip=True).isdigit():
                            sp.string = str(idx_r)
                            break
                tb.append(r)
"""
        code = code.replace(inject_before, helper_block + "\n" + inject_before)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已修復波段列表排序與排名圓圈編號同步邏輯！")
