# -*- coding: utf-8 -*-
"""make_diagrams.py (Lab6) - draw the three original analytical diagrams from facts.json.

1. fig_tcp_segment_structure.png   : Turn-in ① (Step 3) TCP segment + 20 B header layout
2. fig_tcp_handshake_teardown.png  : Turn-in ② (Step 4) 3-way handshake + GET & FIN teardown
3. fig_tcp_throughput_analysis.png : Turn-in ③ (Step 5) download/ACK rate curve & content ratio
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"C:\University Courses\计算机网络lab")
WORK = ROOT / "_lab6_work"
EV = WORK / "evidence"
F = json.loads((WORK / "facts.json").read_text(encoding="utf-8"))

INK = (30, 38, 48)
GREY = (102, 112, 124)
RULE = (172, 184, 198)
BG_HEAD = (232, 238, 245)
ETH_BG = (235, 238, 242)
IP_BG = (224, 236, 250)
TCP_BG = (254, 238, 212)
PAY_BG = (226, 244, 231)
ACCENT_BLUE = (44, 92, 158)
ACCENT_AMBER = (178, 102, 24)
ACCENT_GREEN = (38, 118, 68)
ACCENT_RED = (188, 56, 56)


def font(size, bold=False):
    paths = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"]
        if bold else
        [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc"]
    )
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def text(d, xy, s, size=18, bold=False, fill=INK, anchor="la"):
    d.text(xy, s, font=font(size, bold), fill=fill, anchor=anchor)


def span(d, x0, x1, y, label, col=INK, size=16):
    d.line((x0, y, x1, y), fill=col, width=3)
    d.line((x0, y - 8, x0, y + 8), fill=col, width=3)
    d.line((x1, y - 8, x1, y + 8), fill=col, width=3)
    text(d, ((x0 + x1) // 2, y + 10), label, size=size, bold=True, fill=col, anchor="ma")


# --------------------------------------------------------------------------
def fig_tcp_segment_structure():
    W, H = 1760, 1140
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    f691 = F["key_frames"][str(F["middle_segment_frame"])]["b"]
    f1 = F["key_frames"][str(F["handshake"]["syn_frame"])]["b"]

    text(d, (W // 2, 34),
         f"TCP 报文段结构与封装层次（依据 Lab6_TCP.pcapng 第 {F['middle_segment_frame']} 帧实测绘制，非软件截图）",
         size=28, bold=True, anchor="ma")
    text(d, (W // 2, 76),
         "上栏展示帧内四层边界（有效载荷按省略比例绘制）；中栏将 20 B TCP 首部按字节等比展开（共用字节字段合并）；下表对比数据段与 SYN 段",
         size=16, fill=GREY, anchor="ma")

    # ---- Top bar: 4 layers ----
    LEFT = 90
    TOP = 140
    BH = 74
    # Visual widths summing to 1580 px
    segs = [
        (180, "Ethernet II 首部\n14 B (0–13)", ETH_BG, INK),
        (260, f"IPv4 首部 (Proto={f691['ip_proto']})\n20 B (14–33)", IP_BG, ACCENT_BLUE),
        (280, f"TCP 首部（无选项）\n{f691['tcp_hdr_len']} B (34–53)", TCP_BG, ACCENT_AMBER),
        (860, f"TCP 有效载荷（HTTP 响应体延续段）\n{f691['tcp_payload_len']} B (54–1439，占整帧 {F['typical_segment']['content_pct_wire']}%)", PAY_BG, ACCENT_GREEN),
    ]
    cx = LEFT
    coords = []
    for w, lbl, bg, col in segs:
        d.rectangle((cx, TOP, cx + w, TOP + BH), fill=bg, outline=RULE, width=2)
        lines = lbl.split("\n")
        text(d, (cx + w // 2, TOP + 24), lines[0], size=16, bold=True, fill=col, anchor="mm")
        text(d, (cx + w // 2, TOP + 52), lines[1], size=15, fill=col, anchor="mm")
        coords.append((cx, cx + w))
        cx += w

    span(d, coords[2][0], coords[3][1], TOP + BH + 18,
         f"TCP 段总长 = {f691['tcp_hdr_len']} + {f691['tcp_payload_len']} = {f691['tcp_hdr_len'] + f691['tcp_payload_len']} B",
         col=ACCENT_AMBER, size=16)
    span(d, coords[1][0], coords[3][1], TOP + BH + 64,
         f"IP Total Length = {f691['ip_total_len']} B（IP 20 B + TCP 段 {f691['ip_total_len'] - 20} B）",
         col=ACCENT_BLUE, size=16)
    span(d, coords[0][0], coords[3][1], TOP + BH + 110,
         f"Ethernet II 帧长 = {f691['frame_len']} B（包含 14 B 以太网首部 + 20 B IP 首部 + 20 B TCP 首部 + 1386 B 载荷）",
         col=INK, size=16)

    # ---- Middle bar: Zoomed 20 B TCP Header (proportional 78 px per byte -> 1560 px) ----
    Z_TOP = 438
    Z_H = 98
    SCALE = 78
    Z_LEFT = (W - 20 * SCALE) // 2
    text(d, (Z_LEFT, Z_TOP - 32), "▼ TCP 固定首部 20 字节等比展开（第 691 帧无 Options；共享字节的 首部长度+保留+Flags 合并为一格）",
         size=17, bold=True, fill=ACCENT_AMBER, anchor="lb")

    for b in (0, 2, 4, 8, 12, 14, 16, 18, 20):
        xx = Z_LEFT + b * SCALE
        d.line((xx, Z_TOP - 8, xx, Z_TOP), fill=GREY, width=2)
        text(d, (xx, Z_TOP - 10), str(b), size=14, fill=GREY, anchor="md")

    tcp_fields = [
        (0, 2, "源端口\nSrc Port", f"{f691['tcp_src_port']} (HTTP)"),
        (2, 2, "目的端口\nDst Port", f"{f691['tcp_dst_port']}"),
        (4, 4, "序号 Sequence Number", f"rel {F['key_frames'][str(F['middle_segment_frame'])]['seq_rel']}"),
        (8, 4, "确认号 Ack Number", f"rel {F['key_frames'][str(F['middle_segment_frame'])]['ack_rel']}"),
        (12, 2, "首部长度\n+Flags", f"{f691['flags_hex']}"),
        (14, 2, "窗口\nWindow", f"{f691['window_raw']}"),
        (16, 2, "校验和\nChecksum", f"{f691['checksum']}"),
        (18, 2, "紧急指针\nUrg Ptr", f"{f691['urgent_ptr']}"),
    ]
    for off, ln, nm, val in tcp_fields:
        x0 = Z_LEFT + off * SCALE
        x1 = x0 + ln * SCALE
        bg = (252, 224, 212) if off == 12 else TCP_BG
        d.rectangle((x0, Z_TOP, x1, Z_TOP + Z_H), fill=bg, outline=ACCENT_AMBER, width=2)
        lines = nm.split("\n")
        if len(lines) == 1:
            text(d, ((x0 + x1) // 2, Z_TOP + 24), lines[0], size=15, bold=True, anchor="mm")
            text(d, ((x0 + x1) // 2, Z_TOP + 54), f"偏移 {off}–{off+ln-1} ({ln} B)", size=13, fill=GREY, anchor="mm")
            text(d, ((x0 + x1) // 2, Z_TOP + 80), val, size=14, bold=True, fill=ACCENT_AMBER, anchor="mm")
        else:
            text(d, ((x0 + x1) // 2, Z_TOP + 18), lines[0], size=14, bold=True, anchor="mm")
            text(d, ((x0 + x1) // 2, Z_TOP + 38), lines[1], size=13, bold=True, anchor="mm")
            text(d, ((x0 + x1) // 2, Z_TOP + 60), f"{off}–{off+ln-1} ({ln}B)", size=12, fill=GREY, anchor="mm")
            text(d, ((x0 + x1) // 2, Z_TOP + 82), val, size=13, bold=True, fill=ACCENT_AMBER, anchor="mm")

    # ---- Bottom comparison table ----
    TY = 576
    TW = 20 * SCALE
    cols = [310, 170, 145, 465, TW - 310 - 170 - 145 - 465]
    xs = [Z_LEFT]
    for c in cols[:-1]:
        xs.append(xs[-1] + c)

    heads = ["TCP 字段", "首部偏移", "长度", "第 691 帧（中间数据段，20 B 首部）", "第 1 帧（SYN 握手段，32 B 首部）"]
    HH = 42
    d.rectangle((Z_LEFT, TY, Z_LEFT + TW, TY + HH), fill=BG_HEAD, outline=RULE, width=2)
    for i, h in enumerate(heads):
        text(d, (xs[i] + cols[i] // 2, TY + HH // 2), h, size=16, bold=True, anchor="mm")

    rows = [
        ("Source Port", "0–1", "2 B", f"{f691['tcp_src_port']} (HTTP 服务端口)", f"{f1['tcp_src_port']} (本机临时端口)"),
        ("Destination Port", "2–3", "2 B", f"{f691['tcp_dst_port']}", f"{f1['tcp_dst_port']} (HTTP 服务端口)"),
        ("Sequence Number", "4–7", "4 B", f"相对 {F['key_frames'][str(F['middle_segment_frame'])]['seq_rel']} (原始 {f691['seq_raw']})", f"相对 0 (原始 {f1['seq_raw']})"),
        ("Acknowledgment Number", "8–11", "4 B", f"相对 {F['key_frames'][str(F['middle_segment_frame'])]['ack_rel']} (原始 {f691['ack_raw']})", "0 (SYN 未置 ACK 标志位)"),
        ("Header Length + Flags", "12–13", "2 B", f"首部 20 B (5×4), 标志 {f691['flags_hex']} (ACK)", f"首部 32 B (8×4), 标志 {f1['flags_hex']} (SYN)"),
        ("Window", "14–15", "2 B", f"{f691['window_raw']} (缩放后 {F['key_frames'][str(F['middle_segment_frame'])]['window_scaled']})", f"{f1['window_raw']} (未缩放)"),
        ("Checksum", "16–17", "2 B", f"{f691['checksum']} (RFC 793 验算通过)", f"{f1['checksum']} (RFC 793 验算通过)"),
        ("Urgent Pointer", "18–19", "2 B", f"{f691['urgent_ptr']}", f"{f1['urgent_ptr']}"),
        ("Options (可选字段)", "20 起", "0 / 12 B", "无选项（0 B）", "12 B：MSS=1460, WS=256, SACK_PERM"),
        ("TCP Payload (应用载荷)", "首部后", "可变", f"{f691['tcp_payload_len']} B (HTTP 文件数据)", "0 B (仅控制报文)"),
    ]
    RH = 43
    for ri, r in enumerate(rows):
        y = TY + HH + ri * RH
        bg = (247, 249, 252) if ri % 2 == 1 else "white"
        d.rectangle((Z_LEFT, y, Z_LEFT + TW, y + RH), fill=bg, outline=RULE, width=1)
        for ci, val in enumerate(r):
            d.rectangle((xs[ci], y, xs[ci] + cols[ci], y + RH), outline=RULE, width=1)
            if ci in (1, 2):
                text(d, (xs[ci] + cols[ci] // 2, y + RH // 2), val, size=15, anchor="mm")
            else:
                text(d, (xs[ci] + 12, y + RH // 2), val, size=15, bold=(ci == 0), anchor="lm")

    text(d, (Z_LEFT, TY + HH + len(rows) * RH + 22),
         "注：按手册 Step 3 要求，共享字节的首部长度（4 bit）与保留/标志位（12 bit）合并为 2 B；Options 仅在握手/SACK 等报文出现，常规数据段为 20 B。",
         size=15, fill=GREY, anchor="la")

    out = EV / "fig_tcp_segment_structure.png"
    im.save(out)
    print("wrote", out, im.size)


# --------------------------------------------------------------------------
def fig_tcp_handshake_teardown():
    W, H = 1760, 1020
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    kf = F["key_frames"]
    hs = F["handshake"]
    td = F["teardown"]

    text(d, (W // 2, 34),
         "TCP 连接建立（三次握手 + HTTP GET）与断开（FIN 挥手）时序图（非软件截图）",
         size=28, bold=True, anchor="ma")
    text(d, (W // 2, 76),
         f"依据 Lab6_TCP.pcapng 第 1–4 帧及第 {td['frames'][0]}–{td['frames'][-1]} 帧实测时间戳与序号绘制；"
         f"握手 RTT = {hs['rtt_ms']} ms，挥手时延 = {td['rtt_ms']} ms",
         size=16, fill=GREY, anchor="ma")

    def draw_panel(px0, px1, title, subtitle, events, rtt_pair=None, rtt_label=""):
        d.rounded_rectangle((px0, 126, px1, 920), radius=12, fill=(250, 251, 253), outline=RULE, width=2)
        text(d, ((px0 + px1) // 2, 154), title, size=21, bold=True, fill=ACCENT_BLUE, anchor="ma")
        text(d, ((px0 + px1) // 2, 186), subtitle, size=15, fill=GREY, anchor="ma")

        lx = px0 + 145
        rx = px1 - 145
        # Host boxes
        for cx, htitle, hsub, col in (
            (lx, "本机 (Client)", f"{F['host']['wlan_ip']}:{F['host']['local_port']}", ACCENT_BLUE),
            (rx, "服务器 (nginx.org)", f"{F['remote']['ip']}:{F['remote']['port']}", ACCENT_GREEN),
        ):
            d.rounded_rectangle((cx - 115, 224, cx + 115, 286), radius=8, fill=BG_HEAD, outline=col, width=2)
            text(d, (cx, 244), htitle, size=16, bold=True, fill=col, anchor="mm")
            text(d, (cx, 269), hsub, size=14, fill=INK, anchor="mm")
            d.line((cx, 286, cx, 880), fill=(195, 204, 216), width=3)

        ys = []
        for idx, ev in enumerate(events):
            y_src = 348 + idx * 135
            y_dst = y_src + (24 if ev["slant"] else 12)
            ys.append((y_src, y_dst))
            x_a, x_b = (lx, rx) if ev["dir"] == "c2s" else (rx, lx)
            col = ACCENT_BLUE if ev["dir"] == "c2s" else ACCENT_GREEN
            if ev.get("is_get"):
                col = ACCENT_AMBER
            d.line((x_a, y_src, x_b, y_dst), fill=col, width=4)
            # Arrowhead
            if ev["dir"] == "c2s":
                d.polygon([(x_b, y_dst), (x_b - 18, y_dst - 9), (x_b - 18, y_dst + 9)], fill=col)
            else:
                d.polygon([(x_b, y_dst), (x_b + 18, y_dst - 9), (x_b + 18, y_dst + 9)], fill=col)

            # Timestamp next to client side
            t_y = y_src if ev["dir"] == "c2s" else y_dst
            text(d, (lx - 12, t_y), ev["t_label"], size=14, bold=True, fill=INK, anchor="rm")

            # Labels cleanly separated above and below arrow line
            mx = (lx + rx) // 2
            my = (y_src + y_dst) // 2
            text(d, (mx, my - 42), ev["title"], size=16, bold=True, fill=col, anchor="mm")
            text(d, (mx, my - 20), ev["seq_line"], size=14, fill=INK, anchor="mm")
            if ev.get("extra"):
                text(d, (mx, my + 26), ev["extra"], size=13, fill=GREY, anchor="mm")

        if rtt_pair:
            i0, i1 = rtt_pair
            y0 = ys[i0][0]
            y1 = ys[i1][1]
            bx = lx - 102
            d.line((bx, y0, bx, y1), fill=ACCENT_RED, width=3)
            d.line((bx, y0, bx + 12, y0), fill=ACCENT_RED, width=3)
            d.line((bx, y1, bx + 12, y1), fill=ACCENT_RED, width=3)
            # Small RTT badge
            text(d, (bx + 8, (y0 + y1) // 2), rtt_label, size=14, bold=True, fill=ACCENT_RED, anchor="lm")

    f1, f2, f3, f4 = kf["1"], kf["2"], kf["3"], kf["4"]
    hs_events = [
        {
            "dir": "c2s", "slant": True,
            "t_label": f"{f1['time_ms']:.3f} ms",
            "title": "① 第 1 帧 [SYN]（发起连接）",
            "seq_line": f"Seq = {f1['seq_rel']}（无 Ack 号，ACK=0）",
            "extra": "Options: MSS=1460, WS=8(×256), SACK_PERM",
        },
        {
            "dir": "s2c", "slant": True,
            "t_label": f"{f2['time_ms']:.3f} ms",
            "title": "② 第 2 帧 [SYN, ACK]（同意建连）",
            "seq_line": f"Seq = {f2['seq_rel']}, Ack = {f2['ack_rel']}",
            "extra": "Options: MSS=1386, SACK_PERM, WS=0(×1)",
        },
        {
            "dir": "c2s", "slant": False,
            "t_label": f"{f3['time_ms']:.3f} ms",
            "title": "③ 第 3 帧 [ACK]（握手确认）",
            "seq_line": f"Seq = {f3['seq_rel']}, Ack = {f3['ack_rel']}",
            "extra": "客户端已于本机完成建连（0.145 ms 发出）",
        },
        {
            "dir": "c2s", "slant": True, "is_get": True,
            "t_label": f"{f4['time_ms']:.3f} ms",
            "title": "④ 第 4 帧 [PSH, ACK] HTTP GET",
            "seq_line": f"Seq = {f4['seq_rel']}, Ack = {f4['ack_rel']}, Len = {f4['b']['tcp_payload_len']} B",
            "extra": "GET /download/nginx-1.26.2.tar.gz HTTP/1.1",
        },
    ]

    t1461, t1462, t1463 = kf["1461"], kf["1462"], kf["1463"]
    td_events = [
        {
            "dir": "c2s", "slant": True,
            "t_label": f"{t1461['time_ms']:.1f} ms",
            "title": "① 第 1461 帧 [FIN, ACK]（主动关闭发送）",
            "seq_line": f"Seq = {t1461['seq_rel']}, Ack = {t1461['ack_rel']}",
            "extra": "客户端收齐 1,245,118 B 后发起关闭（Δt = 0.000 ms）",
        },
        {
            "dir": "s2c", "slant": True,
            "t_label": f"{t1462['time_ms']:.1f} ms",
            "title": "② 第 1462 帧 [FIN, ACK]（捎带确认并关闭）",
            "seq_line": f"Seq = {t1462['seq_rel']}, Ack = {t1462['ack_rel']}",
            "extra": f"同时确认客户端 FIN 并发送服务端 FIN（Δt = {td['rtt_ms']} ms）",
        },
        {
            "dir": "c2s", "slant": False,
            "t_label": f"{t1463['time_ms']:.1f} ms",
            "title": "③ 第 1463 帧 [ACK]（最终确认）",
            "seq_line": f"Seq = {t1463['seq_rel']}, Ack = {t1463['ack_rel']}",
            "extra": "服务端 FIN 占 1 字节序号，连接彻底释放",
        },
    ]

    draw_panel(60, 860, "（左）三次握手与首个 HTTP GET 请求", "第 1–4 帧（t=0.000–317.916 ms）",
               hs_events, rtt_pair=(0, 1), rtt_label=f"RTT\n{hs['rtt_ms']} ms")
    draw_panel(900, 1700, "（右）FIN 连接断开过程（捎带确认三段式）", f"第 1461–1463 帧（t={t1461['time_s']:.3f}–{t1463['time_s']:.3f} s）",
               td_events, rtt_pair=(0, 1), rtt_label=f"RTT\n{td['rtt_ms']} ms")

    text(d, (60, 945),
         "说明：1）SYN 段因未置 ACK 标志，故图上不标 Ack 号；2）客户端发出的 FIN（1461）与服务端回送的 FIN+ACK（1462）合并捎带，"
         "呈现标准 3 报文断开。",
         size=15, fill=GREY)

    out = EV / "fig_tcp_handshake_teardown.png"
    im.save(out)
    print("wrote", out, im.size)


# --------------------------------------------------------------------------
def fig_tcp_throughput_analysis():
    W, H = 1760, 940
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    tr = F["transfer"]
    typ = F["typical_segment"]
    ev = F["events"]
    bins = F["io_bins_05s"]

    text(d, (W // 2, 34),
         "TCP 数据传输速率曲线、内容占比与上行 ACK 开销（依据 facts.json 绘制，非软件截图）",
         size=28, bold=True, anchor="ma")
    text(d, (W // 2, 76),
         f"全传输期（{tr['t_start_s']}–{tr['t_end_s']} s）下载均速 {tr['dl_kbps_overall']} kbps ({tr['dl_pkt_rate_overall']} pkt/s)，"
         f"稳态期（1.0–8.0 s）均速 {tr['steady_dl_kbps']} kbps ({tr['steady_dl_pkt_rate']} pkt/s)",
         size=16, fill=GREY, anchor="ma")

    # ---- Left panel: 0.5 s binned throughput curve ----
    LX, LY, LW, LH = 60, 126, 980, 740
    d.rounded_rectangle((LX, LY, LX + LW, LY + LH), radius=12, fill=(250, 251, 253), outline=RULE, width=2)
    text(d, (LX + 28, LY + 22), "一、下载（srcport=80）与上行 ACK（dstport=80）速率曲线（0.5 s 分箱）",
         size=20, bold=True, fill=ACCENT_BLUE)

    cx0, cx1 = LX + 95, LX + LW - 40
    cy0, cy1 = LY + 95, LY + LH - 85
    max_t = 14.5
    max_y = max(b["dl_kbps"] for b in bins) * 1.12

    # Shaded steady window 1.0 - 8.0 s
    sx0 = cx0 + int((1.0 / max_t) * (cx1 - cx0))
    sx1 = cx0 + int((8.0 / max_t) * (cx1 - cx0))
    d.rectangle((sx0, cy0, sx1, cy1), fill=(234, 243, 253))
    text(d, ((sx0 + sx1) // 2, cy0 + 16), f"稳态活跃窗口 (1.0–8.0 s)：{tr['steady_dl_kbps']} kbps",
         size=15, bold=True, fill=ACCENT_BLUE, anchor="ma")

    # Grid & axes
    for v in range(0, int(max_y) + 1, 500):
        yy = cy1 - int((v / max_y) * (cy1 - cy0))
        d.line((cx0, yy, cx1, yy), fill=(224, 230, 238), width=1)
        text(d, (cx0 - 10, yy), f"{v}", size=14, fill=GREY, anchor="rm")
    text(d, (cx0 - 10, cy0 - 20), "kbps", size=14, bold=True, fill=GREY, anchor="rm")

    for t in range(0, 15, 2):
        xx = cx0 + int((t / max_t) * (cx1 - cx0))
        d.line((xx, cy1, xx, cy1 + 6), fill=INK, width=2)
        text(d, (xx, cy1 + 12), f"{t}s", size=14, fill=GREY, anchor="ma")

    d.line((cx0, cy0, cx0, cy1), fill=INK, width=2)
    d.line((cx0, cy1, cx1, cy1), fill=INK, width=2)

    # Plot curves
    dl_pts = []
    ul_pts = []
    for b in bins:
        xx = cx0 + int((b["t"] / max_t) * (cx1 - cx0))
        yd = cy1 - int((b["dl_kbps"] / max_y) * (cy1 - cy0))
        yu = cy1 - int((b["ul_kbps"] / max_y) * (cy1 - cy0))
        dl_pts.append((xx, yd))
        ul_pts.append((xx, yu))
    d.line(dl_pts, fill=ACCENT_BLUE, width=4)
    for pt in dl_pts:
        d.ellipse((pt[0] - 4, pt[1] - 4, pt[0] + 4, pt[1] + 4), fill=ACCENT_BLUE)
    d.line(ul_pts, fill=ACCENT_AMBER, width=3)

    # Legend
    d.line((cx1 - 310, cy0 + 24, cx1 - 265, cy0 + 24), fill=ACCENT_BLUE, width=4)
    text(d, (cx1 - 255, cy0 + 24), "下行下载速率 (srcport==80)", size=15, bold=True, fill=ACCENT_BLUE, anchor="lm")
    d.line((cx1 - 310, cy0 + 52, cx1 - 265, cy0 + 52), fill=ACCENT_AMBER, width=3)
    text(d, (cx1 - 255, cy0 + 52), f"上行 ACK 速率 ({tr['ul_ack_kbps_overall']} kbps)", size=15, bold=True, fill=ACCENT_AMBER, anchor="lm")

    # ---- Right panel: Content breakdown & flow summary ----
    RX, RY, RW, RH = 1075, 126, 625, 740
    d.rounded_rectangle((RX, RY, RX + RW, RY + RH), radius=12, fill=(250, 251, 253), outline=RULE, width=2)
    text(d, (RX + 28, RY + 22), "二、典型数据段有效载荷占比与传输指标", size=20, bold=True, fill=ACCENT_GREEN)

    # Stacked horizontal bar for 1440 B frame
    bx0, bx1, by0, by1 = RX + 28, RX + RW - 28, RY + 92, RY + 150
    bw = bx1 - bx0
    w_hdr = max(34, int(bw * 54 / 1440))
    d.rectangle((bx0, by0, bx0 + w_hdr, by1), fill=TCP_BG, outline=ACCENT_AMBER, width=2)
    d.rectangle((bx0 + w_hdr, by0, bx1, by1), fill=PAY_BG, outline=ACCENT_GREEN, width=2)
    text(d, (bx0 + w_hdr + (bw - w_hdr) // 2, (by0 + by1) // 2),
         f"HTTP 载荷 {typ['tcp_payload_len']} B ({typ['content_pct_wire']}%)",
         size=17, bold=True, fill=ACCENT_GREEN, anchor="mm")
    text(d, (bx0, by1 + 12), f"三层首部共 54 B (3.75%) = 14 B Eth + 20 B IP + 20 B TCP",
         size=15, bold=True, fill=ACCENT_AMBER)

    metrics = [
        ("下载数据总量", f"{tr['dl_data_payload_bytes']:,} B 载荷 / {tr['dl_data_wire_bytes']:,} B 线上"),
        ("全期下载速率", f"{tr['dl_pkt_rate_overall']} 包/秒 · {tr['dl_kbps_overall']} kbps"),
        ("稳态窗口 (1–8s)", f"{tr['steady_dl_pkt_rate']} 包/秒 · {tr['steady_dl_kbps']} kbps"),
        ("上行纯 ACK 速率", f"全期 {tr['ul_ack_pkt_rate_overall']} 包/秒 · {tr['ul_ack_kbps_overall']} kbps"),
        ("稳态上行 ACK", f"{tr['steady_ul_ack_pkt_rate']} 包/秒 · {tr['steady_ul_ack_kbps']} kbps"),
        ("延迟确认比", f"平均每 {tr['dl_per_ack_ratio']} 个下行包回送 1 个 ACK"),
        ("顺序确认验证", f"第 29 帧 Seq=18019, Len=1386 → 第 30 帧 Ack=19405"),
        ("异常与恢复事件", f"重传 {ev['retransmissions']} 帧 · 乱序 {ev['out_of_order']} 帧 · 含 SACK {ev['sack_frames']} 帧"),
        ("接收窗口范围", f"{ev['min_window']:,} – {ev['max_window']:,} B（全程无零窗口阻塞）"),
    ]
    for i, (k, v) in enumerate(metrics):
        yy = RY + 216 + i * 54
        d.line((RX + 28, yy + 38, RX + RW - 28, yy + 38), fill=(230, 236, 242), width=1)
        text(d, (RX + 28, yy), k, size=15, bold=True, fill=INK)
        text(d, (RX + 178, yy), v, size=15, fill=GREY)

    text(d, (LX, LY + LH + 22),
         "注：线速（bits/s）按整帧长度 frame.len 统计，有效载荷占比 = tcp.len / frame.len；899 个下载数据包平均内容占比同为 96.25%。",
         size=15, fill=GREY)

    out = EV / "fig_tcp_throughput_analysis.png"
    im.save(out)
    print("wrote", out, im.size)


if __name__ == "__main__":
    EV.mkdir(parents=True, exist_ok=True)
    fig_tcp_segment_structure()
    fig_tcp_handshake_teardown()
    fig_tcp_throughput_analysis()
