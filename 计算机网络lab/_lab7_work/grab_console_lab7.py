# -*- coding: utf-8 -*-
"""grab_console_lab7.py - capture 4 crisp console screenshots of Lab 7 build & test logs."""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\University Courses\计算机网络lab\_lab7_work")
import win_cap

WORK = Path(r"C:\University Courses\计算机网络lab\_lab7_work")
EV = WORK / "evidence"
EV.mkdir(parents=True, exist_ok=True)

def capture_log(title, lines, out_png, cols=96, rows=28):
    txt_file = WORK / f"_tmp_{title}.txt"
    txt_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    bat = WORK / f"_tmp_{title}.bat"
    bat.write_text(
        f"@echo off\n"
        f"chcp 65001 >nul\n"
        f"title {title}\n"
        f"mode con cols={cols} lines={rows}\n"
        f"cls\n"
        f"type \"{txt_file}\"\n"
        f"echo.\n"
        f"echo ---- press any key to close ----\n"
        f"pause >nul\n",
        encoding="utf-8",
    )
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 5
    p = subprocess.Popen(
        ["conhost.exe", "cmd.exe", "/k", str(bat)],
        creationflags=0x10,
        startupinfo=si,
    )
    hwnd = None
    for _ in range(30):
        time.sleep(0.25)
        for w in win_cap.find_windows():
            if title in w["title"]:
                hwnd = w["hwnd"]
                break
        if hwnd:
            break
    time.sleep(0.8)
    if hwnd:
        res = win_cap.capture_hwnd(hwnd, EV / out_png, max_width=2000)
        print(out_png, res)
    else:
        print(out_png, "FAILED: window not found")
    p.terminate()
    time.sleep(0.3)
    txt_file.unlink(missing_ok=True)
    bat.unlink(missing_ok=True)

b_lines = (WORK / "01_build.log").read_text(encoding="utf-8", errors="replace").splitlines()
capture_log("Lab7_build", b_lines, "01_build_and_env.png", cols=102, rows=16)

e_lines = (WORK / "02_errors.log").read_text(encoding="utf-8", errors="replace").splitlines()
capture_log("Lab7_errors", e_lines, "02_error_handling.png", cols=102, rows=26)

s_lines = (WORK / "03_tests_summary.log").read_text(encoding="utf-8", errors="replace").splitlines()
# Split cleanly into Test 2-4 and Test 5-6
idx_t5 = next(i for i, l in enumerate(s_lines) if l.startswith("=== TEST 5:"))
capture_log("Lab7_tests_234", s_lines[:idx_t5], "03_tests_25k_concurrent.png", cols=102, rows=28)
capture_log("Lab7_tests_56", s_lines[idx_t5:], "04_duplex_and_localhost.png", cols=102, rows=24)
