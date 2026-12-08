# -*- coding: utf-8 -*-
"""grab_console_lab6.py - capture 01_ipconfig.png and 02_curl_download.png using conhost + PrintWindow."""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, r"C:\University Courses\计算机网络lab\_lab6_work")
import win_cap

EV = Path(r"C:\University Courses\计算机网络lab\_lab6_work\evidence")


def run_console_shot(title, cmd_lines, out_name, cols=104, lines=46, wait=4.0):
    d = Path(tempfile.mkdtemp(prefix="con6-"))
    bat = d / "run.bat"
    body = [
        "@echo off",
        f"mode con: cols={cols} lines={lines}",
        f"title {title}",
    ] + cmd_lines + [
        "echo.",
        "echo ---- press any key to close ----",
        "pause >nul",
    ]
    bat.write_text("\r\n".join(body) + "\r\n", encoding="gbk", errors="replace")
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 5
    p = subprocess.Popen(["conhost.exe", "cmd.exe", "/k", str(bat)], creationflags=0x10, startupinfo=si)
    time.sleep(wait)
    wins = [w for w in win_cap.find_windows() if title in w["title"] or "conhost" in w["title"].lower()]
    if not wins:
        p.terminate()
        raise RuntimeError(f"Window {title} not found; all={win_cap.find_windows()}")
    hwnd = wins[0]["hwnd"]
    res = win_cap.capture_hwnd(hwnd, EV / out_name, max_width=2000, maximize=False)
    print(out_name, res)
    win_cap.u.PostMessageW(hwnd, 0x0010, 0, 0)
    p.terminate()
    time.sleep(0.4)


if __name__ == "__main__":
    run_console_shot(
        "Lab6_ipconfig",
        [
            "echo $ ipconfig",
            "ipconfig",
            "echo $ route print 0.0.0.0",
            "route print 0.0.0.0 | findstr /C:\"0.0.0.0\"",
        ],
        "01_ipconfig.png", cols=102, lines=46, wait=3.5,
    )
    # Show exact curl command and its output log cleanly in a real console window
    run_console_shot(
        "Lab6_curl",
        [
            "type \"C:\\University Courses\\计算机网络lab\\_lab6_work\\curl_download.txt\"",
        ],
        "02_curl_download.png", cols=106, lines=24, wait=3.0,
    )
