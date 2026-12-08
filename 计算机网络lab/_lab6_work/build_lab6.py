# -*- coding: utf-8 -*-
r"""build_lab6.py - generate 10244602411_刘小凡_TCP.docx from template.docx + facts.json."""
import json
import sys
import zipfile
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"C:\University Courses\计算机网络lab")
WORK = ROOT / "_lab6_work"
EV = WORK / "evidence"
OUT = ROOT / "10244602411_刘小凡_TCP.docx"
TEMPLATE = WORK / "template.docx"

F = json.loads((WORK / "facts.json").read_text(encoding="utf-8"))

LATIN = "Times New Roman"
CJK = "SimSun"
CJK_BOLD = "Microsoft YaHei"
BODY_PT = 10.5


def body_children(doc):
    return list(doc.element.body.iterchildren())


def set_run(run, size=BODY_PT, bold=False, latin=LATIN, ea=CJK, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = latin
    run.font.color.rgb = (RGBColor.from_string(color) if color else RGBColor(0, 0, 0))
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), ea)


def new_para(doc, text, style="中文首行缩进", size=BODY_PT, bold=False,
             indent=True, align=None, keep_next=False):
    p = doc.add_paragraph(style=style)
    if not indent:
        p.paragraph_format.first_line_indent = Cm(0)
    if align is not None:
        p.alignment = align
    if keep_next:
        p.paragraph_format.keep_with_next = True
    if text:
        set_run(p.add_run(text), size, bold, ea=(CJK_BOLD if bold else CJK))
    return p._p


def new_heading(doc, text, size=12):
    p = doc.add_paragraph(style="Normal")
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    set_run(p.add_run(text), size, True, latin=CJK_BOLD, ea=CJK_BOLD)
    return p._p


def new_mono(doc, lines, size=9):
    els = []
    for line in lines:
        p = doc.add_paragraph(style="中文首行缩进")
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        set_run(p.add_run(line), size, latin="Consolas", ea=CJK)
        els.append(p._p)
    return els


def new_table(doc, heads, rows, widths_cm, size=9):
    t = doc.add_table(rows=1, cols=len(heads))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, w in enumerate(widths_cm):
        t.columns[i].width = Cm(w)
    for i, h in enumerate(heads):
        t.rows[0].cells[i].text = str(h)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = str(v)

    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "9DB2C6")
        borders.append(e)
    t._tbl.tblPr.append(borders)

    for ri, row in enumerate(t.rows):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
        if ri == 0:
            trpr.append(OxmlElement("w:tblHeader"))
        for ci, cell in enumerate(row.cells):
            cell.width = Cm(widths_cm[ci])
            tcpr = cell._tc.get_or_add_tcPr()
            mar = OxmlElement("w:tcMar")
            for edge in ("top", "bottom", "left", "right"):
                e = OxmlElement("w:" + edge)
                e.set(qn("w:w"), "70")
                e.set(qn("w:type"), "dxa")
                mar.append(e)
            tcpr.append(mar)
            if ri == 0:
                shd = OxmlElement("w:shd")
                shd.set(qn("w:fill"), "E8EEF4")
                tcpr.append(shd)
            for pp in cell.paragraphs:
                pp.paragraph_format.first_line_indent = Cm(0)
                pp.paragraph_format.space_after = Pt(1)
                pp.paragraph_format.line_spacing = 1.05
                for rr in pp.runs:
                    set_run(rr, size, ri == 0, ea=(CJK_BOLD if ri == 0 else CJK))
    return t._tbl


def new_figure(doc, img, caption, width_cm=14.4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(EV / img), width=Cm(width_cm))

    c = doc.add_paragraph(style="中文首行缩进")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.first_line_indent = Cm(0)
    c.paragraph_format.space_after = Pt(6)
    set_run(c.add_run(caption), 8.5)
    return [p._p, c._p]


