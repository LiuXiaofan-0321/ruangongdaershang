# -*- coding: utf-8 -*-
"""ws_shots_lab7.py - capture Lab 7 Wireshark loopback screenshots via PostMessageW."""
import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, r"C:\University Courses\计算机网络lab\_lab7_work")
import win_cap

u = ctypes.windll.user32
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_MOUSEMOVE = 0x0200
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
MK_LBUTTON = 0x0001

WS = r"C:\Program Files\Wireshark\Wireshark.exe"
CAP = r"C:\University Courses\计算机网络lab\_lab7_work\Lab7_Socket.pcapng"
EV = Path(r"C:\University Courses\计算机网络lab\_lab7_work\evidence")


def post_click(hwnd, cx, cy, double=False):
    lp = (int(cy) << 16) | (int(cx) & 0xFFFF)
    u.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lp)
    time.sleep(0.03)
    u.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp)
    time.sleep(0.03)
    u.PostMessageW(hwnd, WM_LBUTTONUP, 0, lp)
    if double:
        time.sleep(0.05)
        u.PostMessageW(hwnd, WM_LBUTTONDBLCLK, MK_LBUTTON, lp)
        time.sleep(0.03)
        u.PostMessageW(hwnd, WM_LBUTTONUP, 0, lp)
    time.sleep(0.4)


def open_ws(args, wait_title="Lab7_Socket"):
    p = subprocess.Popen([WS] + args)
    hwnd = None
    for _ in range(35):
        time.sleep(0.4)
        for w in win_cap.find_windows():
            if wait_title in w["title"]:
                hwnd = w["hwnd"]
                break
        if hwnd:
            break
    if not hwnd:
        p.terminate()
        raise RuntimeError(f"Window {wait_title} not found")
    time.sleep(1.8)
    u.ShowWindow(hwnd, 3)
    time.sleep(0.6)
    return p, hwnd


def main():
    # 1. Overview (unfiltered, Frame 1)
    p, hwnd = open_ws(["-r", CAP, "-g", "1"])
    print("05:", win_cap.capture_hwnd(hwnd, EV / "05_ws_overview.png", max_width=2000))
    # Also open I/O Graph via menu 统计(S) -> I
    wr = wintypes.RECT(); u.GetWindowRect(hwnd, ctypes.byref(wr))
    pt = wintypes.POINT(0, 0); u.ClientToScreen(hwnd, ctypes.byref(pt))
    dx, dy = pt.x - wr.left, pt.y - wr.top
    post_click(hwnd, 741 - dx, 62 - dy)
    time.sleep(0.5)
    u.PostMessageW(hwnd, WM_KEYDOWN, 0x49, 0)  # 'I'
    time.sleep(0.05)
    u.PostMessageW(hwnd, WM_KEYUP, 0x49, 0)
    time.sleep(1.0)
    io_wins = [w for w in win_cap.find_windows() if "I/O" in w["title"] or "图表" in w["title"]]
    if io_wins:
        ih = io_wins[0]["hwnd"]
        u.ShowWindow(ih, 3)
        time.sleep(0.7)
        print("10:", win_cap.capture_hwnd(ih, EV / "10_ws_io_graph.png", max_width=2000))
    p.terminate()
    time.sleep(0.7)

    # 2. Stream 0 (Test 2: short + Enterx2, Frame 1 SYN expanded)
    p, hwnd = open_ws(["-r", CAP, "-Y", "tcp.stream==0", "-g", "1"])
    post_click(hwnd, 280, 757, double=True)
    print("06:", win_cap.capture_hwnd(hwnd, EV / "06_ws_stream0_handshake.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    # 3. Stream 1 (Test 3: 25 KB pipe, show data frames only)
    p, hwnd = open_ws(["-r", CAP, "-Y", "tcp.stream==1 && tcp.len>0", "-g", "13"])
    post_click(hwnd, 280, 757, double=True)
    print("07:", win_cap.capture_hwnd(hwnd, EV / "07_ws_stream1_25k.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    # 4. Concurrent overlap (stream 2 & stream 3)
    p, hwnd = open_ws(["-r", CAP, "-Y", "tcp.stream==2 || tcp.stream==3", "-g", "109"])
    print("08:", win_cap.capture_hwnd(hwnd, EV / "08_ws_concurrent_overlap.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    # 5. Duplex stream 8 (port 7702, both directions)
    p, hwnd = open_ws(["-r", CAP, "-Y", "tcp.stream==8", "-g", "293"])
    post_click(hwnd, 280, 757, double=True)
    print("09:", win_cap.capture_hwnd(hwnd, EV / "09_ws_duplex_stream8.png", max_width=2000))
    p.terminate()


if __name__ == "__main__":
    main()
