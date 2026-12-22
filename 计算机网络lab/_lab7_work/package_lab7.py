# -*- coding: utf-8 -*-
"""package_lab7.py - bundle Lab7 deliverables (C source, Makefile, pcapng, evidence, scripts)."""
import shutil
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"C:\University Courses\计算机网络lab")
WORK = ROOT / "_lab7_work"
EV = WORK / "evidence"
SRC = WORK / "src"
OUT_ZIP = ROOT / "Lab7_实测数据与截图.zip"
ROOT_CAP = ROOT / "Lab7_Socket.pcapng"

# 1. Copy capture to workspace root
shutil.copy2(WORK / "Lab7_Socket.pcapng", ROOT_CAP)
print("Copied capture ->", ROOT_CAP)

# 2. Write concise README inside zip
readme_txt = (
    "Lab 7 Socket Programming 实验源码、实测抓包与截图证据包\n"
    "========================================================\n"
    "学号：10244602411  姓名：刘小凡  日期：2026-12-22\n\n"
    "目录说明：\n"
    "- src/server.c              : TCP 服务端（默认单工无交错原子输出 + 可选 -d 双工 poll() 模式）\n"
    "- src/client.c              : TCP 客户端（getaddrinfo + 双回车不发送控制序列 + EOF 透传 + -d 双工）\n"
    "- src/Makefile              : gcc -Wall -Wextra -Werror -O2 -std=c11 构建脚本\n"
    "- captures/Lab7_Socket.pcapng : Kali WSL2 环回口 lo 实测抓包（303 帧，9 条 TCP 流，零丢包）\n"
    "- evidence/01..10_*.png     : 10 张真实软件截图（4 张 WSL 编译/测试输出 + 6 张 Wireshark 界面与 I/O 图表）\n"
    "- evidence/fig_socket_*.png : 3 张原创架构、并发重叠/双工时序与 25 KB 分段对比图\n"
    "- logs/*.log & payload_25k.txt : 完整编译/异常/功能实测原始日志与 25,647 B SHA-256 校验样本\n"
    "- facts.json                : analyze.py 解析 pcapng 生成的全量统计数据\n"
    "- scripts/*.py & *.sh       : 测试编排、抓包解析、原创制图、报告生成与合规性校验脚本\n"
)
readme_path = WORK / "Lab7_实测数据与截图_说明.txt"
readme_path.write_text(readme_txt, encoding="utf-8")

keep_ev = sorted(
    [p for p in EV.glob("0[0-9]_*.png")]
    + [p for p in EV.glob("1[0-9]_*.png")]
    + [p for p in EV.glob("fig_socket_*.png")]
)

scripts = [
    WORK / "run_lab7_tests.sh",
    WORK / "analyze.py",
    WORK / "make_diagrams.py",
    WORK / "build_lab7.py",
    WORK / "check_lab7.py",
    WORK / "grab_console_lab7.py",
    WORK / "ws_shots_lab7.py",
    WORK / "win_cap.py",
]

with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    zf.write(readme_path, "Lab7_实测数据与截图_说明.txt")
    for fn in ("server.c", "client.c", "Makefile"):
        zf.write(SRC / fn, f"src/{fn}")
    zf.write(WORK / "Lab7_Socket.pcapng", "captures/Lab7_Socket.pcapng")
    zf.write(WORK / "facts.json", "facts.json")
    for lf in ("01_build.log", "02_errors.log", "03_tests_summary.log", "payload_25k.txt", "t4_received.txt"):
        zf.write(WORK / lf, f"logs/{lf}")
    for p in keep_ev:
        zf.write(p, f"evidence/{p.name}")
    for s in scripts:
        if s.exists():
            zf.write(s, f"scripts/{s.name}")

with zipfile.ZipFile(OUT_ZIP, "r") as zf:
    bad = zf.testzip()
    names = zf.namelist()
print(f"ZIP OK: {OUT_ZIP} ({OUT_ZIP.stat().st_size:,} bytes, entries={len(names)}, corrupt={bad})")
