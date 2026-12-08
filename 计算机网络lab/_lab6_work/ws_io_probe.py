# -*- coding: utf-8 -*-
import ctypes, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, r"C:\University Courses\计算机网络lab\_lab6_work")
import win_cap

u = ctypes.windll.user32
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
MK_LBUTTON = 0x0001

WS = r"C:\Program Files\Wireshark\Wireshark.exe"
CAP = r"C:\University Courses\计算机网络lab\_lab6_work\Lab6_TCP.pcapng"
EV = Path(r"C:\University Courses\计算机网络lab\_lab6_work\evidence")

def post_click(hwnd, cx, cy):
    lp = (int(cy) << 16) | (int(cx) & 0xFFFF)
    u.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lp)
    time.sleep(0.03)
    u.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp)
    time.sleep(0.03)
    u.PostMessageW(hwnd, WM_LBUTTONUP, 0, lp)
    time.sleep(0.4)

p = subprocess.Popen([WS, "-r", CAP, "-g", "1"])
hwnd = None
for _ in range(30):
    time.sleep(0.4)
    wins = [w for w in win_cap.find_windows() if "Lab6_TCP" in w["title"]]
    if wins:
        hwnd = wins[0]["hwnd"]
        break
time.sleep(2.0)
u.ShowWindow(hwnd, 3)
time.sleep(0.5)

# Try Alt+S -> I
u.PostMessageW(hwnd, WM_SYSKEYDOWN, 0x53, 0x20000001)
time.sleep(0.1)
u.PostMessageW(hwnd, WM_SYSKEYUP, 0x53, 0xE0000001)
time.sleep(0.5)
print("After Alt+S:", win_cap.find_windows())
u.PostMessageW(hwnd, WM_KEYDOWN, 0x49, 0)  # 'I'
time.sleep(0.05)
u.PostMessageW(hwnd, WM_KEYUP, 0x49, 0)
time.sleep(1.0)
wins = win_cap.find_windows()
print("After I:", wins)
io_wins = [w for w in wins if "I/O" in w["title"] or "IO" in w["title"] or "图表" in w["title"]]
if not io_wins:
    # Click menu bar 统计(S): x=741, y=58 (client offset: let's compute ClientToScreen)
    wr = wintypes.RECT(); u.GetWindowRect(hwnd, ctypes.byref(wr))
    pt = wintypes.POINT(0, 0); u.ClientToScreen(hwnd, ctypes.byref(pt))
    dx, dy = pt.x - wr.left, pt.y - wr.top
    print(f"Main win dx={dx}, dy={dy}")
    post_click(hwnd, 741 - dx, 62 - dy)
    time.sleep(0.5)
    print("After click S:", win_cap.find_windows())
    u.PostMessageW(hwnd, WM_KEYDOWN, 0x49, 0)
    time.sleep(0.05)
    u.PostMessageW(hwnd, WM_KEYUP, 0x49, 0)
    time.sleep(1.0)
    wins = win_cap.find_windows()
    print("After click S + I:", wins)
    io_wins = [w for w in wins if "I/O" in w["title"] or "IO" in w["title"] or "图表" in w["title"]]

if io_wins:
    ih = io_wins[0]["hwnd"]
    u.ShowWindow(ih, 3)
    time.sleep(0.8)
    print("10_io:", win_cap.capture_hwnd(ih, EV / "10_io_graph.png", max_width=2000))
p.terminate()
