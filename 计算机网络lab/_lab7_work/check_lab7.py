# -*- coding: utf-8 -*-
"""check_lab7.py - final compliance, typography, pairing, and coverage gate for Lab 7."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"C:\University Courses\计算机网络lab")
WORK = ROOT / "_lab7_work"
DOC = ROOT / "10244602411_刘小凡_Socket_Programming.docx"
TPL = WORK / "template.docx"
F = json.loads((WORK / "facts.json").read_text(encoding="utf-8"))

TPL_SHA = "100d6b4eb208559ef3a88bc0ea838a5e0945f056676604a9bd4beaf6c73ced7b"
got_sha = hashlib.sha256(TPL.read_bytes()).hexdigest()
print("=== template sha256 ===")
print("  match:", got_sha == TPL_SHA, got_sha)

d = Document(str(DOC))
t = Document(str(TPL))
ds, ts = d.sections[0], t.sections[0]

print("=== geometry ===")
keys = ("page_width", "page_height", "top_margin", "bottom_margin", "left_margin", "right_margin")
geo_ok = all(abs(getattr(ds, k).cm - getattr(ts, k).cm) < 0.001 for k in keys)
print("  identical:", geo_ok)

print("=== header / footer ===")
hf_ok = "PAGE" in ds.footer.paragraphs[0]._p.xml and "NUMPAGES" in ds.footer.paragraphs[0]._p.xml
print("  footer has PAGE/NUMPAGES:", hf_ok)

print("=== sections in order ===")
want = ["一、实验目的", "二、实验内容与实验步骤", "三、实验环境",
        "四、实验过程与分析", "五、必做题目与解答", "六、实验结果总结", "七、附录"]
kids = list(d.element.body.iterchildren())
heads, head_idx = [], []
for idx, el in enumerate(kids):
    if el.tag == qn("w:p"):
        s = Paragraph(el, d).text.strip()
        if s in want:
            heads.append(s)
            head_idx.append((s, idx))
print("  found :", heads)
print("  order ok:", heads == want)
non_empty_sections = all(
    ((head_idx[i + 1][1] if i + 1 < len(head_idx) else len(kids)) - idx) > 1
    for i, (_, idx) in enumerate(head_idx)
)
print("  all sections populated:", non_empty_sections)

print("=== metadata ===")
tb = d.tables[0]
m_txt = " | ".join(tb.rows[ri].cells[c].text.strip() for ri in range(3) for c in range(3))
meta_ok = all(tok in m_txt for tok in ("计算机网络", "2025 级", "Socket Programming", "Lab7", "刘小凡", "10244602411", "2026-12-22", "2学时"))
print("  meta ok:", meta_ok)

print("=== package preservation ===")
zt = set(zipfile.ZipFile(TPL).namelist())
zn = set(zipfile.ZipFile(DOC).namelist())
lost = sorted(zt - zn)
print("  template parts lost:", lost or "none")

print("=== tables & figures ===")
bad_tbl = sum(1 for el in kids if el.tag == qn("w:tbl") and (el.find(qn("w:tblGrid")) is None or not el.findall(qn("w:tr"))))
BLIP = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
img_paras, cap_paras = [], []
for i, el in enumerate(kids):
    if el.tag == qn("w:p"):
        has_img = bool(el.findall(".//" + BLIP))
        txt_p = Paragraph(el, d).text.strip()
        if has_img:
            img_paras.append(i)
            nxt_txt = Paragraph(kids[i + 1], d).text.strip() if i + 1 < len(kids) and kids[i + 1].tag == qn("w:p") else ""
            if not nxt_txt.startswith("图 "):
                print(f"  !! Image at body[{i}] not followed by caption: {nxt_txt[:40]}")
        if txt_p.startswith("图 ") and "  " in txt_p[:8]:
            cap_paras.append(txt_p[:24])
print(f"  tables={len(d.tables)} empty_shells={bad_tbl} images={len(img_paras)} captions={len(cap_paras)} paired={len(img_paras)==len(cap_paras)}")

print("=== coverage of Lab7 manual & facts ===")
txt = "\n".join(p.text for p in d.paragraphs)
for tb_ in d.tables:
    for row in tb_.rows:
        for c in row.cells:
            txt += "\n" + c.text

need = {
    "源码 server.c/client.c": "server.c" in txt and "client.c" in txt and "Makefile" in txt,
    "帧总数 303 & 流数 9": "303" in txt and "9 条" in txt,
    "MSS 65,495": "65,495" in txt,
    "25KB SHA-256 校验": "25,647" in txt and F["payload_25k"]["sha256"][:16] in txt,
    "5并发 7,520 B": "7,520" in txt and "1,504" in txt,
    "双工 -d 72B 双向": "72 B" in txt and "36 B" in txt and "39 B" in txt and "33 B" in txt,
    "端口占用 Address already in use": "Address already in use" in txt,
    "simplex-talk 缺陷修复": "simplex-talk" in txt and "fwrite" in txt and "socklen_t" in txt,
    "双回车不发送": "双回车" in txt and "SHOULD_NOT_BE_SENT" in txt,
    "无合成测试编号叙事": all(f"Test {i}" not in txt for i in range(1, 7)),
    "无残留占位/AI/反引号": all(b not in txt for b in ("TODO", "XXX", "`", "**", "AI 制作", "由 AI 生成", "AI 生成")),
}
for k, v in need.items():
    print(f"  {k:32s} {v}")

reds = [r.text[:40] for p in d.paragraphs for r in p.runs
        if r.font.color and r.font.color.type is not None and str(r.font.color.rgb) == "FF0000" and r.text.strip()]
print("  visible red runs:", reds or "none")

ok = (got_sha == TPL_SHA and geo_ok and hf_ok and heads == want and non_empty_sections
      and meta_ok and not lost and bad_tbl == 0 and len(img_paras) >= 13
      and len(d.tables) >= 5 and len(img_paras) == len(cap_paras)
      and all(need.values()) and not reds)
if not ok:
    raise SystemExit(1)
print("CHECK_LAB7_OK")
