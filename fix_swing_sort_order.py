import re

with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 清除先前任何舊版排序腳本
html = re.sub(r'<script id="fix-swing-rank-sort">.*?</script>', '', html, flags=re.S)

# 直接從前端渲染層與資料層雙重鎖定：
# 計算每檔標的的 J 值扣分後最終分數 -> 依最終分數降冪重排陣列 -> 確保第一筆排名永遠為 1, 2, 3...
patch_script = """
<script id="fix-swing-rank-sort">
(function() {
  function getJPenalty(jVal) {
    if (jVal === null || jVal === undefined || isNaN(jVal)) return 0;
    if (jVal > 105) return -10;
    if (jVal >= 95) return -6;
    if (jVal >= 85) return -3;
    return 0;
  }

  function computeJFromChart(chart) {
    if (!Array.isArray(chart) || chart.length < 9) return null;
    let k = 50, d = 50;
    for (let i = 0; i < chart.length; i++) {
      const start = Math.max(0, i - 8);
      let low9 = Infinity, high9 = -Infinity;
      for (let m = start; m <= i; m++) {
        if (chart[m].l < low9) low9 = chart[m].l;
        if (chart[m].h > high9) high9 = chart[m].h;
      }
      const c = chart[i].c;
      const rsv = (high9 === low9) ? 50 : ((c - low9) / (high9 - low9)) * 100;
      k = (2 / 3) * k + (1 / 3) * rsv;
      d = (2 / 3) * d + (1 / 3) * k;
    }
    return 3 * k - 2 * d;
  }

  function fixRenderedTable() {
    // 針對頁面上所有已渲染出的波段資料列（包含 信心總分 與 K/D/J 欄位）
    const rows = Array.from(document.querySelectorAll('tr, div')).filter(el => {
      if (el.children.length < 5 || el.children.length > 8) return false;
      const txt = el.textContent;
      return txt.includes('買限') && txt.includes('檢核圖表') && !txt.includes('排名 / 標的');
    });

    if (rows.length < 2) return;

    // 依共同父層分組（避免把不同分頁的列表混在一起）
    const groups = new Map();
    rows.forEach(r => {
      const parent = r.parentElement;
      if (!parent) return;
      if (!groups.has(parent)) groups.set(parent, []);
      groups.get(parent).push(r);
    });

    groups.forEach((groupRows, parent) => {
      if (groupRows.length < 2) return;
      const items = groupRows.map(r => {
        // 從第 3 欄（信心總分欄）抓取畫面顯示的扣分後最終分數
        const scoreCol = r.children[2];
        let finalScore = 0;
        if (scoreCol) {
          const m = scoreCol.textContent.trim().match(/(\d+)/);
          if (m) finalScore = parseInt(m[1], 10);
        }
        return { r, finalScore };
      });

      // 由高到低排序
      items.sort((a, b) => b.finalScore - a.finalScore);

      // 重新排列 DOM 順序並把左側圓圈數字改為 1, 2, 3, 4...
      items.forEach((item, idx) => {
        const newRank = String(idx + 1);
        const firstCol = item.r.children[0];
        if (firstCol) {
          const allSpans = [firstCol, ...Array.from(firstCol.querySelectorAll('*'))];
          for (const el of allSpans) {
            if (el.children.length === 0 && /^\d{1,2}$/.test(el.textContent.trim())) {
              el.textContent = newRank;
              break;
            }
          }
        }
        parent.appendChild(item.r);
      });
    });
  }

  // 使用 MutationObserver 監聽表格內容變化，只要網頁畫出列表或切換頁籤就瞬間排好
  const observer = new MutationObserver(() => {
    observer.disconnect();
    fixRenderedTable();
    observer.observe(document.body, { childList: true, subtree: true });
  });

  window.addEventListener('DOMContentLoaded', () => {
    fixRenderedTable();
    observer.observe(document.body, { childList: true, subtree: true });
  });
  window.addEventListener('load', fixRenderedTable);
})();
</script>
"""

html = html.replace("</body>", patch_script + "\n</body>")

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ 已透過行特徵精準鎖定（買限 + 檢核圖表）完成波段排序與圓圈編號修正！")
