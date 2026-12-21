"""Office / document / browser agent tasks for the local model through dsh headless, each graded by a script.
usage: python3 run.py [task ...]   (results appended to results.jsonl)"""
import csv, json, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DSH = "/Applications/Qwen4.app/Contents/Resources/dsh.sh"
NOTES = """週會 12/20 下午兩點，出席：王小明、李美玲、陳志豪、林雅婷（請假：張家豪）
- 官網改版延到一月，先修結帳流程的 bug
- 決定：Q1 廣告預算從 50 萬調到 65 萬
- 決定：客服改成週六也有人值班
- 小明 12/28 前把結帳 bug 修好
- 美玲 1/5 前交新的廣告企劃
- 志豪 1/10 前排好週六客服班表
- 雅婷 12/31 前更新 FAQ 頁面
"""
SALES = [("北區", "10月", 120), ("北區", "11月", 135), ("北區", "12月", 150), ("中區", "10月", 80), ("中區", "11月", 95),
         ("中區", "12月", 90), ("南區", "10月", 70), ("南區", "11月", 72), ("南區", "12月", 88), ("東區", "10月", 30),
         ("東區", "11月", 41), ("東區", "12月", 39)]
TOTALS = {"北區": 405, "中區": 265, "南區": 230, "東區": 110}
CONTACTS = [("王小明", "0912-345-678", "Ming@Example.com"), ("王小明", "0912345678", "ming@example.com"),
            ("李美玲", "+886 922 111 222", "MEI@corp.TW"), ("陳志豪", "0933 444 555", "hao@corp.tw"),
            ("李美玲", "0922-111-222", "mei@corp.tw"), ("林雅婷", "(09)55666777", "Ya@Corp.tw")]


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


def check_minutes(d):
    t = (d / "會議紀錄.md").read_text(encoding="utf-8")
    need = ["## 出席", "## 決議", "## 待辦"]
    owners = [("王小明", "12/28"), ("李美玲", "1/5"), ("陳志豪", "1/10"), ("林雅婷", "12/31")]
    table_rows = [l for l in t.splitlines() if l.strip().startswith("|")]
    ok_owner = sum(any(n in r and dt in r for r in table_rows) for n, dt in owners)
    ok = all(h in t for h in need) and ok_owner == 4 and "65" in t
    return ok, f"段落 {sum(h in t for h in need)}/3，表格裡負責人＋期限 {ok_owner}/4，預算 65 萬 {'有' if '65' in t else '沒有'}"


def check_excel(d):
    import openpyxl
    p = d / "報表.xlsx"
    wb = openpyxl.load_workbook(p); wv = openpyxl.load_workbook(p, data_only=True)
    if "明細" not in wb.sheetnames or "彙總" not in wb.sheetnames:
        return False, f"工作表 {wb.sheetnames}"
    rows = [[c.value for c in r] for r in wb["彙總"].iter_rows()]
    found = {r[0]: r[1] for r in rows if r and r[0] in TOTALS}
    right = sum(found.get(k) == v or (isinstance(found.get(k), str) and found.get(k).startswith("=")) for k, v in TOTALS.items())
    formula = any(isinstance(c, str) and c.upper().startswith("=SUM") for r in rows for c in r)
    detail_n = wb["明細"].max_row - 1
    return right == 4 and formula and detail_n == 12, f"各區總額 {right}/4，=SUM 公式 {'有' if formula else '沒有'}，明細 {detail_n} 列"


def check_word(d):
    p = d / "報告.docx"
    t = subprocess.run(["textutil", "-convert", "txt", "-stdout", str(p)], capture_output=True, text=True).stdout
    nums = sum(str(v) in t for v in TOTALS.values())
    table = "<w:tbl>" in subprocess.run(["unzip", "-p", str(p), "word/document.xml"], capture_output=True, text=True).stdout
    return "第四季營運報告" in t and nums == 4 and table, f"標題 {'有' if '第四季營運報告' in t else '沒有'}，總額數字 {nums}/4，Word 表格 {'有' if table else '沒有'}"


def check_pdf(d):
    from pypdf import PdfReader
    p = d / "memo.pdf"
    r = PdfReader(str(p)); t = "".join(pg.extract_text() or "" for pg in r.pages)
    names = sum(n in t for n in ("王小明", "李美玲", "陳志豪", "林雅婷"))
    return len(r.pages) == 1 and names == 4, f"{len(r.pages)} 頁，可擷取的中文人名 {names}/4"


