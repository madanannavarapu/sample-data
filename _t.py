import requests
codes = [1004896, 119051, 120703, 119341, 146826]
for c in codes:
    r = requests.get("https://api.mfapi.in/mf/" + str(c), headers={"User-Agent": "x"}, timeout=10)
    d = r.json()
    navs = d.get("data", [])
    print(c, d.get("status"), "data_len=", len(navs), "nav=", navs[-1].get("nav") if navs else "none")
