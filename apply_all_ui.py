import patch_daytrade
import add_kdj_all_tabs
import swing_guard
import mobile_ui

def run_all():
    patch_daytrade.run_daytrade_radar()
    patch_daytrade.inject_daytrade_html()
    add_kdj_all_tabs.inject_kdj_columns()
    swing_guard.inject_swing_guard()
    mobile_ui.inject_mobile_rwd()
    print("🎉 全部 4 大功能（盤前當沖、全分頁 K/D/J、J值過熱扣分與重編 1~5、手機版卡片）已全數注入 index.html！")

if __name__ == "__main__":
    run_all()
