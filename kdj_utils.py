import pandas as pd
import numpy as np

def calc_kdj(df, n=9):
    """計算標準台股 KDJ (9, 3, 3) 指標，回傳最新一筆的 (K, D, J) 與前一日 (prev_K, prev_D)"""
    cols = {c.lower(): c for c in df.columns}
    high = df[cols["high"]].astype(float)
    low = df[cols["low"]].astype(float)
    close = df[cols["close"]].astype(float)

    low_n = low.rolling(window=n, min_periods=n).min()
    high_n = high.rolling(window=n, min_periods=n).max()
    denom = (high_n - low_n).replace(0, np.nan)
    rsv = ((close - low_n) / denom * 100).fillna(50.0)

    k_vals = [50.0]
    d_vals = [50.0]
    for r in rsv.iloc[1:]:
        k_curr = (2.0 / 3.0) * k_vals[-1] + (1.0 / 3.0) * float(r)
        d_curr = (2.0 / 3.0) * d_vals[-1] + (1.0 / 3.0) * k_curr
        k_vals.append(k_curr)
        d_vals.append(d_curr)

    k_last = round(k_vals[-1], 1)
    d_last = round(d_vals[-1], 1)
    j_last = round(3.0 * k_last - 2.0 * d_last, 1)
    k_prev = round(k_vals[-2], 1) if len(k_vals) >= 2 else k_last
    d_prev = round(d_vals[-2], 1) if len(d_vals) >= 2 else d_last
    return k_last, d_last, j_last, k_prev, d_prev