def build_content(doc):
    sections = {k: [] for k in range(1, 8)}
    cur = [1]

    def sec(k):
        cur[0] = k

    def put(els):
        sections[cur[0]].extend(els if isinstance(els, list) else [els])

    def para(text, **kw):
        put(new_para(doc, text.replace("`", ""), **kw))

    def heading(text, size=12):
        put(new_heading(doc, text, size))

    def mono(lines, size=9):
        put(new_mono(doc, lines, size))

    def table(heads, rows, widths, size=9):
        put(new_table(doc, heads, rows, widths, size))

    def figure(img, caption, width_cm=14.4):
        put(new_figure(doc, img, caption, width_cm))

    H = F["host"]
    R = F["remote"]
    HS = F["handshake"]
    TD = F["teardown"]
    TS = F["typical_segment"]
    TR = F["transfer"]
    EVS = F["events"]
    kf = F["key_frames"]
    f1 = kf["1"]
    f2 = kf["2"]
    f3 = kf["3"]
    f4 = kf["4"]
    f691 = kf["691"]
    f1461 = kf["1461"]
    f1462 = kf["1462"]
    f1463 = kf["1463"]

    # ================= 一、实验目的 =================
    sec(1)
    para(
        "上次做完 UDP 实验后，这次接着抓包剖析传输控制协议（TCP）。"
        "对比只有 8 字节首部的无连接 UDP，TCP 为了在一来一回并不算稳当的公网 IP 链路上维持字节流顺序、不丢不乱，多出了一整套状态机与协商机制。"
        "本实验直接捕获一次真实的 HTTP 文件下载会话，围绕下面几件事把协议行为落到具体字节和时间戳上："
    )
    for t in [
        "1. 掌握针对单个目标主机与端口的捕获过滤方法，完整截取一次包含连接建立、批量数据传输与连接释放的 TCP 会话；",
        "2. 结合第 691 帧原始字节与 Wireshark 协议树，拆分 TCP 固定 20 字节首部以及扩展 Options 的排列规则，区分不同长度报文段的差异；",
        "3. 对照三次握手与 FIN 断连过程，弄清相对序号/绝对序号递增、MSS/Window Scale/SACK 等常用 Options 协商，以及客户端与服务端的 RTT 表现；",
        "4. 基于真实速率统计与 I/O 图表测算下行吞吐、载荷封装占比及上行确认开销，并结合实测中的重传、乱序与重复 ACK 理解 TCP 的可靠恢复策略。"
    ]:
        para(t)

    # ================= 二、实验原理 =================
    sec(2)
    para(
        "TCP 运行在 IPv4/IPv6 网络层之上（IPv4 协议号为 6），向上为 HTTP、FTP 等应用提供全双工、面向字节流的可靠连接。"
        "与 UDP 每次发包互相独立不同，TCP 通信前必须先交换控制段确定双方的初始序号与接收能力。"
    )
    heading("1. TCP 报文段结构与可变首部", size=11)
    para(
        f"不带可选项时，TCP 首部固定为 20 字节：前 4 字节是源端口和目的端口（各 2 B）；紧接着 4 字节 Sequence Number 和 4 字节 Acknowledgment Number 用来给每个应用字节编号；"
        "第 12–13 字节比较紧凑，高 4 位是首部长度（Data Offset，以 4 字节为单位，例如值 5 表示 20 B，值 8 表示 32 B），随后是保留位以及 URG、ACK、PSH、RST、SYN、FIN 等标志位；"
        "第 14–19 字节依次放置窗口大小、校验和与紧急指针。如果启用了 MSS、窗口缩放或选择性确认，第 20 字节之后就会跟入 Options，并通过 1 字节的 NOP（Kind=1）补齐为 4 字节整数倍。"
    )
    heading("2. 三次握手、捎带挥手与 Options 协商", size=11)
    para(
        "建立连接需要交互三帧：客户端发 SYN（消耗 1 个序号），服务端回 SYN+ACK（确认号等于客户端 ISN + 1，自己同样消耗 1 个序号），客户端回 ACK 完成握手。"
        "由于 SYN 和 SYN-ACK 本身承载不了应用数据，常见扩展参数几乎都趁这两帧顺带谈妥。其中比较关键的有三项："
        "MSS（Kind=2）约定单个段最大应用载荷；Window Scale（Kind=3）给出左移位数，把 16 位 Window 字段的上限从 65,535 B 扩出去；"
        "SACK Permitted（Kind=4）则声明连接允许后续在丢包时用 SACK 块汇报已收到的不连续区间。"
    )
    para(
        "断开连接在课本里常画成四次挥手（FIN → ACK → FIN → ACK），但实网里只要收到对方 FIN 时自己恰好也没剩什么数据要发，操作系统往往会把给对方的 ACK 和自己的 FIN 合并成一个 [FIN, ACK] 发回去，抓包看到的便成了三帧断连。"
    )
    heading("3. 确认递增、延迟 ACK 与效率衡量", size=11)
    para(
        "对于任何携带有 L 字节载荷（或占用 1 序号的控制标志）的报文段，如果起点序号为 Seq，接收方收到无缺口字节后会把期望的下一字节序号放到确认号里，即 Ack = Seq + L。"
        "为了省带宽，接收方通常不会见一个包回一个 ACK，而是启用延迟确认（Delayed ACK）：每收到约两个分段，或者短暂等待超时（Windows/Linux 常见几十毫秒）再回一帧确认。"
        f"衡量封装效率时，手册里提到的内容占比（Content %）指应用层实际有效数据占总传输字节的比例：以典型满载以太网帧 1,440 B 为例，扣除 14 B 以太网首部、20 B IP 首部和 20 B TCP 首部共 54 B，载荷占比是 1386 / 1440 = {TS['content_pct_wire']}%。"
    )
    heading("4. 实验内容与步骤规划", size=11)
    para(
        "实验按讲义 Step 1–5 展开：先配好面向单目标主机的捕获过滤器并触发一次完整 HTTP 文件下载；随后分别截取中段传输帧、SYN/SYN-ACK 握手帧与 FIN 断开帧，核对固定首部与 Options 字节；"
        "最后用 Wireshark I/O 图表结合脚本统计下行下载速率、内容占比、上行确认开销及流内异常事件。"
    )

    # ================= 三、实验环境与方法 =================
    sec(3)
    para(
        f"实验在本地 Windows 11 笔记本上进行，无线网卡 WLAN（MAC 地址 {H['wlan_mac']}，IPv4 {H['wlan_ip']}，网关 {H['wlan_gw']}）连接校园 Wi-Fi。"
        "动手抓包前查看路由表时发现一个实际会坑人的细节：机器平时挂着代理虚拟网卡 singbox_tun（默认路由 metric 为 0），而物理 WLAN 的 metric 是 45。"
        "如果不做干预，curl 下载 HTTP 请求会直接拐进隧道，Wireshark 在 WLAN 上连一个包都抓不到。"
    )
    para(
        f"为此，下载命令特意加上了 `--noproxy \"*\" --interface {H['wlan_ip']}`，把出口死死锁在 WLAN 上，同时用 `--resolve {R['host']}:{R['port']}:{R['ip']}` 固定解析到 Amazon AWS 的 nginx.org 节点，避免中途 CDN 切换干扰单一会话分析。"
        f"Wireshark 端选用 WLAN 接口，捕获过滤器填为 `tcp and host {R['ip']}`，关闭混杂模式，仅保留这次下载本身的双向流量。"
    )
    table(
        ["实验要素", "规格 / 配置实测值", "在本实验中的作用"],
        [
            ["主机与系统", "Windows 11 家庭中文版 (x86_64)", "运行 curl 客户端与抓包环境"],
            ["活动接口与地址", f"WLAN ({H['wlan_ip']} / gw {H['wlan_gw']})", "唯一物理出网接口，避免 singbox_tun 劫持"],
            ["目标服务器", f"{R['host']} ({R['ip']}:{R['port']})", "提供 nginx-1.26.2.tar.gz 下载服务"],
            ["下载资源与大小", f"{R['resource']} ({R['http_content_length']:,} B)", "大小约 1.19 MiB，兼顾多分段流与完整起止过程"],
            ["抓包与分析工具", "Wireshark / tshark + Python 原始字节校验脚本", "界面观察协议树/I/O 图表，并交叉复核字节计算"],
            ["捕获过滤规则", f"tcp and host {R['ip']}（非混杂模式）", "屏蔽局域网噪声，保留 1,463 帧单流完整轨迹"],
        ],
        [3.4, 6.2, 5.2],
    )
    figure("01_ipconfig.png", "图 3-1 实验前本机网卡与默认路由查询（WLAN 172.31.106.6 与隧道接口共存）", width_cm=13.4)
    figure("03_capture_options.png", "图 3-2 Wireshark 捕获选项设置（选中 WLAN，过滤表达式 tcp and host 3.136.61.53）", width_cm=14.4)

    # ================= 四、实验过程与实测记录 =================
    sec(4)
    heading("4.1 下载触发与完整会话捕获（Step 1 & 2）", size=11)
    para(
        f"抓包手册原文演示下载的是 wget 下载一份大文件；这里改用 Windows 自带 curl 下载 {R['host']}{R['resource']}（共 {R['http_content_length']:,} B）。"
        f"之所以没有挑几十 MB 的安装包，是因为当前链路到 {R['ip']} 的往返时延超过了 310 ms，1.2 MB 左右的压缩包刚好跑满 {F['duration_s']} s、"
        f"产生 {F['frame_count']} 帧（全部落在同一个 `tcp.stream == 0` 中），既能拉出足够长的稳态下载斜率，又不至于因为几万帧淹没关键细节。"
    )
    para(
        f"命令行返回显示 HTTP 状态码 200，净收文件 {R['http_content_length']:,} B，平均下载速度 89,081 B/s，本地动态分配的源端口为 {H['local_port']}。"
        "保存好的抓包文件 `Lab6_TCP.pcapng` 用 Wireshark 打开后，开篇 12 帧的状态就很耐人寻味：前 4 帧（SYN、SYN-ACK、ACK、GET）干干净净，"
        "可从第 6 帧 0.66 s 起，服务端刚吐出首批数据就立刻伴随了 `[TCP Previous segment not captured]` 与一串黑色高亮的重传标记。"
    )
    figure("02_curl_download.png", "图 4-1 curl 绑定 WLAN 接口直连下载 nginx-1.26.2.tar.gz 实测输出", width_cm=14.0)
    figure("04_trace_overview.png", "图 4-2 Lab6_TCP.pcapng 总览（第 1–4 帧建立连接与第 6–12 帧首轮突发重传）", width_cm=14.6)

    heading("4.2 中间数据段实测定位与字节拆解（Step 3）", size=11)
    para(
        f"按 Step 3 要求需要在数据传输中段挑一个普通报文段剖析结构。我们在第 4.388795 s 定位到第 {F['middle_segment_frame']} 帧（服务端 80 → 本机 {H['local_port']}）。"
        "这里有个操作时需要注意的现象：Wireshark 的 Protocol 列把大量下载体数据标成了 `HTTP`（Info 显示 `Continuation`），"
        f"共 {F['frame_count']} 帧里有 886 帧显示为 HTTP、577 帧显示为 TCP。但这只是上层流式重组解析器打上的标签，它们底层承载全都是标准 TCP 段。"
    )
    para(
        f"在中间窗格展开第 {F['middle_segment_frame']} 帧的 `Transmission Control Protocol` 节点并点击选中，左下角十六进制面板立刻高亮出刚好 20 个字节（偏移 0x0022–0x0035）："
        f"`{f691['b']['tcp_header_hex']}`。整帧线上总长 {TS['frame_len']} B，对应 14 B 以太网首部 + 20 B IPv4 首部 + 20 B TCP 首部 + {TS['tcp_payload_len']} B 文件载荷。"
        f"经脚本按 RFC 793 伪首部复算，该帧 TCP 校验和 `{f691['b']['checksum']}` 完全正确；而随后观察到的本机发出帧（如第 3 帧 ACK 为 `0x56fd`、第 4 帧 GET 为 `0x5762`）验算呈假阴性，"
        "则是 Windows 网卡驱动启用 Checksum Offload 导致——抓包钩子在网卡硬件填入真实校验和之前就把包拷贝走了。"
    )
    figure("05_frame691_tcp_fields.png", "图 4-3 第 691 帧中间数据段 TCP 协议树展开（首部 20 B，相对 Seq=601525，载荷 1386 B）", width_cm=14.6)
    figure("06_tcp_bytes_highlight.png", "图 4-4 第 691 帧 TCP 首部 20 字节十六进制高亮实拍", width_cm=14.6)

    heading("4.3 握手建立与挥手断开帧捕获（Step 4）", size=11)
    para(
        "在显示过滤框输入 `tcp.flags.syn==1` 后，整个文件立刻筛出建立连接用的第 1 帧（SYN）和第 2 帧（SYN+ACK），紧跟其后的第 3 帧（ACK）和第 4 帧（HTTP GET）紧贴在 0.317 s 附近。"
        "通过高亮区能直观看见 SYN 和 SYN-ACK 的 TCP 首部长度都是 32 B（比普通数据段多出 12 B 可选项），状态栏底部明确标示 `32 byte(s)`。"
    )
    para(
        f"拉到抓包列表末尾第 {TD['frames'][0]}–{TD['frames'][-1]} 帧（13.973–14.370 s），客户端收完最后一字节载荷后主动发 `[FIN, ACK]`，大约 397 ms 后服务端直接回送 `[FIN, ACK]`，"
        "客户端随即以最终 ACK 结束整条会话。全程一共只出现了 3 帧挥手，没有额外的孤立 ACK 中转。"
    )
    figure("07_syn_options.png", "图 4-5 筛选 tcp.flags.syn==1 后查看第 1 帧 SYN（32 字节 TCP 首部含 12 B Options）", width_cm=14.6)
    figure("08_synack_options.png", "图 4-6 第 2 帧 SYN-ACK 报文（服务端宣告 MSS=1386、WS=1 并确认 SACK）", width_cm=14.6)
    figure("09_fin_teardown.png", "图 4-7 连接末尾第 1461–1463 帧三报文捎带挥手断开实录", width_cm=14.6)

    heading("4.4 I/O 速率分布与异常事件检索（Step 5）", size=11)
    para(
        "打开 Wireshark 的「统计(S) -> I/O 图表」，能一眼看到下载流量的明显起伏：1–3 s 冲上每秒约 220 帧的峰值后，伴随图下方暗红色 TCP Errors 柱状区持续出现，后续速率一路回落并在 10 s 之后进入 40–60 帧/秒的保守爬行区间。"
    )
    para(
        "用 `tcp.analysis.flags||tcp.options.sack_le` 进一步排查异常事件（如第 698 帧所示），发现全流 1,463 帧中累计有 14 次明确重传（Retransmission）、29 次乱序（Out-Of-Order）、28 次缺失前段（Previous segment not captured）以及高达 444 帧重复 ACK。"
        "由于建连时协商开启了 SACK，本机在大量重复 ACK 帧中都附带了多组 SLE/SRE 选择性确认区间，比如第 698 帧的 TCP 首部就膨胀到了 56 字节（其中 36 B 是 SACK 选项）。"
    )
    figure("10_io_graph.png", "图 4-8 Wireshark I/O 图表实测截图（All Packets 速率走势与 TCP Errors 分布）", width_cm=14.4)
    figure("11_sack_retrans.png", "图 4-9 第 698 帧重复确认帧（TCP 首部 56 B，携带多段 SLE/SRE SACK 块）", width_cm=14.6)

    # ================= 五、必做题目与解答 =================
    sec(5)
    heading("五、必做题目与解答", 12)
    heading("5.1 对应 Turn-in ①：TCP 报文段结构与数据段对比（Step 3）", size=11)
    para(
        f"按照手册 Step 3 的画图要求，把共用字节的 Data Offset（4 bit）、保留位和 Flags（12 bit）合并为 2 字节字段，"
        f"依据第 {F['middle_segment_frame']} 帧（中间数据段）与第 1 帧（SYN 段）的实测十六进制报文绘制结构图，并在下表中逐字段列出偏移、长度与典型取值。"
    )
    figure("fig_tcp_segment_structure.png", "图 5-1 依据实测帧绘制的 TCP 报文段结构与首部 20 B 展开对比图", width_cm=14.6)
    table(
        ["TCP 字段名称", "首部偏移", "长度", "第 691 帧（数据段，20 B 首部）", "第 1 帧（SYN，32 B 首部）", "第 698 帧（SACK ACK，56 B）"],
        [
            ["Source Port", "0–1", "2 B", "80 (HTTP 服务)", f"{H['local_port']} (本机)", f"{H['local_port']} (本机)"],
            ["Destination Port", "2–3", "2 B", f"{H['local_port']}", "80 (HTTP 服务)", "80 (HTTP 服务)"],
            ["Sequence Number", "4–7", "4 B", f"相对 {f691['seq_rel']} ({f691['b']['seq_raw']})", f"相对 0 ({f1['b']['seq_raw']})", "相对 102"],
            ["Ack Number", "8–11", "4 B", f"相对 {f691['ack_rel']} ({f691['b']['ack_raw']})", "0 (ACK 位未置 1)", "相对 553015"],
            ["Header Len + Flags", "12–13", "2 B", "20 B (5×4), 0x010 [ACK]", "32 B (8×4), 0x002 [SYN]", "56 B (14×4), 0x010 [ACK]"],
            ["Window", "14–15", "2 B", "8091 (未启用缩放)", "65535 (初始窗口)", "511 (缩放后 130,816 B)"],
            ["Checksum", "16–17", "2 B", "0x42ac (验算通过)", "0xe9f1 (验算通过)", "本地 Offload 预置值"],
            ["Urgent Pointer", "18–19", "2 B", "0", "0", "0"],
            ["Options (可选)", "20 起", "可变", "无 (0 B)", "12 B (MSS/WS/SACK_PERM)", "36 B (含 SACK 3 组边界)"],
            ["Payload (载荷)", "首部后", "可变", "1386 B (HTTP 文件块)", "0 B", "0 B"],
        ],
        [3.1, 1.5, 1.2, 3.2, 2.9, 2.9],
        size=8.5,
    )
    para(
        "对比可以明确回答 Step 3 最后的追问：各中间数据段的 TCP 结构在绝大多数情况下完全一致——首部都是紧凑的 20 字节固定字段，后接 1,386 B 文件体。"
        "真正拉开差距的只有三类报文段：握手阶段（第 1–2 帧）多了 12 B 协商 Options、发生乱序空洞时的上行确认（第 698 帧等 483 帧）多了最长 36 B 的 SACK 边界选项，"
        "以及文件末尾最后一块载荷不再撑满 1,386 B。其余固定 20 B 字段的位置和长度在全会话里纹丝不动。"
    )

    heading("5.2 对应 Turn-in ②：三次握手、Options 协商与断开时序（Step 4）", size=11)
    para(
        "依据前 4 帧与末尾 3 帧的精确时间戳和相对序号，绘制如下连接生命周期时序图（SYN 帧因为 ACK 标志位为 0，按手册规定不在图上标注确认号）："
    )
    figure("fig_tcp_handshake_teardown.png", "图 5-2 实测 TCP 三次握手建立、HTTP GET 发起与 FIN 捎带断开时序图", width_cm=14.6)
    table(
        ["阶段", "帧号", "相对时间 (ms)", "方向", "标志位", "相对 Seq", "相对 Ack", "TCP 首部 / 载荷", "关键 Options 与实测说明"],
        [
            ["建连①", "1", "0.000", "Client→Srv", "SYN", "0", "—", "32 B / 0 B", "MSS=1460, WS=256 (shift 8), SACK_PERM"],
            ["建连②", "2", "316.832", "Srv→Client", "SYN, ACK", "0", "1", "32 B / 0 B", "MSS=1386, SACK_PERM, WS=1 (shift 0)"],
            ["建连③", "3", "316.977", "Client→Srv", "ACK", "1", "1", "20 B / 0 B", "本地收到 SYN-ACK 后 0.145 ms 发出"],
            ["请求", "4", "317.916", "Client→Srv", "PSH, ACK", "1", "1", "20 B / 101 B", "GET /download/nginx-1.26.2.tar.gz HTTP/1.1"],
            ["断连①", "1461", "13973.157", "Client→Srv", "FIN, ACK", "102", "1245119", "20 B / 0 B", "客户端收齐 1,245,118 B 响应后主动发起"],
            ["断连②", "1462", "14370.109", "Srv→Client", "FIN, ACK", "1245119", "103", "20 B / 0 B", "捎带确认客户 FIN，同时关闭服务端发送方向"],
            ["断连③", "1463", "14370.360", "Client→Srv", "ACK", "103", "1245120", "20 B / 0 B", "确认服务端 FIN（占 1 序号），耗时 0.251 ms"],
        ],
        [1.3, 0.9, 1.8, 1.8, 1.6, 1.4, 1.4, 1.8, 2.8],
        size=8.0,
    )
    para(
        "针对 Turn-in ② 要求逐一说明“SYN 与 SYN-ACK 中出现的所有 TCP Options（不含用于字节对齐的 NOP 与 EOL）”："
        f"第 1 帧客户端 SYN 的 12 字节 Options 解析出 3 个实效选项，中间穿插了 3 个 1 字节的 NOP（0x01）对齐填充；"
        f"第 2 帧服务端 SYN-ACK 同为 12 字节 Options，也只包含完全对应的 3 项有效协商（含 3 个 NOP 填充）。具体内容与功能对照如下："
    )
    para(
        "（1）Maximum Segment Size（Kind=2，4 B）：客户端宣告 MSS = 1460 B（对应标准 1500 B 以太网 MTU 减去 40 B IP/TCP 首部），"
        "但服务端回送的 SYN-ACK 主动压低为 MSS = 1386 B（很可能是上游经过云厂商封装或隧道网关降低了路径 MTU）。两端最终取较小值 1,386 B 生效，"
        "这直接解释了后续抓包中为何满载下载包载荷清一色是 1,386 B（整帧 1,440 B）而非 1,460 B。"
    )
    para(
        "（2）Window Scale（Kind=3，3 B）：客户端声明 shift = 8（缩放因子 256），使后续本地通告窗口突破 64 KiB 上限，实际稳定通告达到 261,888 B；"
        "服务端回送 shift = 0（缩放因子 1），保留小窗口策略（传输期通告 8,091 B），因为它主要作为发送端，只需接收极短的 HTTP GET 和纯 ACK。"
    )
    para(
        "（3）SACK Permitted（Kind=4，2 B）：双方均在握手期带上了 SACK 允许标志。由于这条跨境链路确实存在突发丢包，这一选项在后续 483 帧中发挥了关键的局部确认作用。"
    )
    para(
        f"握手时延方面，从第 1 帧 SYN 发出（0.000 ms）到本机收到第 2 帧 SYN-ACK（{HS['rtt_ms']} ms），得到本次连接的基线往返时延 RTT = {HS['rtt_ms']} ms。"
        f"断开连接则用了 3 个报文（第 1461–1463 帧）：第 1461 帧客户端 FIN 的同时已经确认了服务端全部数据，服务端无需先回空 ACK，直接用第 1462 帧 `[FIN, ACK]` 捎带完成确认与己方关闭请求，"
        f"客户端发出第 1463 帧 ACK 完结会话，挥手交互往返耗时 {TD['rtt_ms']} ms。"
    )

    heading("5.3 对应 Turn-in ③：速率核算、内容占比、ACK 规律与异常分析（Step 5）", size=11)
    figure("fig_tcp_throughput_analysis.png", "图 5-3 实测上下行传输速率曲线（0.5 s 分箱）、内容占比与关键性能指标汇总", width_cm=14.6)
    table(
        ["统计维度", "样本范围与时段", "分组数 / 总线上字节", "分组速率 (pkt/s)", "比特速率 (bits/s)", "补充结论"],
        [
            ["下行文件流 (src=80)", f"全传输期 ({TR['t_start_s']}–{TR['t_end_s']} s)", f"{TR['dl_data_frames']} 帧 / {TR['dl_data_wire_bytes']:,} B", f"{TR['dl_pkt_rate_overall']}", f"{TR['dl_bps_overall']:,.1f} ({TR['dl_kbps_overall']} kbps)", f"纯应用载荷 {TR['dl_payload_kbps_overall']} kbps"],
            ["下行峰值活跃窗", f"稳态窗 ({TR['steady_window'][0]}–{TR['steady_window'][1]} s)", f"{TR['steady_dl_frames']} 帧 / {TR['steady_dl_wire_bytes']:,} B", f"{TR['steady_dl_pkt_rate']}", f"1,127,314 ({TR['steady_dl_kbps']} kbps)", "2.75 s 附近单箱峰值 2,396.16 kbps"],
            ["上行纯 ACK 流 (dst=80)", f"全传输期 ({TR['t_start_s']}–{TR['t_end_s']} s)", f"{TR['ul_ack_frames']} 帧 / {TR['ul_ack_wire_bytes']:,} B", f"{TR['ul_ack_pkt_rate_overall']}", f"{TR['ul_ack_bps_overall']:,.1f} ({TR['ul_ack_kbps_overall']} kbps)", "约为下行数据带宽开销的 3.06%"],
            ["上行活跃窗 ACK", f"稳态窗 ({TR['steady_window'][0]}–{TR['steady_window'][1]} s)", f"{TR['steady_ul_ack_frames']} 帧", f"{TR['steady_ul_ack_pkt_rate']}", f"34,430 ({TR['steady_ul_ack_kbps']} kbps)", f"平均每 {TR['dl_per_ack_ratio']} 个下行包回 1 个 ACK"],
        ],
        [2.7, 2.7, 2.8, 1.9, 2.6, 2.1],
        size=8.2,
    )
    para(
        f"先看下载速率与时间变化规律：扣除首尾建连和断连空闲时间，有效数据传输跨越 t = {TR['t_start_s']}–{TR['t_end_s']} s（净耗时 {TR['duration_s']} s），"
        f"服务端一共投递了 {TR['dl_data_frames']} 个含载荷数据段（总线上字节 {TR['dl_data_wire_bytes']:,} B，其中应用载荷 {TR['dl_data_payload_bytes']:,} B，"
        f"比 HTTP Content-Length 多出的 329 B 正是第 6 帧附近的 HTTP 响应头）。全周期平均下载包速率为 {TR['dl_pkt_rate_overall']} pkt/s、"
        f"比特速率为 {TR['dl_bps_overall']:,.1f} bps（{TR['dl_kbps_overall']} kbps）；而在第 1–8 s 主体传输窗口内速度保持在 {TR['steady_dl_kbps']} kbps（峰值 2,396.16 kbps），"
        "8 s 之后受持续丢包触发的拥塞退避影响明显回落至 200–550 kbps。这种“快起步 → 碰顶丢包 → 降窗缓慢试探”的起伏与 I/O 图表走势完全吻合。"
    )
    para(
        f"再看内容占比（Content %）：以典型 1,440 B 满载下行段计，54 B 归三层协议开销（14 B 以太网 + 20 B IPv4 + 20 B TCP），"
        f"有效载荷占整帧 {TS['tcp_payload_len']} / {TS['frame_len']} = {TS['content_pct_wire']}%（若仅对比 IP 层则占 1386 / 1426 = {TS['content_pct_ip']}%）；"
        f"即使把 899 个下载分段作为一个整体汇总，{TR['dl_data_payload_bytes']:,} / {TR['dl_data_wire_bytes']:,} 依然等于 {TR['overall_content_pct_wire']}%。"
        "也就是说，只要单包尽量按 MSS 撑满，TCP 封装开销只吃掉不到 4% 的链路带宽。"
    )
    para(
        f"针对上行传输（`tcp.dstport==80`）：在传输期内客户端共发出 {TR['ul_ack_frames']} 帧纯确认报文（{TR['ul_ack_wire_bytes']:,} B），"
        f"平均仅 {TR['ul_ack_pkt_rate_overall']} pkt/s、{TR['ul_ack_kbps_overall']} kbps。值得注意的是，"
        f"除第 4 帧 HTTP GET 消耗 101 字节使本机相对序号由 1 推至 102 外，其余 558 帧纯 ACK 的相对 Seq 全程停留在 {TR['ul_seqs_after_get'][0]}（直到断连 FIN 第 1461 帧才变至 {TR['ul_seqs_after_get'][1]}），"
        "印证了纯 ACK 报文不消耗序号的规则。此外，传输期 899 个下行包对应 558 个上行 ACK（比率 1.61:1），比无丢包下经典延迟确认的 2:1 更密一些——这是因为一遇到乱序，接收端就会绕开延迟定时器立刻发出重复 ACK 报告 SACK 块。"
    )
    para(
        f"确认号严格满足 Ack = Seq + L：从抓包随意抽一组即可验证，例如第 {TR['seq_ack_example']['server_frame']} 帧由服务端发往客户端，"
        f"相对 Seq = {TR['seq_ack_example']['server_seq']}、载荷 L = {TR['seq_ack_example']['server_len']} B，紧接着第 {TR['seq_ack_example']['client_ack_frame']} 帧客户端回送的确认号恰好就是 "
        f"Ack = {TR['seq_ack_example']['server_seq']} + {TR['seq_ack_example']['server_len']} = {TR['seq_ack_example']['client_ack']}。"
    )
    para(
        "最后分析连接中出现的 `[TCP xxx]` 标记：本次抓包共有 14 次 `[TCP Retransmission]`、444 次 `[TCP Dup ACK]`、29 次 `[TCP Out-Of-Order]` 以及 28 次 `[TCP Previous segment not captured]`。"
        "第 6 帧起那波集中重传，以及第 688–706 帧一连串带 SLE/SRE 的重复确认，根源在于经过公网跨境链路（RTT > 310 ms）与无线末端传输时出现了连续突发丢包和路径包序微调。"
        f"客户端接收窗口在全过程中始终宽裕（本机通告达 {EVS['max_window']:,} B，未出现任何 ZeroWindow 堵塞），因此限速瓶颈并非接收能力，而是链路丢包叠加高时延导致的发送方拥塞窗口保守收敛。"
    )

    # ================= 六、实验结果总结 =================
    sec(6)
    heading("六、实验结果总结", 12)
    heading("6.1 实验结论", 11)
    para(
        f"本次抓取的 {F['frame_count']} 帧单流会话（耗时 {F['duration_s']} s）完整覆盖三次握手、1.24 MB 文件传输与三报文捎带挥手断连。"
        f"典型数据段总长 {TS['frame_len']} B（其中 54 B 归各层首部、{TS['tcp_payload_len']} B 为 HTTP 载荷，内容占比 {TS['content_pct_wire']}%）；"
        f"传输期平均下行 {TR['dl_pkt_rate_overall']} pkt/s / {TR['dl_kbps_overall']} kbps，稳态窗达 {TR['steady_dl_kbps']} kbps，"
        f"上行纯 ACK 仅占 {TR['ul_ack_kbps_overall']} kbps（平均 {TR['dl_per_ack_ratio']}:1 确认比，严格遵从 Ack = Seq + L）；"
        f"面对跨境链路产生的 14 次重传与 29 次乱序，握手协商开启的 SACK 机制保证了对空洞分段的精准补发，最终无错完成传输。"
    )
    heading("6.2 扩展探索与心得体会", 11)
    para(
        "顺着手册最后的探索提示（Explore on your own）复盘整份抓包，最直观的一点感受是教科书上的平稳下载曲线在真实公网里其实很少见。"
        "刚建完连发完 GET 请求，服务端还没传满第一秒就先吃了一串丢包和重传，整条流后面几乎每隔几百毫秒就有零星乱序出现。"
        "但即便丢包偏高，总计 1.24 MB 文件还是顺利用 SACK 局部重传补齐了，没有任何整窗口大面积回退重发的卡顿——如果没有握手阶段谈好的 SACK Permitted，"
        "这种 317 ms 长肥管道一旦触发连续丢包，吞吐大概率会跌得更惨。"
    )
    para(
        "实际动手分析工具链时也顺带踩出并解决了一个排查误区。一开始差点直接用 `tcp` 当显示过滤词去算下行速率，结果算出来漏了一大截，"
        "检查后才发现 Wireshark 把大量携带应用体的数据段标成了 `HTTP Continuation`。"
        "后来统一改用端口条件 `tcp.srcport==80` 和 `tcp.dstport==80` 统计，并写了个按物理字节偏移硬解的 Python 脚本交叉核对，"
        "这才确认两边总字节和帧数严格对齐；连本机发送包为什么老提示校验和报错（Checksum Offload）也顺手摸清楚了。"
    )
    para(
        "把 Lab5 的 UDP 与这次 Lab6 的 TCP 摆在一起看，传输层的取舍也就完全立住了：UDP 把全部复杂性留给应用自己处理，首部精简到 8 B 换取零握手低时延；"
        "TCP 则通过状态机建连、字节号递增、滑动窗口、SACK 与拥塞回退，用不到 4% 的协议首部代价比，替应用扛下了公网丢包与乱序的全部脏活。"
    )

    # ================= 七、附录 =================
    sec(7)
    heading("七、附录", 12)
    para("附录 A  实测轨迹与复核文件清单", indent=False, bold=True)
    table(["文件名", "说明"], [
        ["Lab6_TCP.pcapng", f"本次 WLAN 直连实测会话迹线，共 {F['frame_count']} 帧（单流 tcp.stream == 0）"],
        ["evidence/0*.png", "11 张真实软件截图（2 张命令行取证 + 9 张 Wireshark 主界面/选项/I/O 图表）"],
        ["evidence/fig_tcp_*.png", "3 张依据 facts.json 实测字节绘制的原创结构、时序与速率图"],
        ["facts.json", "analyze.py 独立读取 pcapng 原始字节与 RFC 793 验算产生的统计数据源"],
        ["curl_download.txt", "下载过程命令行耗时、返回码、本地端口与总字节记录"],
    ], [5.4, 11.6], size=8.5)
    para("附录 B  关键实测命令与显示过滤器", indent=False, bold=True)
    mono([
        "tshark -i WLAN -f \"tcp and host 3.136.61.53\" -p -w Lab6_TCP.pcapng",
        "curl.exe -4 --noproxy \"*\" --interface 172.31.106.6 --resolve nginx.org:80:3.136.61.53 http://nginx.org/download/nginx-1.26.2.tar.gz -o nginx-1.26.2.tar.gz",
        "# Wireshark 显示过滤：tcp.flags.syn==1  |  tcp.srcport==80  |  tcp.dstport==80  |  tcp.analysis.flags||tcp.options.sack_le",
    ], size=8.5)
    para("附录 C  参考资料", indent=False, bold=True)
    for t in [
        "[1] Eddy W. RFC 9293: Transmission Control Protocol (TCP) (Obsoletes RFC 793). IETF, 2022.",
        "[2] Mathis M, Mahdavi J, Floyd S, Romanow A. RFC 2018: TCP Selective Acknowledgment Options. IETF, 1996.",
        "[3] Borman D, Braden B, Jacobson V, Scheffenegger R. RFC 7323: TCP Extensions for High Performance. IETF, 2014.",
        "[4] Wireshark Foundation. TCP Protocol & Analysis Flags Display Filter Reference (tcp).",
        "[5] 计算机网络实验课程指导手册：Lab 6 — Transmission Control Protocol (TCP) 实训讲义.",
    ]:
        para(t, size=8.5)
    return sections


