"""Generate predeclared synthetic UI fixtures; never consumes retrieval results.

Run from any directory with the project's Pillow-enabled Python. Output paths
are anchored here. Metadata descriptions are HUMAN-ONLY, not embedding input:
retrieval must use the PNG pixels and/or OCR only, never category or labels.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Fixed evaluation design, declared before model retrieval or scoring.
SPECS = [
    ("terminal", "Missing requests dependency in Python", "module"),
    ("terminal", "Near duplicate missing requests dependency with another prompt", "module_alt"),
    ("terminal", "PostgreSQL connection refused on local port 5432", "connection"),
    ("terminal", "Permission denied writing an application log", "permission"),
    ("terminal", "JavaScript syntax error with missing closing parenthesis", "syntax"),
    ("distractor", "Successful terminal build, not an error", "build"),
    ("receipt", "Market receipt total INR 842.00", "market"),
    ("receipt", "Near duplicate market receipt with total INR 824.00", "market_wrong"),
    ("receipt", "Cafe receipt for two cappuccinos and a sandwich", "cafe"),
    ("receipt", "Blurred hardware receipt with batteries and cable", "hardware"),
    ("payment", "Successful INR 1,250.00 transfer to Demo Studio", "pay"),
    ("payment", "Near duplicate INR 1,250.00 success with alternate layout", "pay_alt"),
    ("payment", "Wrong amount: successful INR 125.00 to Demo Studio", "pay_small"),
    ("payment", "Wrong amount: successful INR 12,500.00 to Demo Studio", "pay_large"),
    ("payment", "Failed INR 1,250.00 transfer to Demo Studio", "pay_failed"),
    ("payment", "Successful INR 320.00 transfer to Demo Cafe", "pay_cafe"),
    ("website", "Purple left sidebar and white three-card project dashboard", "sidebar"),
    ("website", "Orange centered landing page hero with two call-to-action buttons", "hero"),
    ("website", "Dark dashboard with teal chart and four metric tiles", "analytics"),
    ("website", "Purple top navigation above three project cards, no sidebar", "topnav"),
    ("website", "Monochrome two-column editorial site with oversized serif heading", "editorial"),
    ("website", "Orange left sidebar project dashboard; visual distractor", "orange_sidebar"),
    ("distractor", "Calendar week grid with fictional planning appointments", "calendar"),
    ("distractor", "Schematic city map with park, roads and three pins", "map"),
]


def build_metadata():
    manifest = {
        "dataset_type": "synthetic_ui_fixtures",
        "disclosure": "Entirely synthetic UI test images drawn with Pillow; not real user screenshots. All names, transactions and content are fictional. Labels are predeclared before retrieval; this is not a natural-screenshot benchmark.",
        "metadata_usage": "Descriptions, categories, variant names and relevance labels are human-only. Embedding inputs must contain images and/or their OCR only.",
        "items": [{"id": f"s{i:02d}", "file": f"images/s{i:02d}.png", "category": category, "description": description, "variant": variant} for i, (category, description, variant) in enumerate(SPECS, 1)],
    }
    rows = [
        ("q01", "Python cannot import the requests module", ["s01", "s02"], "semantic"),
        ("q02", "ModuleNotFoundError: No module named 'requests'", ["s01", "s02"], "exact"),
        ("q03", "Database connection refused on localhost port 5432", ["s03"], "semantic"),
        ("q04", "Permission denied: /var/log/demo/app.log", ["s04"], "exact"),
        ("q05", "JavaScript error caused by a missing closing parenthesis", ["s05"], "semantic"),
        ("q06", "A terminal showing a successful production build", ["s06"], "semantic"),
        ("q07", "Demo Market receipt with TOTAL INR 842.00", ["s07"], "exact"),
        ("q08", "Demo Market receipt with TOTAL INR 824.00", ["s08"], "exact"),
        ("q09", "Cafe receipt for two cappuccinos and a sandwich", ["s09"], "semantic"),
        ("q10", "Hardware shop receipt for batteries and a USB cable", ["s10"], "semantic"),
        ("q11", "Successful payment of INR 1,250.00 to Demo Studio", ["s11", "s12"], "exact"),
        ("q12", "Successful payment of INR 125.00 to Demo Studio", ["s13"], "exact"),
        ("q13", "Successful payment of INR 12,500.00 to Demo Studio", ["s14"], "exact"),
        ("q14", "Failed payment of INR 1,250.00 to Demo Studio", ["s15"], "exact"),
        ("q15", "Successful transfer to Demo Cafe for INR 320.00", ["s16"], "semantic"),
        ("q16", "Project dashboard with a purple left sidebar and three white cards", ["s17"], "visual"),
        ("q17", "Orange landing page with a centered hero and two buttons", ["s18"], "visual"),
        ("q18", "Dark analytics dashboard with a teal chart and four metric tiles", ["s19"], "visual"),
        ("q19", "Project cards under a purple top navigation bar, without a sidebar", ["s20"], "visual"),
        ("q20", "Black and white editorial website with a large serif headline", ["s21"], "visual"),
        ("q21", "Project dashboard with an orange left sidebar", ["s22"], "visual"),
    ]
    queries = {
        "positive": [{"id": qid, "query": text, "relevant_ids": ids, "kind": kind} for qid, text, ids, kind in rows],
        "negative": [
            {"id": "n01", "query": "A medical chest X-ray showing a fractured rib", "relevant_ids": []},
            {"id": "n02", "query": "A flight boarding pass from Tokyo to Paris with seat 18A", "relevant_ids": []},
        ],
    }
    return manifest, queries


def generate():
    # Optional dependency deliberately imported lazily so metadata tests use stdlib.
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    def font(size=22, mono=False, serif=False):
        name = "consola.ttf" if mono else "georgia.ttf" if serif else "segoeui.ttf"
        for path in (Path("C:/Windows/Fonts") / name, Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSansMono.ttf" if mono else "DejaVuSans.ttf")):
            if path.exists():
                return ImageFont.truetype(str(path), size)
        return ImageFont.load_default(size=size)

    manifest, queries = build_metadata()
    # Freeze declared labels on disk before drawing; no model is called anywhere.
    ROOT.mkdir(parents=True, exist_ok=True)
    for filename, obj in (("manifest.json", manifest), ("queries.json", queries)):
        (ROOT / filename).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    images = ROOT / "images"
    images.mkdir(exist_ok=True)
    for item in manifest["items"]:
        v = item["variant"]
        im = Image.new("RGB", (1100, 760), "#eef1f6")
        d = ImageDraw.Draw(im)

        def text(x, y, value, size=22, fill="#202535", mono=False, serif=False):
            d.text((x, y), value, font=font(size, mono, serif), fill=fill, spacing=13)

        def box(coords, fill, radius=14, outline=None):
            d.rounded_rectangle(coords, radius=radius, fill=fill, outline=outline)

        def browser(title):
            d.rectangle((0, 0, 1100, 53), fill="#dce1e9")
            for x, c in ((24, "#ee6868"), (48, "#edbe55"), (72, "#63bf86")):
                d.ellipse((x, 20, x+12, 32), fill=c)
            box((140, 12, 960, 41), "#ffffff", 6)
            text(165, 14, "demo.invalid / " + title, 16)

        if v in {"module", "module_alt", "connection", "permission", "syntax", "build"}:
            im.paste("#10151f", (0, 0, 1100, 760))
            d.rectangle((0, 0, 1100, 54), fill="#282e3c")
            text(28, 13, "Terminal  -  demo workspace", 22, "#dce5f1", True)
            lines = {
                "module": "$ python app.py\nTraceback (most recent call last):\n  File \"app.py\", line 3, in <module>\n    import requests\nModuleNotFoundError: No module named 'requests'",
                "module_alt": "demo@workstation:~/client$ python app.py\nTraceback (most recent call last):\n  File \"app.py\", line 3, in <module>\n    import requests\nModuleNotFoundError: No module named 'requests'\n\n(.venv) demo@workstation:~/client$",
                "connection": "$ psql -h localhost -p 5432\npsql: error: connection to server at localhost\nport 5432 failed: Connection refused\nIs the server running and accepting connections?",
                "permission": "$ python write_log.py\nTraceback (most recent call last):\n  File \"write_log.py\", line 8, in <module>\n    open('/var/log/demo/app.log', 'w')\nPermissionError: [Errno 13] Permission denied:\n/var/log/demo/app.log",
                "syntax": "$ node server.js\n/demo/server.js:14\nconsole.log('Ready'\n                  ^\nSyntaxError: missing ) after argument list",
                "build": "$ npm run build\n> demo-site build\nCompiling production assets...\n24 modules transformed.\nBuild completed successfully in 1.8s\nOutput: dist/index.html",
            }
            text(34, 96, lines[v], 23, "#76e7ad" if v == "build" else "#e2e8f3", True)
            if v != "build":
                box((28, 590, 1070, 646), "#3b2029", 6)
                text(46, 604, "Process exited with code 1", 20, "#ffb4b4", True)
        elif item["category"] == "receipt":
            im.paste("#c9c3b7", (0, 0, 1100, 760))
            box((325, 30, 785, 710), "#fdfbf4", 3)
            if v.startswith("market"):
                title, rows, total = "DEMO MARKET", ["Rice 2 kg             240.00", "Milk 2 packs          120.00", "Fruit basket          300.00", "Pantry goods          " + ("182.00" if v == "market" else "164.00")], "842.00" if v == "market" else "824.00"
            elif v == "cafe":
                title, rows, total = "DEMO CAFE", ["Cappuccino x2         240.00", "Veg sandwich           80.00"], "320.00"
            else:
                title, rows, total = "DEMO HARDWARE", ["AA batteries x4       180.00", "USB cable             220.00"], "400.00"
            text(365, 62, title, 28, mono=True)
            text(365, 114, "FICTIONAL STORE\nOrder DEMO-104\n15 DEC 2026   10:30", 18, mono=True)
            text(350, 220, "-----------------------------", 20, mono=True)
            text(350, 270, "\n".join(rows), 19, mono=True)
            text(350, 475, "-----------------------------", 20, mono=True)
            text(350, 520, "TOTAL INR " + total, 27, mono=True)
            text(350, 582, "Paid: demo wallet\nThank you for visiting", 18, mono=True)
            if v == "hardware":
                im = im.filter(ImageFilter.GaussianBlur(1.7))
                d = ImageDraw.Draw(im)
        elif item["category"] == "payment":
            failed = v == "pay_failed"
            accent = "#cf505c" if failed else "#197760"
            im.paste("#e7f2ee", (0, 0, 1100, 760))
            box((300, 35, 800, 710), "#ffffff", 24)
            text(338, 61, "DEMO PAY  /  transaction", 20)
            cx = 550 if v != "pay_alt" else 410
            d.ellipse((cx-42, 140, cx+42, 224), fill=accent)
            text(cx-17, 152, "!" if failed else "✓", 43, "white")
            text(360, 254, "Payment failed" if failed else "Payment successful", 30, accent)
            amount = {"pay_small": "125.00", "pay_large": "12,500.00", "pay_cafe": "320.00"}.get(v, "1,250.00")
            text(370, 322, "INR " + amount, 43)
            text(350, 420, "To: Demo Cafe" if v == "pay_cafe" else "To: Demo Studio", 26)
            text(350, 474, "Reference: DEMO-" + item["id"].upper(), 20)
            text(350, 514, "15 Dec 2026  |  10:45", 20)
            text(350, 580, "Not debited. Please retry." if failed else "Transfer completed", 21, accent)
        elif v in {"sidebar", "orange_sidebar", "topnav"}:
            browser("projects")
            accent = "#7042b5" if v != "orange_sidebar" else "#e9862a"
            side = v != "topnav"
            d.rectangle((0, 53, 220 if side else 1100, 760 if side else 132), fill=accent)
            text(25, 78, "FORM / Studio", 24, "white")
            text(25 if side else 490, 180 if side else 80, "Projects\n\nTeam\n\nSettings" if side else "Projects    Team    Settings", 22, "white")
            x = 260 if side else 50
            text(x, 175, "Your workspace", 37)
            text(x, 238, "Plan work. Share progress.", 22, "#737b8d")
            for i, title in enumerate(("Brand refresh", "Mobile concept", "Client portal")):
                left = x + i * (265 if side else 335)
                box((left, 325, left+235 if side else left+300, 580), "white")
                box((left+20, 350, left+90, 416), "#e4ddf1" if v != "orange_sidebar" else "#f7dec5")
                text(left+20, 450, title, 20)
                text(left+20, 500, "In progress", 18, "#737b8d")
        elif v == "hero":
            browser("launch")
            im.paste("#f5a43c", (0, 53, 1100, 760))
            text(45, 82, "NOVA", 28)
            text(770, 89, "Product    About    Log in", 19)
            text(200, 247, "Make room for ideas.", 61)
            text(270, 353, "A simpler space for your next project.", 28)
            box((325, 450, 550, 515), "#242429")
            box((575, 450, 800, 515), "#fff3de")
            text(363, 466, "Get started", 24, "white")
            text(608, 466, "Watch demo", 24)
        elif v == "analytics":
            browser("metrics")
            im.paste("#101c25", (0, 53, 1100, 760))
            text(45, 86, "Metrics / Overview", 32, "#e3f2f4")
            for i, value in enumerate(("12.4k", "84%", "2,160", "3.8s")):
                x = 45 + i*262
                box((x, 170, x+238, 290), "#1e313e")
                text(x+22, 188, ("Visits", "Retention", "Projects", "Latency")[i], 20, "#a4bdc8")
                text(x+22, 226, value, 33, "#4dd6c1")
            box((45, 330, 1060, 666), "#1e313e")
            for y in (390, 470, 550, 630):
                d.line((80, y, 1020, y), fill="#334b58", width=1)
            d.line([(85,590),(215,550),(345,566),(475,450),(605,470),(735,395),(865,420),(1010,365)], fill="#4dd6c1", width=7)
        elif v == "editorial":
            browser("journal")
            im.paste("#faf9f5", (0, 53, 1100, 760))
            text(45, 86, "THE DAILY FORM", 30, serif=True)
            d.line((45, 150, 1050, 150), fill="#202020", width=3)
            text(45, 218, "Notes on\neveryday\nspaces.", 72, serif=True)
            d.rectangle((660, 215, 1040, 570), fill="#222222")
            d.ellipse((730, 280, 980, 530), fill="#e1dfd8")
            text(660, 608, "Architecture / Issue 04", 24, serif=True)
        elif v == "calendar":
            browser("calendar")
            text(45, 90, "Team calendar / Week 42", 34)
            for i, day in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
                x = 80+i*200
                text(x+25, 180, day, 23)
                for row in range(4):
                    box((x, 230+row*105, x+184, 325+row*105), "white", 5, "#d2d8e1")
            box((285, 340, 460, 420), "#b8d5fa", 6)
            text(302, 357, "Design sync", 19)
            box((685, 450, 860, 530), "#c9e9d3", 6)
            text(703, 467, "Planning", 19)
        else:
            browser("map")
            im.paste("#e6e3da", (0, 53, 1100, 760))
            for x in range(70, 1100, 180):
                d.line((x, 53, x+130, 760), fill="white", width=22)
            for y in range(120, 760, 150):
                d.line((0, y, 1100, y-70), fill="white", width=22)
            box((420, 260, 720, 495), "#a4c8a1", 30)
            text(490, 360, "Demo Park", 24)
            for x, y in ((230,250),(780,310),(380,590)):
                d.ellipse((x-18,y-18,x+18,y+18), fill="#bd5055")
                d.polygon(((x-14,y+10),(x+14,y+10),(x,y+42)), fill="#bd5055")
        # This disclosure is constant and carries no retrieval ground truth.
        d.rectangle((0, 728, 1100, 760), fill="#e4e7ec")
        text(18, 735, "SYNTHETIC UI FIXTURE  |  FICTIONAL DATA  |  NOT A REAL USER SCREENSHOT", 14)
        im.save(ROOT / item["file"], format="PNG", optimize=False)
    actual = sorted(p.name for p in images.glob("*.png"))
    expected = sorted(f"s{i:02d}.png" for i in range(1, 25))
    if actual != expected:
        raise RuntimeError("Image directory contains unexpected or missing PNG files")
    print(f"Generated {len(actual)} synthetic PNGs at {images}")
    print(f"Predeclared queries: {len(queries['positive'])} positive, {len(queries['negative'])} no-match")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    generate()
