# -*- coding: utf-8 -*-
"""ws_shots_lab6.py - fast batch capture of Lab 6 Wireshark screenshots via PostMessageW."""
import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, r"C:\University Courses\计算机网络lab\_lab6_work")
import win_cap

u = ctypes.windll.user32
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_MOUSEMOVE = 0x0200
WM_CHAR = 0x0102
MK_LBUTTON = 0x0001

WS = r"C:\Program Files\Wireshark\Wireshark.exe"
CAP = r"C:\University Courses\计算机网络lab\_lab6_work\Lab6_TCP.pcapng"
EV = Path(r"C:\University Courses\计算机网络lab\_lab6_work\evidence")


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


def post_text(hwnd, text):
    for ch in text:
        u.PostMessageW(hwnd, WM_CHAR, ord(ch), 0)
        time.sleep(0.03)


def open_ws(args, wait_title="Lab6_TCP"):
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
    # 1. Capture Options: WLAN + "tcp and host 3.136.61.53"
    p = subprocess.Popen([WS])
    mw = None
    for _ in range(35):
        time.sleep(0.5)
        wins = [w for w in win_cap.find_windows() if "Wireshark" in w["title"]]
        if wins:
            mw = wins[0]
            break
    if not mw:
        p.terminate()
        raise RuntimeError("Wireshark main window not found")
    time.sleep(3.5)
    u.ShowWindow(mw["hwnd"], 3)
    time.sleep(0.6)
    dlg = None
    for _ in range(5):
        post_click(mw["hwnd"], 165, 67)
        time.sleep(0.9)
        dlgs = [w for w in win_cap.find_windows() if "捕获选项" in w["title"] or "Capture Options" in w["title"]]
        if dlgs:
            dlg = dlgs[0]
            break
    if not dlg:
        p.terminate()
        raise RuntimeError("Capture Options dialog did not open")
    dh = dlg["hwnd"]
    wr = wintypes.RECT(); u.GetWindowRect(dh, ctypes.byref(wr))
    pt = wintypes.POINT(0, 0); u.ClientToScreen(dh, ctypes.byref(pt))
    dx, dy = pt.x - wr.left, pt.y - wr.top
    # Click WLAN (y_img=392), then filter box (x_img=650, y_img=855)
    post_click(dh, 260 - dx, 392 - dy)
    time.sleep(0.25)
    post_click(dh, 650 - dx, 855 - dy)
    time.sleep(0.25)
    post_text(dh, "tcp and host 3.136.61.53")
    time.sleep(0.3)
    print("03:", win_cap.capture_hwnd(dh, EV / "03_capture_options.png", max_width=2000))
    p.terminate()
    time.sleep(0.8)

    # 2. Overview (unfiltered, Frame 1)
    p, hwnd = open_ws(["-r", CAP, "-g", "1"])
    print("04:", win_cap.capture_hwnd(hwnd, EV / "04_trace_overview.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    # 3. Frame 691 (middle download segment): TCP block highlight (20 B) + TCP expanded fields
    p, hwnd = open_ws(["-r", CAP, "-g", "691"])
    # Row 3 = TCP (Frame=652, Eth=687, IPv4=722, TCP=757)
    post_click(hwnd, 280, 757, double=False)
    print("06:", win_cap.capture_hwnd(hwnd, EV / "06_tcp_bytes_highlight.png", max_width=2000))
    post_click(hwnd, 280, 757, double=True)
    print("05:", win_cap.capture_hwnd(hwnd, EV / "05_frame691_tcp_fields.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    # 4. SYN (Frame 1) & SYN-ACK (Frame 2) with TCP expanded + Options
    p, hwnd = open_ws(["-r", CAP, "-Y", "tcp.flags.syn==1", "-g", "1"])
    post_click(hwnd, 280, 757, double=True)
    # Also expand Options near bottom of TCP tree? Let's capture first and check if Options line needs expand
    print("07:", win_cap.capture_hwnd(hwnd, EV / "07_syn_options.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    p, hwnd = open_ws(["-r", CAP, "-Y", "tcp.flags.syn==1", "-g", "2"])
    post_click(hwnd, 280, 757, double=True)
    print("08:", win_cap.capture_hwnd(hwnd, EV / "08_synack_options.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    # 5. Teardown (Frames 1461-1463), Frame 1461 expanded
    p, hwnd = open_ws(["-r", CAP, "-g", "1461"])
    post_click(hwnd, 280, 757, double=True)
    print("09:", win_cap.capture_hwnd(hwnd, EV / "09_fin_teardown.png", max_width=2000))
    p.terminate()
    time.sleep(0.6)

    # 6. SACK & Retransmission (Frame 698 with 32 B TCP header + SACK blocks)
    p, hwnd = open_ws(["-r", CAP, "-Y", "tcp.analysis.flags||tcp.options.sack_le", "-g", "698"])
    post_click(hwnd, 280, 757, double=True)
    print("11:", win_cap.capture_hwnd(hwnd, EV / "11_sack_retrans.png", max_width=2000))
    p.terminate()


if __name__ == "__main__":
    main()
