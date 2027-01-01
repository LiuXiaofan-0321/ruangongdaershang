# -*- coding: utf-8 -*-
"""make_diagrams.py - generate 3 original crisp Pillow diagrams for Lab 7."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WORK = Path(r"C:\University Courses\计算机网络lab\_lab7_work")
EV = WORK / "evidence"
F = json.loads((WORK / "facts.json").read_text(encoding="utf-8"))

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

def fnt(size, bold=False, mono=False):
    path = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    return ImageFont.truetype(path, size)

def text(d, xy, s, size=18, bold=False, fill=(30, 38, 48), anchor="la", mono=False):
    d.text(xy, s, font=fnt(size, bold, mono), fill=fill, anchor=anchor)

INK = (28, 36, 48)
GREY = (95, 106, 120)
RULE = (176, 188, 204)
BLUE = (30, 92, 168)
BLUE_BG = (232, 241, 252)
GREEN = (28, 124, 72)
GREEN_BG = (230, 246, 236)
AMBER = (176, 98, 20)
AMBER_BG = (253, 242, 224)
RED = (168, 48, 44)
RED_BG = (252, 235, 234)
PANEL_BG = (249, 250, 252)


# --------------------------------------------------------------------------
def fig_socket_architecture():
    W, H = 1760, 1060
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    text(d, (W // 2, 30), "Socket 编程状态机、全双工 poll() 架构与经典示例修复要点（非软件截图）", size=27, bold=True, anchor="ma")
    text(d, (W // 2, 70), "对比默认单工串行服务（满足实验必做与无交错输出）与 -d 双工交互模式（加分项）", size=16, fill=GREY, anchor="ma")

    # Left panel: TCP Socket API Lifecycle
    d.rounded_rectangle((60, 114, 1060, 980), radius=12, fill=PANEL_BG, outline=RULE, width=2)
    text(d, (560, 140), "一、TCP Client / Server 完整系统调用时序", size=20, bold=True, fill=BLUE, anchor="ma")

    cx_s, cx_c = 300, 820
    # Headers
    d.rounded_rectangle((cx_s - 150, 188, cx_s + 150, 244), radius=8, fill=GREEN_BG, outline=GREEN, width=2)
    text(d, (cx_s, 216), "服务端 server.c (INADDR_ANY)", size=16, bold=True, fill=GREEN, anchor="mm")
    d.rounded_rectangle((cx_c - 150, 188, cx_c + 150, 244), radius=8, fill=BLUE_BG, outline=BLUE, width=2)
    text(d, (cx_c, 216), "客户端 client.c (getaddrinfo)", size=16, bold=True, fill=BLUE, anchor="mm")

    srv_steps = [
        (292, "1. socket(AF_INET, SOCK_STREAM)", "创建监听套接字"),
        (366, "2. setsockopt(SO_REUSEADDR)", "避免 TIME_WAIT 端口占死"),
        (440, "3. bind(INADDR_ANY, port)", "绑定任意网卡；失败报 stderr"),
        (514, "4. listen(fd, MAX_PENDING=32)", "内核半/全连接队列容纳并发"),
        (588, "5. accept(fd, &peer, &peer_len)", "初始化 socklen_t，取出客户端"),
        (706, "6. recv() + fwrite() + fflush()", "单工：原子输出防多客户端交错"),
        (790, "   或 poll({client_fd, stdin})", "双工 (-d)：双向实时收发"),
        (890, "7. close(client_fd) → 循环", "等待队列中下一个并发客户端"),
    ]
    for y, title, sub in srv_steps:
        fill = AMBER_BG if "poll" in title else "white"
        outl = AMBER if "poll" in title else GREEN
        d.rounded_rectangle((cx_s - 200, y - 24, cx_s + 200, y + 32), radius=7, fill=fill, outline=outl, width=2)
        has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in title)
        text(d, (cx_s, y - 5), title, size=14, bold=True, fill=(AMBER if "poll" in title else INK), anchor="mm", mono=(not has_cjk))
        text(d, (cx_s, y + 17), sub, size=13, fill=GREY, anchor="mm")

    cli_steps = [
        (440, "1. getaddrinfo(host, port)", "解析 IPv4 地址或 localhost"),
        (514, "2. socket() + connect()", "主动发起三次握手"),
        (706, "3. fgets() / 双回车检测", "空行 \\n\\n 拦截不发送并退出"),
        (790, "   send_all() 分片防短写", "EOF 时无条件送完最后字节"),
        (890, "4. shutdown(SHUT_WR) / close()", "发 FIN 结束并等待对端收齐"),
    ]
    for y, title, sub in cli_steps:
        d.rounded_rectangle((cx_c - 195, y - 24, cx_c + 195, y + 32), radius=7, fill="white", outline=BLUE, width=2)
        has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in title)
        text(d, (cx_c, y - 5), title, size=14, bold=True, fill=INK, anchor="mm", mono=(not has_cjk))
        text(d, (cx_c, y + 17), sub, size=13, fill=GREY, anchor="mm")

    # Interaction arrows
    def arrow(x0, y0, x1, y1, lbl, col, dy_lbl=-14):
        d.line((x0, y0, x1, y1), fill=col, width=3)
        if x1 < x0:
            d.polygon([(x1, y1), (x1 + 14, y1 - 7), (x1 + 14, y1 + 7)], fill=col)
        else:
            d.polygon([(x1, y1), (x1 - 14, y1 - 7), (x1 - 14, y1 + 7)], fill=col)
        mx = (x0 + x1) // 2
        text(d, (mx, (y0 + y1) // 2 + dy_lbl), lbl, size=13, bold=True, fill=col, anchor="mm")

    arrow(cx_c - 195, 514, cx_s + 200, 578, "SYN / ACK 建连", BLUE, -26)
    arrow(cx_c - 195, 706, cx_s + 200, 706, "文本字节流 (无 \\0)", BLUE, -14)
    arrow(cx_s + 200, 790, cx_c - 195, 790, "双工回复 (-d 模式)", AMBER, -14)
    arrow(cx_c - 195, 890, cx_s + 200, 890, "FIN / ACK 挥手", GREY, -14)

    # Right panel: 5 Bugs fixed vs Textbook simplex-talk
    d.rounded_rectangle((1095, 114, 1700, 980), radius=12, fill=PANEL_BG, outline=RULE, width=2)
    text(d, (1397, 140), "二、相对讲义 simplex-talk 的 5 处工程修复", size=20, bold=True, fill=RED, anchor="ma")

    fixes = [
        ("缺陷 1：未初始化 accept() 地址长度",
         "原代码 int len; 未赋值即传入 accept()，64 位 Linux 下属未定义行为。",
         "修复：改用 socklen_t peer_len = sizeof(peer); 每次 accept 前重置。"),
        ("缺陷 2：recv() 后直接 fputs() 打印",
         "TCP 为无边界字节流，recv() 不补 '\\0'，原代码易越界读或遇 '\\0' 提前截断。",
         "修复：改用 fwrite(buf, 1, (size_t)n, stdout) + fflush(stdout)。"),
        ("缺陷 3：client send() 写 strlen(buf)+1",
         "向字节流塞入多余 NUL 字节，且大文本未循环处理部分发送（short write）。",
         "修复：去掉 +1 仅发有效字节，封装 send_all() 循环直至发送完毕。"),
        ("缺陷 4：使用过时 gethostbyname / 写死端口",
         "不支持 CLI 传参、缺少端口越界检查与 bind() 失败报错，无法通过异常用例。",
         "修复：改用 getaddrinfo() + 严格解析 1–65535 + 失败写 stderr 退出码 1。"),
        ("缺陷 5：缺少双回车退出与双工支持",
         "原代码只认 EOF，不支持交互式双击回车结束且仅支持单向发送。",
         "修复：拦截空行控制序列且不发送；新增 -d 参数 + poll() 实现真双工。"),
    ]
    y0 = 196
    for i, (t, bad, good) in enumerate(fixes):
        by = y0 + i * 150
        d.rounded_rectangle((1125, by, 1670, by + 132), radius=9, fill="white", outline=RULE, width=2)
        d.rectangle((1125, by, 1135, by + 132), fill=BLUE if i >= 3 else RED)
        text(d, (1152, by + 14), t, size=16, bold=True, fill=INK, anchor="la")
        text(d, (1152, by + 48), bad, size=13, fill=GREY, anchor="la")
        # Wrap second line if needed manually? Split at ~34 chars
        # Check pixel widths cleanly: all strings below ~500px? Let's just shrink to 12.5? Better: wrap!
        d.rectangle((1148, by + 76, 1654, by + 118), fill=GREEN_BG, outline=(180, 224, 198), width=1)
        text(d, (1158, by + 97), good, size=13, bold=True, fill=GREEN, anchor="lm")

    text(d, (60, 1006), "注：实测中 server.c 与 client.c 均在 Kali WSL2 (gcc 15.2.0) 下开启 -Wall -Wextra -Werror -O2 -std=c11 编译零警告通过。", size=15, fill=GREY, anchor="la")
    out = EV / "fig_socket_architecture.png"
    im.save(out)
    print("wrote", out, im.size)


# --------------------------------------------------------------------------
def fig_socket_streams_timeline():
    W, H = 1760, 1000
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    text(d, (W // 2, 30), "实测 9 条 TCP 流并发重叠与双工 (-d) 双向帧时序图（依据 facts.json 绘制）", size=27, bold=True, anchor="ma")
    text(d, (W // 2, 70), f"Lab7_Socket.pcapng 共 {F['total_frames']} 帧 / {F['stream_count']} 条会话，环回 MSS=65,495 B，全程零重传、零乱序、零 RST", size=16, fill=GREY, anchor="ma")

    # Left Panel: Test 4 Concurrent Overlap (Streams 2..6)
    d.rounded_rectangle((60, 114, 900, 920), radius=12, fill=PANEL_BG, outline=RULE, width=2)
    text(d, (480, 142), "一、Test 4：5 客户端并发建连时间轴（端口 7701）", size=20, bold=True, fill=BLUE, anchor="ma")
    text(d, (480, 174), "stream 2 与 stream 3 帧号/时间真实重叠，验证服务端串行无交错清空队列", size=14, fill=GREY, anchor="ma")

    t4 = F["t4_streams"]
    t_min = min(s["t_start_s"] for s in t4)
    t_max = max(s["t_end_s"] for s in t4)
    span_ms = (t_max - t_min) * 1000.0
    x0, x1 = 225, 845
    def tx(ts):
        return x0 + (ts - t_min) * 1000.0 / span_ms * (x1 - x0)

    # Grid lines
    for step_ms in range(0, int(span_ms) + 2, 1):
        xx = x0 + step_ms / span_ms * (x1 - x0)
        if xx <= x1 + 2:
            d.line((xx, 222, xx, 690), fill=(224, 230, 238), width=1)
            text(d, (xx, 700), f"+{step_ms}ms", size=12, fill=GREY, anchor="ma")

    colors = [BLUE, AMBER, GREEN, (124, 72, 172), (40, 134, 152)]
    for i, s in enumerate(t4):
        yc = 278 + i * 86
        sx = tx(s["t_start_s"])
        ex = tx(s["t_end_s"])
        text(d, (210, yc - 10), f"Stream {s['stream']} (C{i+1})", size=15, bold=True, fill=INK, anchor="rm")
        text(d, (210, yc + 12), f"端口 :{s['cli_port']}", size=13, fill=GREY, anchor="rm", mono=False)
        d.rounded_rectangle((sx, yc - 22, max(ex, sx + 14), yc + 22), radius=6, fill=colors[i], outline=INK, width=1)
        info = f"帧 {s['frame_start']}–{s['frame_end']} ({s['c2s_bytes']} B, {s['duration_ms']} ms)"
        if ex < 590:
            text(d, (ex + 10, yc), info, size=13, bold=True, fill=colors[i], anchor="lm")
        else:
            text(d, (sx - 10, yc), info, size=13, bold=True, fill=colors[i], anchor="rm")

    # Overlap highlight box between stream 2 & 3
    ov_x0 = tx(t4[1]["t_start_s"])
    ov_x1 = tx(t4[0]["t_end_s"])
    d.rectangle((ov_x0, 240, ov_x1, 400), outline=RED, width=2)
    text(d, ((ov_x0 + ov_x1) / 2, 232), "← 并发重叠窗 →", size=13, bold=True, fill=RED, anchor="mb")

    # Summary note box inside left panel
    d.rounded_rectangle((95, 742, 865, 888), radius=8, fill="white", outline=RULE, width=1)
    text(d, (118, 760), "实测验证结果（源自 t4_verify.txt & 抓包）：", size=15, bold=True, fill=GREEN, anchor="la")
    text(d, (118, 792), "• 5 个客户端同时发起连接，总接收字节 = 7,520 B（5 × 1,504 B），EXACT_MATCH = True", size=14, fill=INK, anchor="la")
    text(d, (118, 822), "• 服务端 stdout 完整按 C1 → C2 → C3 → C4 → C5 连续输出，零字节丢失、零行间穿插", size=14, fill=INK, anchor="la")
    text(d, (118, 852), "• listen(MAX_PENDING=32) 队列在 Stream 2 处理期间安全缓存了 Stream 3 的建连请求", size=14, fill=INK, anchor="la")

    # Right Panel: Test 5 Duplex Sequence Diagram (Stream 8)
    d.rounded_rectangle((935, 114, 1700, 920), radius=12, fill=PANEL_BG, outline=RULE, width=2)
    text(d, (1317, 142), "二、Test 5：-d 双工模式双向帧序列（端口 7702）", size=20, bold=True, fill=AMBER, anchor="ma")
    text(d, (1317, 174), f"Stream 8（帧 290–303），c2s = {F['t5_stream']['c2s_bytes']} B，s2c = {F['t5_stream']['s2c_bytes']} B，时长 {F['t5_stream']['duration_ms']} ms", size=14, fill=GREY, anchor="ma")

    lx, rx = 1110, 1540
    for cx, t1, t2, col in ((lx, "Client (-d)", f"127.0.0.1:{F['t5_stream']['cli_port']}", BLUE),
                            (rx, "Server (-d)", f"127.0.0.1:{F['t5_stream']['srv_port']}", GREEN)):
        d.rounded_rectangle((cx - 105, 206, cx + 105, 262), radius=8, fill="white", outline=col, width=2)
        text(d, (cx, 224), t1, size=15, bold=True, fill=col, anchor="mm")
        text(d, (cx, 246), t2, size=13, fill=GREY, anchor="mm", mono=True)
        d.line((cx, 262, cx, 882), fill=(196, 206, 218), width=3)

    # Pick key events from t5_frames (handshake, 4 data exchanges, FIN)
    tf = F["t5_frames"]
    t5_key = [
        (0, "c2s", f"帧 290  [SYN]  Seq=0  MSS=65495", GREY),
        (1, "s2c", f"帧 291  [SYN, ACK]  Seq=0, Ack=1", GREY),
        (3, "c2s", f"帧 293  Client msg #1 ({tf[3]['tcp_len']} B)", BLUE),
        (5, "s2c", f"帧 295  Server reply #1 ({tf[5]['tcp_len']} B)", GREEN),
        (7, "c2s", f"帧 297  Client msg #2 ({tf[7]['tcp_len']} B)", BLUE),
        (9, "s2c", f"帧 299  Server reply #2 ({tf[9]['tcp_len']} B)", GREEN),
        (11, "c2s", f"帧 301  [FIN, ACK] 双回车触发 SHUT_WR", AMBER),
        (12, "s2c", f"帧 302  [FIN, ACK] 服务端同步关闭", AMBER),
        (13, "c2s", f"帧 303  [ACK] 挥手完成", GREY),
    ]
    for idx, (fi, direction, lbl, col) in enumerate(t5_key):
        y = 302 + idx * 66
        x_a, x_b = (lx, rx) if direction == "c2s" else (rx, lx)
        d.line((x_a, y, x_b, y), fill=col, width=3)
        if direction == "c2s":
            d.polygon([(x_b, y), (x_b - 14, y - 7), (x_b - 14, y + 7)], fill=col)
        else:
            d.polygon([(x_b, y), (x_b + 14, y - 7), (x_b + 14, y + 7)], fill=col)
        t_val = tf[fi]["t_ms"]
        text(d, (lx - 14, y), f"{t_val:.1f}ms", size=12, fill=GREY, anchor="rm", mono=True)
        # Put label clearly above the arrow
        text(d, ((lx + rx) // 2, y - 16), lbl, size=13, bold=(col in (BLUE, GREEN)), fill=col, anchor="mm")

    text(d, (60, 946), "注：Stream 8 仅展示了建连、4 条双向应用载荷与挥手关键帧（帧 292/294/296/298/300 为环回即时纯 ACK，已省略以保持整洁）。", size=15, fill=GREY, anchor="la")
    out = EV / "fig_socket_streams_timeline.png"
    im.save(out)
    print("wrote", out, im.size)


# --------------------------------------------------------------------------
def fig_socket_25k_segments():
    W, H = 1760, 920
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    t3 = F["t3_stream"]
    data_segs = [x for x in F["t3_frames"] if x["dir"] == "c2s" and x["tcp_len"] > 0]

    text(d, (W // 2, 30), "Test 3：25,647 B 大消息分段分布与环回/公网 TCP 参数对比（非软件截图）", size=27, bold=True, anchor="ma")
    text(d, (W // 2, 70), f"Stream {t3['stream']} 共 {len(data_segs)} 个上行数据段，累计 {t3['c2s_bytes']:,} B，单段最大 {t3['max_tcp_len']:,} B，SHA-256 逐字节一致", size=16, fill=GREY, anchor="ma")

    # Left: Bar chart of 39 TCP data segment lengths + cumulative line
    d.rounded_rectangle((60, 118, 1110, 845), radius=12, fill=PANEL_BG, outline=RULE, width=2)
    text(d, (100, 146), "一、39 个数据段载荷长度（柱）与累计字节数（折线）", size=19, bold=True, fill=BLUE, anchor="la")

    gx0, gy0, gx1, gy1 = 135, 220, 1020, 755
    gw, gh = gx1 - gx0, gy1 - gy0
    max_bar = 10000
    max_cum = 28000

    # Grid & left Y axis
    for val in range(0, max_bar + 1, 2000):
        yy = gy1 - val / max_bar * gh
        d.line((gx0, yy, gx1, yy), fill=(224, 230, 238), width=1)
        text(d, (gx0 - 10, yy), f"{val}", size=12, fill=BLUE, anchor="rm")
    text(d, (gx0 - 10, gy0 - 20), "段长 (B)", size=13, bold=True, fill=BLUE, anchor="rm")

    # Right Y axis
    for val in (0, 7000, 14000, 21000, 28000):
        yy = gy1 - val / max_cum * gh
        text(d, (gx1 + 10, yy), f"{val//1000}K", size=12, fill=GREEN, anchor="lm")
    text(d, (gx1 + 10, gy0 - 20), "累计 (B)", size=13, bold=True, fill=GREEN, anchor="lm")

    d.line((gx0, gy0, gx0, gy1), fill=INK, width=2)
    d.line((gx0, gy1, gx1, gy1), fill=INK, width=2)
    d.line((gx1, gy0, gx1, gy1), fill=INK, width=2)

    n = len(data_segs)
    bw = gw / n
    cum = 0
    pts = []
    for i, seg in enumerate(data_segs):
        cx = gx0 + (i + 0.5) * bw
        bh = seg["tcp_len"] / max_bar * gh
        d.rectangle((cx - bw * 0.36, gy1 - bh, cx + bw * 0.36, gy1), fill=(92, 148, 216), outline=BLUE, width=1)
        cum += seg["tcp_len"]
        pts.append((cx, gy1 - cum / max_cum * gh))
        if (i + 1) in (1, 10, 20, 30, n):
            text(d, (cx, gy1 + 12), f"#{i+1}", size=12, fill=GREY, anchor="ma")

    d.line(pts, fill=GREEN, width=3)
    for px, py in pts[::3]:
        d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=GREEN)

    # Peak annotation
    max_i = max(range(n), key=lambda k: data_segs[k]["tcp_len"])
    px_m = gx0 + (max_i + 0.5) * bw
    py_m = gy1 - data_segs[max_i]["tcp_len"] / max_bar * gh
    text(d, (px_m - 14, py_m - 8), f"峰值 {data_segs[max_i]['tcp_len']:,} B", size=13, bold=True, fill=AMBER, anchor="rm")

    # Legend
    d.rectangle((160, 795, 188, 811), fill=(92, 148, 216), outline=BLUE)
    text(d, (198, 803), "单段 TCP 载荷 (tcp.len)", size=14, fill=INK, anchor="lm")
    d.line((430, 803, 470, 803), fill=GREEN, width=3)
    text(d, (480, 803), "累计接收字节 (0 → 25,647 B)", size=14, fill=INK, anchor="lm")

    # Right: Comparison panel (Lab 7 Loopback vs Lab 6 Real Internet)
    d.rounded_rectangle((1145, 118, 1700, 845), radius=12, fill=PANEL_BG, outline=RULE, width=2)
    text(d, (1180, 146), "二、实测指标对比：Lab 7 vs Lab 6", size=19, bold=True, fill=GREEN, anchor="la")

    rows = [
        ("传输路径", "Linux 环回 lo", "WLAN → AWS 公网"),
        ("接口 MTU", "65,536 B", "1,500 B"),
        ("协商 MSS", "65,495 B", "1,386 B (服务端压低)"),
        ("握手 RTT", f"{t3['hs_rtt_ms']} ms", "316.832 ms"),
        ("单流总耗时", f"{t3['duration_ms']} ms (25 KB)", "14.37 s (1.24 MB)"),
        ("最大单段载荷", f"{t3['max_tcp_len']:,} B", "1,386 B"),
        ("重传次数", "0", "14"),
        ("乱序 / 重复 ACK", "0 / 0", "29 / 444"),
        ("零窗口事件", "0", "0"),
        ("校验方式", "SHA-256 逐字节一致", "HTTP Content-Length"),
    ]
    hy = 205
    d.rectangle((1170, hy, 1675, hy + 42), fill=BLUE_BG, outline=RULE, width=1)
    text(d, (1184, hy + 21), "维度", size=14, bold=True, anchor="lm")
    text(d, (1345, hy + 21), "Lab 7 (本实验)", size=14, bold=True, fill=GREEN, anchor="lm")
    text(d, (1505, hy + 21), "Lab 6 (参考)", size=14, bold=True, fill=BLUE, anchor="lm")
    for idx, (k, v7, v6) in enumerate(rows):
        ry = hy + 42 + idx * 54
        bg = "white" if idx % 2 == 0 else (244, 247, 251)
        d.rectangle((1170, ry, 1675, ry + 54), fill=bg, outline=RULE, width=1)
        text(d, (1184, ry + 27), k, size=13, bold=True, anchor="lm")
        text(d, (1345, ry + 27), v7, size=13, fill=GREEN, anchor="lm")
        text(d, (1505, ry + 27), v6, size=13, fill=GREY, anchor="lm")

    text(d, (60, 868), "注：因 client.c 采用 fgets 按行发送且环回关闭拥塞等待，部分连续行被内核合并成 4–8 KB 大段，远超以太网 1,460 B 限制。", size=15, fill=GREY, anchor="la")
    out = EV / "fig_socket_25k_segments.png"
    im.save(out)
    print("wrote", out, im.size)


if __name__ == "__main__":
    fig_socket_architecture()
    fig_socket_streams_timeline()
    fig_socket_25k_segments()
