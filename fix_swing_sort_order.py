import re
from bs4 import BeautifulSoup

with open("index.html", "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

for tbl in soup.find_all("table"):
    if "信心總分" in tbl.get_text():
        tb = tbl.find("tbody")
        if not tb:
            continue
        trs = tb.find_all("tr", recursive=False)
        scored = []
        for r in trs:
            tds = r.find_all("td", recursive=False)
            sc = 0
            if len(tds) >= 3:
                m_s = re.search(r"(\d+)", tds[2].get_text(" ", strip=True))
                if m_s:
                    sc = int(m_s.group(1))
            scored.append((sc, r))
        scored.sort(key=lambda x: x[0], reverse=True)
        for idx_r, (_, r) in enumerate(scored, 1):
            first_td = r.find("td")
            if first_td:
                for sp in first_td.find_all(["span", "div"]):
                    txt = sp.get_text(strip=True)
                    if txt.isdigit() and len(txt) <= 2:
                        sp.string = str(idx_r)
                        break
            tb.append(r)

with open("index.html", "w", encoding="utf-8") as f:
    f.write(str(soup))

print("✅ 已安全完成波段列表分數由高到低排序與圓圈編號 (1, 2, 3...) 對齊！")
