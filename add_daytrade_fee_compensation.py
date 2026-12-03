# 1. 更新 patch_daytrade.py：當沖停利由 1.03 調整為 1.0325（含 0.25% 稅費補償，確保實拿 +3.0% 淨利）
with open("patch_daytrade.py", "r", encoding="utf-8") as f:
    dt = f.read()

dt = dt.replace(
    "align_tw_tick(align_tw_tick(h) * 1.03)",
    "align_tw_tick(align_tw_tick(h) * 1.0325)"
)
with open("patch_daytrade.py", "w", encoding="utf-8") as f:
    f.write(dt)

# 2. 更新 apply_all_ui.py：標示「停利 +3.0%(含稅費)」讓盤中一眼辨識
with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    ui = f.read()

ui = ui.replace("停利 +3.0%", "停利 +3.0%(含稅費)")
with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(ui)

print("✅ 已將當沖停利加入 +0.25% 稅費補償（實拿淨利 +3.0%）！")
