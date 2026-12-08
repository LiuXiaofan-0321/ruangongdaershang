# -*- coding: utf-8 -*-
"""check_lab6.py - final compliance, typography, pairing, and coverage gate for Lab 6."""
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
WORK = ROOT / "_lab6_work"
DOC = ROOT / "10244602411_刘小凡_TCP.docx"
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
heads = []
head_idx = []
for idx, el in enumerate(kids):
    if el.tag == qn("w:p"):
        s = Paragraph(el, d).text.strip()
        if s in want:
            heads.append(s)
            head_idx.append((s, idx))
print("  found :", heads)
print("  order ok:", heads == want)
non_empty_sections = True
for i, (s, idx) in enumerate(head_idx):
    nxt = head_idx[i + 1][1] if i + 1 < len(head_idx) else len(kids)
    if nxt - idx <= 1:
        print(f"  !! EMPTY SECTION: {s}")
        non_empty_sections = False
print("  all sections populated:", non_empty_sections)

print("=== metadata ===")
tb = d.tables[0]
m_txt = " | ".join(tb.rows[ri].cells[c].text.strip() for ri in range(3) for c in range(3))
meta_ok = all(tok in m_txt for tok in ("计算机网络", "2025 级", "TCP", "Lab6", "刘小凡", "10244602411", "2026-12-08", "2学时"))
print("  meta ok:", meta_ok)

print("=== package preservation ===")
zt = set(zipfile.ZipFile(TPL).namelist())
zn = set(zipfile.ZipFile(DOC).namelist())
lost = sorted(zt - zn)
print("  template parts lost:", lost or "none")

print("=== tables & figures ===")
bad_tbl = sum(1 for el in kids if el.tag == qn("w:tbl") and (el.find(qn("w:tblGrid")) is None or not el.findall(qn("w:tr"))))
BLIP = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
VML = "{urn:schemas-microsoft-com:vml}imagedata"
img_paras, cap_paras = [], []
for i, el in enumerate(kids):
    if el.tag == qn("w:p"):
        has_img = bool(el.findall(".//" + BLIP) or el.findall(".//" + VML))
        txt_p = Paragraph(el, d).text.strip()
        if has_img:
            img_paras.append(i)
            nxt_txt = Paragraph(kids[i + 1], d).text.strip() if i + 1 < len(kids) and kids[i + 1].tag == qn("w:p") else ""
            if not nxt_txt.startswith("图 "):
                print(f"  !! Image at body[{i}] not followed by caption: {nxt_txt[:40]}")
        if txt_p.startswith("图 "):
            cap_paras.append(txt_p[:24])
print(f"  tables={len(d.tables)} empty_shells={bad_tbl} images={len(img_paras)} captions={len(cap_paras)} paired={len(img_paras)==len(cap_paras)}")

print("=== coverage of Lab6 manual & facts ===")
txt = "\n".join(p.text for p in d.paragraphs)
for tb_ in d.tables:
    for row in tb_.rows:
        for c in row.cells:
            txt += "\n" + c.text

need = {
    "Turn-in ① 结构图": "对应 Turn-in ①" in txt and "图 5-1" in txt,
    "Turn-in ② 时序与Options": "对应 Turn-in ②" in txt and "图 5-2" in txt and "NOP" in txt,
    "Turn-in ③ 速率与ACK": "对应 Turn-in ③" in txt and "图 5-3" in txt,
    "帧总数 1463": str(F["frame_count"]) in txt,
    "主机/服务器 IP": (F["host"]["wlan_ip"] in txt and F["remote"]["ip"] in txt),
    "握手 RTT 316.832": str(F["handshake"]["rtt_ms"]) in txt,
    "挥手 RTT 396.951": str(F["teardown"]["rtt_ms"]) in txt,
    "第691帧 1386B / 96.25%": str(F["typical_segment"]["tcp_payload_len"]) in txt and str(F["typical_segment"]["content_pct_wire"]) in txt,
    "下载均速 67.54 / 777.5": str(F["transfer"]["dl_pkt_rate_overall"]) in txt and str(F["transfer"]["dl_kbps_overall"]) in txt,
    "上行ACK 41.92 / 23.8": str(F["transfer"]["ul_ack_pkt_rate_overall"]) in txt and str(F["transfer"]["ul_ack_kbps_overall"]) in txt,
    "Ack = Seq + L 验证": str(F["transfer"]["seq_ack_example"]["client_ack"]) in txt,
    "异常统计 (14/444/29)": "14 次" in txt and "444 次" in txt and "29 次" in txt,
    "校验和 0x42ac & 0xe9f1": "0x42ac" in txt and "0xe9f1" in txt,
    "无残留占位/AI/反引号": all(b not in txt for b in ("TODO", "XXX", "`", "**", "AI 制作", "由 AI 生成", "AI 生成")),
}
for k, v in need.items():
    print(f"  {k:28s} {v}")

reds = [r.text[:40] for p in d.paragraphs for r in p.runs
        if r.font.color and r.font.color.type is not None and str(r.font.color.rgb) == "FF0000" and r.text.strip()]
print("  visible red runs:", reds or "none")

ok = (got_sha == TPL_SHA and geo_ok and hf_ok and heads == want and non_empty_sections
      and meta_ok and not lost and bad_tbl == 0 and len(img_paras) >= 13
      and len(d.tables) >= 5 and len(img_paras) == len(cap_paras)
      and all(need.values()) and not reds)
if not ok:
    raise SystemExit(1)
print("CHECK_LAB6_OK")
