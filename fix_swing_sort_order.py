import re

with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 移除上一版測試腳本
html = re.sub(r'<script id="fix-swing-rank-sort">.*?</script>', '', html, flags=re.S)

# 1. 直接對嵌在 index.html 中的波段標的 JSON 資料（若存在）做扣分後重排與 rank 重編
def reorder_embedded_json(text):
    # 尋找包含 "6150" (撼訊) 與 "6148" (驊宏資) 的 JSON 陣列並依 score 降冪排列
    import json
    def repl_array(m):
        raw_arr = m.group(0)
        try:
            arr = json.loads(raw_arr)
            if isinstance(arr, list) and len(arr) >= 2 and isinstance(arr[0], dict) and ("score" in arr[0] or "confidence" in arr[0]):
                key = "score" if "score" in arr[0] else "confidence"
                arr.sort(key=lambda x: float(x.get(key, 0)), reverse=True)
                for idx, item in enumerate(arr, 1):
                    if "rank" in item:
                        item["rank"] = idx
                return json.dumps(arr, ensure_ascii=False)
        except Exception:
            pass
        return raw_arr
    return re.sub(r'\[\s*\{[^{}]*"(?:score|confidence)"[\s\S]*?\}\s*\]', repl_array, text)

html = reorder_embedded_json(html)

# 2. 注入強健的前端 DOM 排序器：直接以「信心總分欄位（包含 J極熱 / J偏熱 / 純數字）」為基準，
#    由每一列往上找共同父容器，依分數由高到低重排所有兄弟列並把最左側圓圈改成 1, 2, 3, 4...
sort_js = """
<script id="fix-swing-rank-sort">
(function() {
  function sortAllSwingTables() {
    // 找出所有包含「信心總分」的表頭容器
    const allNodes = Array.from(document.querySelectorAll('div, tr, section, table'));
    allNodes.forEach(node => {
      // 必須是直接包含「排名 / 標的」與「信心總分」且不包含多行資料的表頭列
      const directText = Array.from(node.children).map(c => c.textContent.trim()).join('|');
      if (!directText.includes('排名') || !directText.includes('信心總分')) return;

      // 找出表頭列緊接在後面的資料列（可能在 nextElementSibling 的子層，或是同層後面的兄弟節點）
      let container = node.nextElementSibling;
      let rows = [];
      if (container && container.children.length >= 2) {
        rows = Array.from(container.children);
      } else if (node.parentElement) {
        container = node.parentElement;
        const siblings = Array.from(container.children);
        const startIdx = siblings.indexOf(node);
        rows = siblings.slice(startIdx + 1).filter(el => el.children && el.children.length >= 4);
      }

      if (rows.length < 2) return;

      const parsed = rows.map(r => {
        const cols = Array.from(r.children);
        // 尋找包含分數的欄位（第 3 欄或含有 J極熱/J偏熱 或純兩位數分數的欄位）
        let score = -1;
        for (let i = 1; i < Math.min(cols.length, 5); i++) {
          const txt = cols[i].textContent.trim();
          // 排除昨收價（有小數點）與 RSI（有斜線 /）
          if (!txt.includes('.') && !txt.includes('/')) {
            const m = txt.match(/(\d{2,3})/);
            if (m) {
              score = parseInt(m[1], 10);
              break;
            }
          }
        }
        return { el: r, score };
      });

      if (parsed.filter(p => p.score > 0).length < 2) return;

      // 依信心總分由高到低排序
      parsed.sort((a, b) => b.score - a.score);

      parsed.forEach((item, idx) => {
        const newRank = String(idx + 1);
        const firstCol = item.el.children[0];
        if (firstCol) {
          // 精準更新最左側圓圈裡的數字（1~99）
          const targets = [firstCol, ...Array.from(firstCol.querySelectorAll('*'))];
          for (const t of targets) {
            if (t.children.length === 0 && /^\d{1,2}$/.test(t.textContent.trim())) {
              t.textContent = newRank;
              break;
            }
          }
        }
        container.appendChild(item.el);
      });
    });
  }

  // 頁面載入後與切換頁籤點擊時都立即執行確保排序正確
  window.addEventListener('load', () => setTimeout(sortAllSwingTables, 80));
  document.addEventListener('DOMContentLoaded', () => setTimeout(sortAllSwingTables, 80));
  document.addEventListener('click', () => setTimeout(sortAllSwingTables, 50));
})();
</script>
"""

html = html.replace("</body>", sort_js + "\n</body>")

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ 已更新 index.html 排序腳本！")