def check_web(d):
    t = (d / "answer.txt").read_text(encoding="utf-8")
    genus = "Pelecanus" in t; eight = bool(re.search(r"(?<!\d)8(?!\d)|八", t))
    return genus and eight, f"屬名 Pelecanus {'對' if genus else '錯'}，現存 8 種 {'對' if eight else '錯'}：{t.strip()[:80]}"


def check_contacts(d):
    rows = list(csv.DictReader(open(d / "contacts_clean.csv", encoding="utf-8")))
    phones = [r.get("phone", "") for r in rows]
    fmt = all(re.fullmatch(r"09\d{2}-\d{3}-\d{3}", p) for p in phones)
    lower = all(r.get("email", "") == r.get("email", "").lower() for r in rows)
    expect = {"0912-345-678", "0922-111-222", "0933-444-555", "0955-666-777"}
    return len(rows) == 4 and fmt and lower and set(phones) == expect, f"{len(rows)} 列（應 4），電話格式 {'對' if fmt else '錯'}，email 小寫 {'對' if lower else '錯'}，電話集合 {'對' if set(phones) == expect else '錯'}"


TASKS = {
    "minutes": ("文書：會議紀錄", lambda d: (d / "notes.txt").write_text(NOTES, encoding="utf-8"),
                "根據 notes.txt 寫一份正式的中文會議紀錄，存成 會議紀錄.md。要有「## 出席」「## 決議」「## 待辦事項」三個段落，待辦事項用 Markdown 表格列出事項、負責人（全名）、期限。", check_minutes),
    "excel": ("辦公：Excel 報表", lambda d: write_csv(d / "sales.csv", ["地區", "月份", "營收(萬)"], SALES),
              "用 sales.csv 做一個 Excel 檔 報表.xlsx：工作表「明細」放原始資料（含標題列），工作表「彙總」A 欄是地區、B 欄是該地區營收總額，最後一列 A 欄寫「合計」、B 欄要用 Excel 公式 =SUM(...) 算出來。", check_excel),
    "word": ("辦公：Word 報告", lambda d: write_csv(d / "sales.csv", ["地區", "月份", "營收(萬)"], SALES),
             "寫一份 Word 檔 報告.docx，標題「第四季營運報告」，一段摘要，加一個表格列出各地區（北區、中區、南區、東區）第四季營收總額，數字從 sales.csv 算。", check_word),
    "pdf": ("文書：PDF 備忘錄", lambda d: (d / "notes.txt").write_text(NOTES, encoding="utf-8"),
            "把 notes.txt 整理成一頁的 PDF 備忘錄 memo.pdf，中文要能正常顯示、也要能被複製出來（不要變成方框或圖片）。", check_pdf),
    "web": ("瀏覽器：讀網頁", lambda d: None,
            "打開 https://en.wikipedia.org/wiki/Pelican 讀這一頁，把鵜鶘的屬名（學名）和目前現存幾個物種，寫進 answer.txt。", check_web),
    "contacts": ("資料：通訊錄清理", lambda d: write_csv(d / "contacts.csv", ["name", "phone", "email"], CONTACTS),
                 "清理 contacts.csv：同一支電話只留一筆，電話統一成 09xx-xxx-xxx 格式（+886 開頭要轉成 0），email 全部小寫，輸出 contacts_clean.csv，欄位 name,phone,email。", check_contacts),
}

for key in sys.argv[1:] or TASKS:
    name, setup, prompt, check = TASKS[key]
    d = HERE / key
    subprocess.run(["rm", "-rf", str(d)]); d.mkdir()
    setup(d)
    t0 = time.time()
    try:
        p = subprocess.run([DSH, "--profile", "headless", "--permission-mode", "workspace-write", "--approval-policy", "never", prompt],
                           cwd=d, capture_output=True, text=True, timeout=1800)
        (d / "dsh.out").write_text(p.stdout + "\n--- stderr\n" + p.stderr[-4000:], encoding="utf-8")
        err = None
    except subprocess.TimeoutExpired:
        err = "timeout 30 min"
    dt = round(time.time() - t0)
    try:
        ok, why = check(d) if err is None else (False, err)
    except Exception as e:
        ok, why = False, f"檢查失敗：{type(e).__name__}: {e}"
    res = {"task": key, "name": name, "pass": ok, "seconds": dt, "detail": why}
    print(json.dumps(res, ensure_ascii=False), flush=True)
    with open(HERE / "results.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(res, ensure_ascii=False) + "\n")
