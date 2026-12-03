with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

old_conf_html = """confTd.style.position = 'relative';
                            confTd.innerHTML = `<div style="display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:28px;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:0 10px;font-weight:700;color:#f8fafc;font-size:14px;line-height:1;">${sc}</div><div style="position:absolute;top:100%;left:50%;transform:translateX(-50%);margin-top:3px;font-size:11px;color:${tagColor};font-weight:600;white-space:nowrap;pointer-events:none;">${tag}</div>`;"""

new_conf_html = """confTd.innerHTML = `<div style="position:relative;display:inline-flex;align-items:center;justify-content:center;"><div style="display:inline-flex;align-items:center;justify-content:center;min-width:38px;height:28px;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:0 10px;font-weight:700;color:#f8fafc;font-size:14px;line-height:1;">${sc}</div><div style="position:absolute;top:calc(100% + 4px);left:50%;transform:translateX(-50%);font-size:11px;color:${tagColor};font-weight:600;white-space:nowrap;pointer-events:none;">${tag}</div></div>`;"""

assert old_conf_html in code, "找不到 old_conf_html"
code = code.replace(old_conf_html, new_conf_html, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已修正當沖信心值下方標籤的定位基準層，標籤將精準貼齊各自所屬的分數方框正下方！")
