import re

with open(r"C:\Users\Admin\OneDrive\Documents\New OpenCode Project\vedic_astrology\web\templates\index.html", "r", encoding="utf-8") as f:
    content = f.read()

js_match = re.search(r"<script>(.*?)</script>", content, re.DOTALL)
if js_match:
    js = js_match.group(1)
    opens = js.count("{")
    closes = js.count("}")
    p_open = js.count("(")
    p_close = js.count(")")
    bt = js.count("`")
    funcs = re.findall(r"function (\w+)", js)
    needed = ["displayChart", "displayDasha", "displayYogas", "displayDoshas", "displayPredictions", "displayMuhurat", "displayRemedies", "verdictBadge", "refBlock"]
    print("Braces: %d open, %d close, diff=%d" % (opens, closes, opens - closes))
    print("Parens: %d open, %d close, diff=%d" % (p_open, p_close, p_open - p_close))
    print("Backticks: %d (even: %s)" % (bt, bt % 2 == 0))
    print("File size: %d bytes" % len(content))
    for fn in needed:
        print("  %s: %s" % (fn, "FOUND" if fn in funcs else "MISSING"))
else:
    print("No script tag found")
