import re
from bs4 import BeautifulSoup

with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 注入一段在頁面載入後自動執行的精準排序腳本：
# 針對「穩健波段 (+5%)」與「強勢衝刺 (+10%)」區塊內的每一列標的，
# 讀取中間「信心總分」的最終數字（扣分後），由高到低重新排列，並把最左側圓圈編號重編為 1, 2, 3, 4...
sort_js = """
<script id="fix-swing-rank-sort">
(function() {
  function sortSwingLists() {
    // 尋找所有包含「信心總分」標題的容器，其下方的資料列表
    const allElements = Array.from(document.querySelectorAll('*'));
    const headers = allElements.filter(el =>
      el.children.length >= 4 &&
      el.textContent.includes('排名 / 標的') &&
      el.textContent.includes('信心總分')
    );

    headers.forEach(headerEl => {
      // 列表容器通常是標題列的下一個兄弟節點，或同一父層下的後續列表
      let listContainer = headerEl.nextElementSibling;
      if (!listContainer || listContainer.children.length === 0) {
        if (headerEl.parentElement) {
          const siblings = Array.from(headerEl.parentElement.children);
          const idx = siblings.indexOf(headerEl);
          listContainer = siblings.slice(idx + 1).find(el => el.children.length > 0);
        }
      }
      if (!listContainer) return;

      const rows = Array.from(listContainer.children).filter(row => row.textContent.trim().length > 0);
      if (rows.length < 2) return;

      const scoredRows = rows.map(row => {
        const cols = Array.from(row.children);
        // 信心總分位於第 3 欄（索引 2）
        let score = 0;
        if (cols.length >= 3) {
          const m = cols[2].textContent.trim().match(/^(\d+)/);
          if (m) score = parseInt(m[1], 10);
        }
        return { row, score };
      });

      // 確認有抓到有效分數才重排（避免誤動到盤前當沖列表）
      if (scoredRows.every(item => item.score === 0)) return;

      scoredRows.sort((a, b) => b.score - a.score);

      scoredRows.forEach((item, index) => {
        const newRank = String(index + 1);
        const firstCol = item.row.children[0];
        if (firstCol) {
          // 找到左側圓圈數字節點並更新為 1, 2, 3...
          const walker = document.createTreeWalker(firstCol, NodeFilter.SHOW_TEXT, null);
          let node;
          while ((node = walker.nextNode())) {
            const txt = node.nodeValue.trim();
            if (/^\d{1,2}$/.test(txt)) {
              node.nodeValue = node.nodeValue.replace(txt, newRank);
              break;
            }
          }
        }
        listContainer.appendChild(item.row);
      });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => setTimeout(sortSwingLists, 50));
  } else {
    setTimeout(sortSwingLists, 50);
  }
})();
</script>
"""

if "fix-swing-rank-sort" not in html:
    html = html.replace("</body>", sort_js + "\n</body>")

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ 已注入前端自動排序修正，波段列表將嚴格依信心總分由高到低排列並重編 1, 2, 3...！")
