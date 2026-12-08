# -*- coding: utf-8 -*-
"""package_lab6.py - bundle Lab6 evidence zip and copy pcapng to workspace root."""
import shutil
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"C:\University Courses\计算机网络lab")
WORK = ROOT / "_lab6_work"
EV = WORK / "evidence"
OUT_ZIP = ROOT / "Lab6_实测数据与截图.zip"
ROOT_CAP = ROOT / "Lab6_TCP.pcapng"

# 1. Copy capture to workspace root
shutil.copy2(WORK / "Lab6_TCP.pcapng", ROOT_CAP)
print("Copied capture ->", ROOT_CAP)

# 2. Write concise README inside zip
readme_txt = (
    "Lab 6 TCP 实验实测数据包与截图证据包\n"
    "========================================\n"
    "学号：10244602411  姓名：刘小凡  日期：2026-12-08\n\n"
    "目录说明：\n"
    "- captures/Lab6_TCP.pcapng : WLAN (172.31.106.6) 直连 nginx.org (3.136.61.53:80) 实测抓包（1,463 帧，单流 tcp.stream==0）\n"
    "- evidence/01..11_*.png     : 11 张真实命令行与 Wireshark 实操截图（含捕获配置、第 691 帧字节高亮、SYN/FIN 与 I/O 图表）\n"
    "- evidence/fig_tcp_*.png    : 3 张基于 facts.json 实测字节绘制的报文结构、握手/挥手时序与吞吐统计图\n"
    "- curl_download.txt         : curl 绑定 WLAN 接口下载 nginx-1.26.2.tar.gz 耗时与端口实测输出\n"
    "- facts.json                : analyze.py 解析 pcapng 原始字节及 RFC 793 校验和验算生成的全量事实数据\n"
    "- scripts/*.py              : 抓包解析、原创制图、Word 报告构建与合规性自动校验脚本\n"
)
readme_path = WORK / "Lab6_实测数据与截图_说明.txt"
readme_path.write_text(readme_txt, encoding="utf-8")

keep_ev = sorted(
    [p for p in EV.glob("0[0-9]_*.png")]
    + [p for p in EV.glob("1[0-9]_*.png")]
    + [p for p in EV.glob("fig_tcp_*.png")]
)

scripts = [
    WORK / "analyze.py",
    WORK / "make_diagrams.py",
    WORK / "build_lab6.py",
    WORK / "check_lab6.py",
    WORK / "grab_console_lab6.py",
    WORK / "ws_shots_lab6.py",
    WORK / "win_cap.py",
]

with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    zf.write(readme_path, "Lab6_实测数据与截图_说明.txt")
    zf.write(WORK / "Lab6_TCP.pcapng", "captures/Lab6_TCP.pcapng")
    zf.write(WORK / "facts.json", "facts.json")
    zf.write(WORK / "curl_download.txt", "curl_download.txt")
    for p in keep_ev:
        zf.write(p, f"evidence/{p.name}")
    for s in scripts:
        if s.exists():
            zf.write(s, f"scripts/{s.name}")

with zipfile.ZipFile(OUT_ZIP, "r") as zf:
    bad = zf.testzip()
    names = zf.namelist()
print(f"ZIP OK: {OUT_ZIP} ({OUT_ZIP.stat().st_size:,} bytes, entries={len(names)}, corrupt={bad})")