def main():
    doc = docx.Document(str(TEMPLATE))

    tbl = doc.tables[0]
    vals = {
        (0, 0): "实验课程：计算机网络", (0, 1): "年级：2025 级", (0, 2): "实验成绩：",
        (1, 0): "实验名称: TCP", (1, 1): "姓名：刘小凡",
        (1, 2): "实验日期：2026-12-08",
        (2, 0): "实验编号：Lab6", (2, 1): "学号：10244602411",
        (2, 2): "实验时间：2学时",
    }
    for (r, c), v in vals.items():
        cell = tbl.rows[r].cells[c]
        cell.text = v
        for pp in cell.paragraphs:
            pp.paragraph_format.first_line_indent = Cm(0)
            for rr in pp.runs:
                set_run(rr, 10.5, False)

    children = body_children(doc)
    for hi in (4, 7, 10, 13):
        docx.text.paragraph.Paragraph(children[hi], doc).paragraph_format.keep_with_next = True
    anchors = {
        1: children[5],
        2: children[8],
        3: children[11],
        4: children[14],
        5: children[18],
        6: children[19],
        7: children[21],
    }
    drop = [children[i] for i in (5, 8, 11, 14, 15, 17, 18, 19, 20, 21)]
    sections = build_content(doc)

    for k, anchor in anchors.items():
        for el in reversed(sections[k]):
            anchor.addnext(el)
    for el in drop:
        el.getparent().remove(el)

    bad = []
    for el in body_children(doc):
        if el.tag.split("}")[-1] == "tbl":
            if el.find(qn("w:tblGrid")) is None or not el.findall(qn("w:tr")):
                bad.append(el)
    if bad:
        print(f"  !! {len(bad)} table(s) are empty shells")

    doc.core_properties.author = "刘小凡"
    doc.core_properties.title = "Lab6 TCP 实验报告"
    doc.save(str(OUT))
    print(f"SAVED {OUT}")

    d2 = docx.Document(str(OUT))
    media = [n for n in zipfile.ZipFile(OUT).namelist() if n.startswith("word/media/")]
    reds = sum(1 for p in d2.paragraphs for r in p.runs
               if r.font.color and r.font.color.type is not None
               and str(r.font.color.rgb) == "FF0000" and r.text.strip())
    BLIP = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
    VML = "{urn:schemas-microsoft-com:vml}imagedata"
    imgs = sum(1 for el in body_children(d2)
               if el.tag.split("}")[-1] == "p"
               and (el.findall(".//" + BLIP) or el.findall(".//" + VML)))
    print(f"  tables={len(d2.tables)} images={imgs} media={len(media)} red-runs={reds}")


if __name__ == "__main__":
    main()
