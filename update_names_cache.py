with open("patch_daytrade.py", "r", encoding="utf-8") as f:
    code = f.read()

extra_fetcher = '''
    # 若本地檔案缺漏，自動從證交所/櫃買中心 OpenAPI 抓取全市場上市櫃中文股名並快取
    cache_file = "data/tw_stock_names.json"
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as cf:
                name_map.update(json.load(cf))
        except Exception:
            pass

    if len(name_map) < 1500:
        import urllib.request, ssl
        ctx = ssl._create_unverified_context()
        urls = [
            "https://openapi.twse.com.tw/v1/opendata/t187ap03_L",
            "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"
        ]
        fetched = {}
        for u in urls:
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                    rows = json.loads(resp.read().decode("utf-8"))
                    for r in rows:
                        tk = str(r.get("公司代號") or r.get("SecuritiesCompanyCode") or "").strip()
                        nm = str(r.get("公司簡稱") or r.get("CompanyAbbreviation") or "").strip()
                        if tk and nm:
                            fetched[tk] = nm
            except Exception:
                pass
        if fetched:
            name_map.update(fetched)
            os.makedirs("data", exist_ok=True)
            with open(cache_file, "w", encoding="utf-8") as cf:
                json.dump(name_map, cf, ensure_ascii=False, indent=2)
'''

if "tw_stock_names.json" not in code:
    code = code.replace("    return name_map", extra_fetcher + "\n    return name_map")
    with open("patch_daytrade.py", "w", encoding="utf-8") as f:
        f.write(code)
print("✅ 已為 patch_daytrade.py 加入全市場上市櫃中文股名快取機制！")
