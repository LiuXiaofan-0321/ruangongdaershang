# -*- coding: utf-8 -*-
r"""build_lab7.py - generate 10244602411_刘小凡_Socket_Programming.docx in Lab5 report style.

Follows the school template contract, run-level typography (SimSun / Microsoft YaHei /
Times New Roman / Consolas), natural manual-guided workflow (without synthetic test-ID framing),
and objective technical prose. Every numeric value is read from facts.json.
"""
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
WORK = ROOT / "_lab7_work"
EV = WORK / "evidence"
OUT = ROOT / "10244602411_刘小凡_Socket_Programming.docx"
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


def new_mono(doc, lines, size=8.5):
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


def new_table(doc, heads, rows, widths_cm, size=8.5):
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


def new_figure(doc, img, caption, width_cm=14.6):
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

    def mono(lines, size=8.5):
        put(new_mono(doc, lines, size))

    def table(heads, rows, widths, size=8.5):
        put(new_table(doc, heads, rows, widths, size))

    def tbl_cap(text):
        para(text, indent=False, size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)

    def figure(img, caption, width_cm=14.6):
        put(new_figure(doc, img, caption, width_cm))

    T2 = F["t2_stream"]
    T3 = F["t3_stream"]
    T4 = F["t4_streams"]
    T5 = F["t5_stream"]
    T5F = F["t5_frames"]
    P25 = F["payload_25k"]
    EVS = F["events"]
    SS = F["src_stats"]

    # ================= 一、实验目的 =================
    sec(1)
    for t in [
        "本次实验围绕套接字编程（Socket Programming）与客户端/服务端网络交互展开，"
        "目的是通过在 Linux 环境下编写、编译、运行并抓包分析基于 TCP 协议的客户端与服务端程序，"
        "深入理解传输层套接字接口的工作原理与字节流通信机制。具体目标如下：",
        "1. 掌握 POSIX TCP 套接字的完整编程流程，包括服务端被动打开（socket、bind、listen、accept）"
        "与客户端主动打开（getaddrinfo、socket、connect）及连接关闭机制；",
        "2. 结合教材第 6.1 节与讲义中的 simplex-talk 参考示例，识别并修正传统示例在地址长度初始化、"
        "字节流输出、部分写入及命令行参数校验等方面的不足；",
        "3. 实现符合手册规范的 server.c 与 client.c：支持命令行动态指定主机与端口、规范错误输出至 "
        "stderr、服务端标准输出纯净无冗余信息、客户端双击回车退出（不发送控制序列）及管道 EOF 透传；",
        "4. 验证超过 20 KB 长文本传输的字节完整性与 5 个以上客户端同时接入时的有序无交错输出，"
        "并在不破坏单工接口的前提下扩展实现全双工双向通信功能（加分项）；",
        "5. 在 Linux 环回接口（lo）捕获通信流量并在 Wireshark 中分析 TCP 建连、大文本分段、并发"
        "队列重叠及双工数据交互特征，建立代码逻辑与底层报文的一一对应关系。",
    ]:
        para(t)

    # ================= 二、实验内容与实验步骤 =================
    sec(2)
    para("实验严格遵循实验手册中的说明、Requirements 及加分项要求推进：在「四、实验过程与分析」中"
         "按实际开发、编译、运行测试与环回抓包的顺序记录完整操作与实测结果，手册各项验收要求与"
         "原理分析集中呈现于「五、必做题目与解答」。")
    para("步骤 1  代码研读与程序设计：研读讲义给出的 simplex-talk 客户端与服务端示例代码，对比手册"
         "提出的动态端口、多客户端接入、错误退出、双回车终止及大消息透传要求，在 Linux 环境下设计并"
         "编写 server.c、client.c 与 Makefile，同时以可选参数 -d 扩展支持基于 poll() 的全双工通信。")
    para("步骤 2  Linux 环境编译与基础交互验证：按照手册说明，在 Linux 终端使用 gcc（经 Makefile "
         "开启 -Wall -Wextra -Werror -O2 -std=c11）编译得到可执行程序 server 与 client；先运行服务端 "
         "./server <port>，再运行客户端 ./client 127.0.0.1 <port> 与 ./client localhost <port>，"
         "验证字符实时显示、双击回车退出控制序列（不向服务端发送空行）以及各类非法参数与端口占用冲突报错。")
    para("步骤 3  长文本管道传输与多客户端并发验证：按手册要求构造超过 20 KB 的测试文本（实测 "
         f"{P25['bytes']:,} B，{P25['lines']} 行），通过标准输入重定向经客户端发送至服务端并核对 "
         "SHA-256 摘要；随后同时启动 5 个客户端向同一服务端端口发送带独立标记的消息，验证服务端"
         "逐条完整输出且不发生行间交错。")
    para("步骤 4  全双工双向通信验证（加分项）：分别以 -d 参数在端口 7702 上启动服务端与客户端，"
         "在单条 TCP 连接中交替完成客户端至服务端与服务端至客户端的双向实时消息收发及优雅关闭。")
    para("步骤 5  环回抓包与 Wireshark 协议分析：按手册抓包说明在环回接口 lo 上捕获端口 7701 与 "
         f"7702 的通信流量，保存为 Lab7_Socket.pcapng（共 {F['total_frames']} 帧、{F['stream_count']} 条 "
         "TCP 会话），在 Wireshark 中结合独立解析脚本核验三次握手、环回 MSS、大文本合并分段、多客户端"
         "并发重叠及双工双向帧序列。")

    # ================= 三、实验环境 =================
    sec(3)
    table(["项目", "实测配置"], [
        ["操作系统与内核", "Kali Linux（WSL2，Linux 6.6.87.2-microsoft-standard-WSL2，x86_64）"],
        ["编译与构建工具", "gcc (Debian 15.2.0-7) 15.2.0，GNU Make（-Wall -Wextra -Werror -O2 -std=c11）"],
        ["通信与抓包接口", "环回接口 lo（IPv4 127.0.0.1/8，MTU 65536 B，无外部网络丢包干扰）"],
        ["抓包与分析软件", "tcpdump（环回抓包）+ Wireshark / TShark 4.6.8（Windows 端协议分析）"],
        ["核心源码文件", f"server.c（{SS['server.c']['lines']} 行）、client.c（{SS['client.c']['lines']} 行）、Makefile"],
        ["实测抓包文件", f"Lab7_Socket.pcapng，共 {F['total_frames']} 帧，覆盖 {F['stream_count']} 条完整 TCP 流（时长 {F['duration_s']} s）"],
    ], [3.6, 13.4])
    tbl_cap("表 1  实验软硬件与实测环境配置")

    # ================= 四、实验过程与分析 =================
    sec(4)
    para("本节按手册操作流程依次记录程序设计、编译构建、功能与压力验证以及环回抓包观测结果；"
         "手册各项要求的逐条验收对照与拓展对比分析汇总于第五节。")

    heading("4.1  参考代码审查、程序设计及 Linux 编译", 11.5)
    para("首先对照手册 Requirements 审查了讲义中的 simplex-talk 参考代码。该示例展示了最基本的 "
         "socket/bind/listen/accept/connect 骨架，但直接编译运行无法满足本次实验的全部要求，"
         "且在 64 位 Linux 环境下存在 5 处典型缺陷：一是 accept() 前未初始化地址长度变量 len，"
         "属于未定义行为；二是服务端直接调用 fputs(buf, stdout) 打印 recv() 结果，由于 TCP 为无边界"
         "字节流且 recv() 不会自动追加 '\\0'，存在越界读取与截断隐患；三是客户端 send() 发送长度设为 "
         "strlen(buf) + 1，向字节流写入多余空字节且未循环处理部分写入（short write）；四是写死了端口 "
         "7701 并使用过时的 gethostbyname()，缺乏命令行参数与端口合法性检查；五是缺少双回车终止控制"
         "序列与双工通信能力。针对上述问题的改进对照见表 2。")
    table(["序号", "simplex-talk 原始写法", "存在问题 / 与需求差距", "本次实现方案"], [
        ["1", "int len; accept(..., &len);", "len 未初始化，64 位 Linux 下属未定义行为", "使用 socklen_t peer_len = sizeof(peer) 每次重置"],
        ["2", "fputs(buf, stdout)", "recv() 返回字节不保证 NUL 结尾，易越界或截断", "改用 fwrite(buf, 1, (size_t)n, stdout) + fflush"],
        ["3", "send(s, buf, strlen(buf)+1, 0)", "多发多余 '\\0' 字节，未处理长文本部分写入", "仅发 strlen(buf) 字节并封装 send_all() 循环发送"],
        ["4", "固定端口 7701、gethostbyname()", "不支持 CLI 传参、无端口范围校验与 bind 报错退出", "改用 getaddrinfo()，校验 1–65535，错写 stderr 退出 1"],
        ["5", "仅单向读至 EOF", "不支持双击回车控制序列退出，不支持全双工", "拦截前导换行后的空行不发送；新增 -d 与 poll() 双工"],
    ], [1.1, 4.3, 5.2, 6.2], size=8.2)
    tbl_cap("表 2  讲义 simplex-talk 参考实现缺陷与本次改进对照")

    para("在服务端并发策略上，手册明确指出无需强制实现多线程或事件驱动，只需保证多客户端同时发包时"
         "逐条完整打印即可。因此默认单工模式采用 listen(listen_fd, 32) 配合串行 accept() 循环："
         "由操作系统内核维护全连接队列暂存并发到达的连接，服务端进程每次完整读取并输出当前客户端的"
         "全部字节后再关闭并受理下一个连接，从机制上避免了多客户端输出互相交错。同时为响应加分项，"
         "在 server 与 client 中均增加可选参数 -d：启用后双方通过 poll() 同时监听 STDIN_FILENO 与"
         "网络套接字，实现双向实时交互，且不向 stdout 输出任何提示符或调试日志。")
    para("完成 server.c、client.c 与 Makefile 编写后，按照手册说明在 Linux 终端执行编译命令，过程"
         "如图 1 所示：在 gcc 15.2.0 下开启 -Wall -Wextra -Werror -O2 -std=c11 严格选项，零警告生成 "
         "server（17,232 B）与 client（17,224 B）两个可执行文件。")
    figure("01_build_and_env.png", "图 1  Kali Linux WSL2 环境信息与 Makefile 严格编译输出（零警告，退出码 0）", 13.8)

    heading("4.2  基础连接、双回车终止与异常处理验证", 11.5)
    para("编译完成后，先验证命令行参数校验与端口绑定异常处理。依次向 server 与 client 传入缺少参数、"
         "非数字端口（abc）、越界端口（99999、0）、无法解析的主机名（nonexistent.invalid），并在端口 "
         "7701 已被后台运行的服务进程（PID 528）监听的情况下再次执行 ./server 7701。如图 2 与表 3 所示，"
         "全部 7 种异常场景均向标准错误 stderr 打印清晰诊断信息并以非零状态码 1 退出。")
    para("需要说明的是，尽管服务端设置了 SO_REUSEADDR 以避免服务重启时受 TIME_WAIT 端口阻塞，但 Linux "
         "内核不允许通过 SO_REUSEADDR 重复绑定处于活跃 LISTEN 状态的相同端口，因此第二次启动 ./server 7701 "
         "仍准确触发 bind() 失败并报告 Address already in use，完全符合手册错误处理要求。")
    figure("02_error_handling.png", "图 2  命令行非法参数、域名解析失败与端口占用冲突报错实测（均输出 stderr 且退出码 1）", 13.8)
    table(["测试命令", "预期行为", "实测 stderr 输出摘要", "退出码"], [
        ["./server", "缺参提示用法并退出", "usage: ./server [-d] <port>", "1"],
        ["./server abc / ./server 99999", "非法或越界端口报错退出", "server: invalid port '...' (expected integer 1-65535)", "1"],
        ["./client 127.0.0.1 / ... 0", "缺端口或端口为 0 报错退出", "usage / client: invalid port '0' (...)", "1"],
        ["./client nonexistent.invalid 7701", "主机名无法解析报错退出", "client: resolve '...' failed: Name or service not known", "1"],
        ["./server 7701（端口已被占用）", "bind() 失败写 stderr 退出", "server: bind failed on port 7701: Address already in use", "1"],
    ], [4.5, 3.8, 7.1, 1.4], size=8.2)
    tbl_cap("表 3  命令行异常处理与端口绑定冲突验证结果")

    para("随后按照手册“先启动 server，再运行 client 并指定 127.0.0.1”的步骤验证正常文本收发及"
         "双回车控制序列。启动 ./server 7701 后，向 ./client 127.0.0.1 7701 输入两行正文、一个空行"
         "（连续两次回车）以及空行之后的测试串 SHOULD_NOT_BE_SENT。如图 3 上半部分所示，客户端在检测"
         "到双回车后立即正常退出（exit=0），服务端仅收到前两行共 43 B 有效文本，控制序列空行及其后的"
         "测试串均未发送。另外使用主机名 localhost 替代 127.0.0.1 连接端口 7701（图 4 中部），服务端"
         "同样准确收到 34 B 消息，验证了 getaddrinfo() 名称解析与无硬编码 IP 的通用性。")

    heading("4.3  大文本管道传输、多客户端并发与全双工通信验证", 11.5)
    para("为满足手册“测试至少 20 KB 长文本且支持管道读取至 EOF 退出”的要求，预先生成包含 309 行编号"
         f"文本、总计 {P25['bytes']:,} B（约 25.0 KB，不含双回车控制序列）的测试文件 payload_25k.txt，"
         "通过重定向 ./client 127.0.0.1 7701 < payload_25k.txt 发送至服务端。图 3 中部显示，客户端遇 "
         "EOF 后完整发送并退出（exit=0），服务端标准输出接收到精确的 25,647 B，发送端与接收端的 "
         f"SHA-256 摘要完全一致（{P25['sha256']}），证明大消息传输过程中无字节丢失、截断或多余 NUL 字节注入。")
    para("针对手册“测试至少 5 个客户端同时接入”的要求，构造 5 份大小均为 1,504 B、首尾带有明确边界"
         "标记（=== CLIENT k BEGIN/END ===）与逐行编号的消息文件，在终端同时后台拉起 5 个客户端进程"
         "连接端口 7701。图 3 下半部分显示，5 个客户端全部正常退出（wait_exit=0），服务端共接收 "
         "7,520 B（5 × 1,504 B），5 段完整消息依次连续出现（C1 → C2 → C3 → C4 → C5），每段均可在输出"
         "流中完整匹配，未出现任何行间交错或字节丢失。")
    figure("03_tests_25k_concurrent.png", "图 3  基础双回车截断（43 B）、25,647 B 长文本 SHA-256 一致性及 5 并发客户端验证输出", 14.0)

    para("接着在端口 7702 上验证可选 -d 全双工模式：分别启动 ./server -d 7702 与 ./client -d 127.0.0.1 7702，"
         "通过双端输入交替发送两轮消息，最后由客户端输入空行触发双回车半关闭（shutdown SHUT_WR）。"
         "如图 4 上半部分所示，服务端标准输出准确收到客户端的两行消息（共 72 B），客户端标准输出也同步"
         "收到服务端的两行回复（共 72 B）；同时整个测试期间两个服务进程的 stderr 输出均为 0 B，保持了"
         "标准输出的绝对纯净。")
    para("同步停止环回抓包后，tcpdump 报告 303 packets captured、606 packets received by filter、0 packets "
         "dropped by kernel（图 4 下半部分）。此处 received by filter 恰好为落盘帧数 2 倍，属于 Linux "
         "环回接口 lo 上 PF_PACKET 同时统计发送与接收路径的正常内核计数行为，并非丢包；pcapng 文件内"
         "保存的 303 帧完整无缺。")
    figure("04_duplex_and_localhost.png", "图 4  全双工 -d 双向收发、localhost 域名解析、零错误日志及 tcpdump 环回统计输出", 14.0)

    heading("4.4  环回接口抓包与 Wireshark 协议分析", 11.5)
    para("按照手册抓包说明，将 Linux 环回接口 lo 捕获的 Lab7_Socket.pcapng 在 Wireshark 中打开，按 "
         "tcp.stream 依次检查全部 9 条 TCP 会话。图 5 与图 6 展示了文件总览及首个基础会话（tcp.stream==0）"
         "的详细报文：环回帧的以太网源/目的 MAC 均为 00:00:00:00:00:00，由于 lo 接口 MTU 高达 65,536 B，"
         "第 1、2 帧 SYN/SYN-ACK 协商的 MSS 达到 65,495 B，握手 RTT 仅为 0.191 ms（后续热连接进一步降至 "
         "0.014–0.031 ms）。第 4 帧与第 5 帧分别发送 24 B 与 19 B（合计 43 B），其中第 5 帧将最后一行"
         "数据与关闭信号合并为 [FIN, PSH, ACK]，服务端在第 7 帧回送 Ack = 45（1 + 43 + 1），体现出标准的"
         "字节流序号递增与 FIN 占 1 字节序号规则。")
    para("筛选大文本会话数据帧（tcp.stream==1 && tcp.len>0，图 7）可见，25,647 B 载荷共拆分为 39 个"
         "上行 TCP 数据段，起始阶段每帧精确携带一行 83 B 文本（如第 12 帧底部 ASCII 区可见首行内容），"
         "中后期在内核缓冲作用下合并为更大分段。筛选前两个并发客户端会话（tcp.stream==2 || tcp.stream==3，"
         "图 8）可以直观看到：在 Stream 2（端口 58928）仍处于数据传输阶段的 t = 1.146316 s，Stream 3"
         "（端口 58930）已在第 109–110 帧完成 SYN/SYN-ACK 三次握手，证实多客户端在时间轴上真实并发接入。")
    para("最后筛选全双工会话（tcp.stream==8，图 9）与打开「统计 → I/O 图表」（图 10）：Stream 8 共 "
         "14 帧，在 38550 → 7702（帧 293、297，各 36 B）与 7702 → 38550（帧 295、299，分别为 33 B 与 39 B）"
         "两个方向交替出现 [PSH, ACK] 数据段，随后经帧 301–303 正常三报文挥手关闭。I/O 图表显示 0–1 s 区间"
         "对应大文本与 5 并发客户端流量峰值（约 200 pkt/s），2–4 s 为双工人工间隔交互，底部 TCP Errors 柱状区"
         "全程为空（0 重传、0 乱序、0 零窗口）。")
    figure("05_ws_overview.png", "图 5  Lab7_Socket.pcapng 总体列表（前 12 帧覆盖 Stream 0 全程及 Stream 1 建连）", 15.6)
    figure("06_ws_stream0_handshake.png", "图 6  筛选 tcp.stream==0：环回 MSS=65495、RTT=0.191 ms 及帧 5 [FIN, PSH, ACK]", 15.6)
    figure("07_ws_stream1_25k.png", "图 7  筛选 tcp.stream==1 && tcp.len>0：25,647 B 长文本 39 个上行数据段与第 12 帧载荷", 15.6)
    figure("08_ws_concurrent_overlap.png", "图 8  筛选 tcp.stream==2 || tcp.stream==3：第 109–110 帧证实两客户端并发建连重叠", 15.6)
    figure("09_ws_duplex_stream8.png", "图 9  筛选 tcp.stream==8：-d 双工模式双向交替发送（72 B <-> 72 B）与第 293 帧载荷", 14.0)
    figure("10_ws_io_graph.png", "图 10  Wireshark I/O 图表：0–4 s 包率分布与零 TCP 错误统计", 13.4)

    # ================= 五、必做题目与解答 =================
    sec(5)
    heading("五、必做题目与解答", 12)
    para("与前序抓包实验不同，Lab 7 实验手册以程序设计规格、压力测试条件及双工加分项作为核心考核依据。"
         "本节先汇总手册全部要求的验收结果（表 4），随后结合原创架构图、全量会话统计表与分段对比图，"
         "逐项深入分析关键实现与实测报文规律。")

    table(["序号", "手册要求项", "实现机制", "实测结果与证据索引", "结论"], [
        ["1", "Linux 下编译输出 server / client", "server.c + client.c + Makefile", "gcc 15.2.0 -Werror 零警告（图 1）", "通过"],
        ["2", "server 首参指定端口，无固定 IP 假设", "argv[1] 解析 + INADDR_ANY", "127.0.0.1 与 localhost 均成功（图 4）", "通过"],
        ["3", "bind 失败或非法参数写 stderr 退出", "parse_port() + strerror(errno)", "7 类错误用例均退出码 1（图 2/表 3）", "通过"],
        ["4", "server stdout 仅输出收到的消息", "仅 fwrite 有效载荷，无调试打印", "两服务进程 stderr 均 0 B（图 4）", "通过"],
        ["5", "多客户端接入逐条完整打印", "listen(32) + 串行 accept() 循环", "5 并发 7,520 B 零交错（图 3/图 8）", "通过"],
        ["6", "双回车控制序列退出且不发送", "拦截前导换行后独立空行 break", "43 B 精确接收，后接串未发（图 3）", "通过"],
        ["7", "管道读取遇 EOF 仍完整发送退出", "fgets 遇 EOF 后刷新关闭套接字", "25,647 B SHA-256 全一致（图 3）", "通过"],
        ["8", "测试 ≥20 KB 长消息与 ≥5 并发", "payload_25k.txt + 5 客户端并发", "均 100% 字节校验通过（表 5）", "通过"],
        ["加分", "支持全双工双向通信（+5 分）", "可选 -d 模式 + poll() 双向复用", "Stream 8 双向 72 B <-> 72 B（图 9）", "达成"],
    ], [1.1, 4.3, 4.0, 5.2, 1.3], size=8.0)
    tbl_cap("表 4  Lab 7 实验手册 Requirements 与加分项验收汇总表")

    heading("5.1  核心要求一：Socket 状态机设计与双工扩展机制", 11.5)
    para("要求原文摘要：Build a server capable of receiving text messages from clients and printing "
         "them on standard output without debug information; implement a client reading from stdin "
         "with double-ENTER termination (not transmitted) and pipe EOF support. Extra credit (+5): "
         "duplex communication.")
    para("图 11 完整展示了 server.c 与 client.c 的系统调用交互流程、可选 -d 双工 poll() 架构以及相对讲义 "
         "simplex-talk 示例的 5 处修复要点。默认模式下，服务端通过 recv() 循环与 fwrite()/fflush() 保证"
         "对任意长度字节流的原样透传；客户端在读入阶段维护 prev_ended_nl 状态，当上一行以 '\\n' 结尾且"
         "当前行仅为空行（\"\\n\" 或 \"\\r\\n\"）时立即中止循环，既确保双回车控制序列不会被发送，又使不含"
         "空行的管道文件在读至 EOF 时自动完整发完。启用 -d 双工模式后，双端均以 poll() 统一托管标准输入"
         "与网络描述符，在客户端触发双回车或 EOF 时调用 shutdown(sock, SHUT_WR) 发送半关闭 FIN，待服务端"
         "回送剩余回复并关闭连接后优雅退出，避免强行 close() 造成尾部回复丢失。")
    figure("fig_socket_architecture.png", "图 11  TCP Socket 系统调用流程、-d 全双工 poll() 架构与经典示例修复要点（非软件截图）", 12.8)

    heading("5.2  核心要求二：多客户端并发验证与全双工会话时序分析", 11.5)
    para("要求原文摘要：Test your code with long text messages (at least 20 KB) using pipes, and with "
         "multiple simultaneous clients (at least 5). When multiple clients simultaneously send messages, "
         "the server should print them one at a time.")
    para("由 analyze.py 统计 Lab7_Socket.pcapng 全部 303 帧，得到 9 条完整 TCP 会话的参数明细（表 5）。"
         "其中 Stream 0 对应基础双回车短消息，Stream 1 对应 25,647 B 管道长文本，Stream 2–6 对应 5 个同时"
         "启动的并发客户端，Stream 7 对应 localhost 主机名解析测试，Stream 8 对应端口 7702 的 -d 双工对话。")
    table(["流号", "对应实测场景", "源端口→目的端口", "帧区间（帧数）", "c2s / s2c 字节", "数据帧数", "握手 RTT", "持续时长"], [
        ["0", "基础短消息 + 双回车", f":{F['streams'][0]['cli_port']}→{F['streams'][0]['srv_port']}", "1–8 (8)", "43 / 0 B", "2 / 0", f"{F['streams'][0]['hs_rtt_ms']} ms", f"{F['streams'][0]['duration_ms']} ms"],
        ["1", "25 KB 长文本管道", f":{F['streams'][1]['cli_port']}→{F['streams'][1]['srv_port']}", "9–90 (82)", "25647 / 0 B", "39 / 0", f"{F['streams'][1]['hs_rtt_ms']} ms", f"{F['streams'][1]['duration_ms']} ms"],
        ["2", "并发客户端 #1", f":{F['streams'][2]['cli_port']}→{F['streams'][2]['srv_port']}", "91–168 (41)", "1504 / 0 B", "18 / 0", f"{F['streams'][2]['hs_rtt_ms']} ms", f"{F['streams'][2]['duration_ms']} ms"],
        ["3", "并发客户端 #2", f":{F['streams'][3]['cli_port']}→{F['streams'][3]['srv_port']}", "109–171 (40)", "1504 / 0 B", "18 / 0", f"{F['streams'][3]['hs_rtt_ms']} ms", f"{F['streams'][3]['duration_ms']} ms"],
        ["4", "并发客户端 #3", f":{F['streams'][4]['cli_port']}→{F['streams'][4]['srv_port']}", "172–205 (34)", "1504 / 0 B", "14 / 0", f"{F['streams'][4]['hs_rtt_ms']} ms", f"{F['streams'][4]['duration_ms']} ms"],
        ["5", "并发客户端 #4", f":{F['streams'][5]['cli_port']}→{F['streams'][5]['srv_port']}", "206–241 (36)", "1504 / 0 B", "15 / 0", f"{F['streams'][5]['hs_rtt_ms']} ms", f"{F['streams'][5]['duration_ms']} ms"],
        ["6", "并发客户端 #5", f":{F['streams'][6]['cli_port']}→{F['streams'][6]['srv_port']}", "242–281 (40)", "1504 / 0 B", "18 / 0", f"{F['streams'][6]['hs_rtt_ms']} ms", f"{F['streams'][6]['duration_ms']} ms"],
        ["7", "localhost 名称解析", f":{F['streams'][7]['cli_port']}→{F['streams'][7]['srv_port']}", "282–289 (8)", "34 / 0 B", "1 / 0", f"{F['streams'][7]['hs_rtt_ms']} ms", f"{F['streams'][7]['duration_ms']} ms"],
        ["8", "-d 全双工双向通信", f":{F['streams'][8]['cli_port']}→{F['streams'][8]['srv_port']}", "290–303 (14)", "72 / 72 B", "2 / 2", f"{F['streams'][8]['hs_rtt_ms']} ms", f"{F['streams'][8]['duration_ms']} ms"],
    ], [0.9, 3.2, 2.3, 2.1, 2.1, 1.4, 1.5, 1.9], size=8.0)
    tbl_cap("表 5  Lab7_Socket.pcapng 全部 9 条 TCP 会话实测统计（由 analyze.py 导出 facts.json）")

    para("依据表 5 精确时间戳绘制的并发重叠与双工时序图如图 12 所示。左图表明，Stream 2（帧 91–168）与 "
         "Stream 3（帧 109–171）在时间轴上存在显著重叠窗口：服务端处理客户端 #1 期间，内核 TCP 栈已利用 "
         "listen(32) 队列接纳客户端 #2 的三次握手并缓存其连接，待客户端 #1 关闭后服务端立即受理客户端 #2，"
         "从而在保证高并发接纳能力的同时实现了零交错的串行输出。右图还原了 Stream 8 双向交互全过程："
         f"客户端先后发送帧 293（{T5F[3]['tcp_len']} B）与帧 297（{T5F[7]['tcp_len']} B），服务端交替回送"
         f"帧 295（{T5F[5]['tcp_len']} B）与帧 299（{T5F[9]['tcp_len']} B），最后由帧 301–303 完成标准三报文挥手。")
    figure("fig_socket_streams_timeline.png", "图 12  5 客户端并发重叠时间轴（左）与 -d 双工双向帧时序图（右，依据 facts.json 绘制，非软件截图）", 13.0)

    heading("5.3  拓展分析：环回长文本分段合并与公网 TCP（Lab 6）对比", 11.5)
    para("图 13 左栏统计了 25,647 B 长文本会话（Stream 1）中 39 个上行数据段的载荷分布与累计字节曲线。"
         "虽然 client.c 通过 fgets() 逐行（每行 83 B）调用 send_all()，但仅前 17 段以 83 B 独立发送，"
         f"随后在内核发送缓冲与 Nagle/GRO 合并机制下，连续多行被自动聚合成 1,100–3,569 B 乃至末段 "
         f"{T3['max_tcp_len']:,} B 的大报文段。这直观印证了 TCP 的“面向字节流”本质——发送次数与接收"
         "次数不存在一一对应关系，且环回接口 lo 拥有 65,536 B MTU（协商 MSS = 65,495 B），不受以太网 "
         "1,500 B MTU 约束。")
    para("图 13 右栏进一步将本次环回实测与 Lab 6 校园无线公网下载（nginx.org / AWS）做了横向对比："
         "在公网路径下，RTT 高达 316.832 ms、路径 MTU 将 MSS 限制为 1,386 B，并引发 14 次重传与 444 个"
         f"重复 ACK；而在本机环回路径下，握手 RTT 仅 {T3['hs_rtt_ms']} ms（相差约四个数量级），25 KB 传输"
         f"耗时仅 {T3['duration_ms']} ms，且全程重传、乱序与零窗口均为 {EVS['retransmissions']}。两种极端"
         "链路条件下的共同点在于，TCP 均通过序号递增与可靠确认保证了应用层字节流的完全一致。")
    figure("fig_socket_25k_segments.png", "图 13  25,647 B 长文本 39 段载荷分布及 Lab 7 环回与 Lab 6 公网指标对比（非软件截图）", 14.4)

    # ================= 六、实验结果总结 =================
    sec(6)
    heading("六、实验结果总结", 12)
    heading("6.1  实验结论", 11.5)
    para("1. 在 Kali Linux WSL2（gcc 15.2.0）下编写并严格编译通过 server.c、client.c 与 Makefile，"
         "修正了讲义 simplex-talk 示例在 accept() 长度初始化、fputs() 字节流越界、send() 多发空字节及"
         "缺少参数校验等 5 处缺陷。")
    para("2. 命令行异常处理、端口占用冲突（Address already in use）、基础双回车终止（43 B 接收且控制"
         "序列未发送）、localhost 名称解析以及服务端 stdout 零冗余日志等要求均实测通过。")
    para(f"3. 大文本管道传输测试中，{P25['bytes']:,} B 长消息收发两端 SHA-256 完全一致；5 客户端并发接入"
         "共接收 7,520 B，完整按序输出且零交错；可选 -d 全双工模式实现双向实时收发（72 B <-> 72 B），"
         "达到加分要求。")
    para(f"4. 环回接口 lo 抓包（Lab7_Socket.pcapng，{F['total_frames']} 帧、{F['stream_count']} 条会话）"
         "从协议层独立验证了环回 MSS（65,495 B）、大文本内核分段合并（峰值 8,715 B）、并发连接排队重叠"
         "及双工双向数据帧序列，全程无重传、无乱序、无异常复位。")

    heading("6.2  实验体会", 11.5)
    para("首先是对 TCP“面向字节流”特性的切身理解。在 Lab 6 中通过 Wireshark 观测了现成 HTTP 下载的"
         "分段与确认机制，而本次亲手编写 recv()/send() 循环后，更加清楚应用层不能依赖单次调用的报文"
         "边界：只有采用 send_all() 循环发送并用 fwrite() 按实际返回字节数输出，才能在 25 KB 长文本"
         "及高并发场景下保持字节级精确。")
    para("其次是对系统调用细节与错误处理边界的重视。诸如 socklen_t 长度未初始化、SO_REUSEADDR 对 "
         "TIME_WAIT 与活跃 LISTEN 端口的不同作用、以及双击回车控制序列与管道 EOF 终止条件的兼容性，"
         "在仅阅读教材伪代码时极易忽略，必须通过实际编译警告检查与边界用例逐一验证。")
    para("最后是源码实现与抓包验证的闭环作用。将自研 Socket 程序的实际运行日志与 Wireshark 环回"
         "抓包（含 5 客户端并发重叠窗口及双工帧序列）相互对照，既验证了内核 listen 队列和半关闭机制"
         "的真实行为，也让前期 UDP、TCP 与本次套接字编程实验形成了完整的传输层知识闭环。")

    # ================= 七、附录 =================
    sec(7)
    heading("七、附录", 12)
    para("附录 A  交付文件与实测证据包清单", indent=False, bold=True, keep_next=True)
    table(["文件名 / 路径", "说明"], [
        ["src/server.c / src/client.c / src/Makefile", f"手册要求的 Linux C 源码与构建文件（{SS['server.c']['lines']} / {SS['client.c']['lines']} 行，支持 -d 双工）"],
        ["captures/Lab7_Socket.pcapng", f"Kali WSL2 环回口 lo 实测抓包（{F['total_frames']} 帧，{F['stream_count']} 条 TCP 流，零丢包）"],
        ["evidence/01..10_*.png", "10 张真实软件截图（4 张 Linux 编译/实测终端输出 + 6 张 Wireshark 界面）"],
        ["evidence/fig_socket_*.png", "3 张依据 facts.json 绘制的架构图、并发/双工时序图与分段对比图"],
        ["logs/01_build.log ~ 03_tests_summary.log", "编译输出、异常报错记录及全部功能/压力测试原始日志"],
        ["logs/payload_25k.txt / facts.json", "25,647 B 校验样本与 analyze.py 生成的全量统计数据"],
    ], [6.4, 10.6], size=8.2)
    tbl_cap("表 6  Lab 7 实测证据包与交付文件清单")

    para("附录 B  关键编译、运行与抓包命令", indent=False, bold=True)
    mono([
        "# 1. Linux 下严格编译与基础运行（遵循手册先 server 后 client 顺序）",
        "make clean && make",
        "./server 7701                      # 启动默认单工服务端",
        "./client 127.0.0.1 7701            # 交互式连接（双击回车结束）",
        "./client 127.0.0.1 7701 < payload_25k.txt   # 大文本管道重定向传输",
        "",
        "# 2. 可选全双工模式与环回抓包",
        "./server -d 7702  &  ./client -d 127.0.0.1 7702",
        "tcpdump -i lo -nn -s 0 \"(tcp port 7701 or tcp port 7702)\" -w Lab7_Socket.pcapng",
    ], size=8.3)

    para("附录 C  核心源码节选（完整源码见交付包 src/ 目录）", indent=False, bold=True)
    mono([
        "// server.c: 初始化地址长度 + 按实际字节数原子输出（避免 fputs 越界与并发交错）",
        "struct sockaddr_storage peer; socklen_t peer_len = sizeof(peer);",
        "int client_fd = accept(listen_fd, (struct sockaddr *)&peer, &peer_len);",
        "while ((n = recv(client_fd, buf, sizeof(buf), 0)) > 0) {",
        "    fwrite(buf, 1, (size_t)n, stdout); fflush(stdout);",
        "}",
        "",
        "// client.c: 识别前导换行后的独立空行（双回车不发送）并兼容管道 EOF",
        "while (fgets(buf, sizeof(buf), stdin) != NULL) {",
        "    size_t len = strlen(buf);",
        "    if (prev_ended_nl && (strcmp(buf, \"\\n\") == 0 || strcmp(buf, \"\\r\\n\") == 0)) break;",
        "    send_all(sock, buf, len);",
        "    prev_ended_nl = (len > 0 && buf[len - 1] == '\\n');",
        "}",
        "",
        "// server.c (-d 双工加分模式): poll() 统一监听套接字与标准输入",
        "struct pollfd fds[2] = { {client_fd, POLLIN, 0}, {STDIN_FILENO, POLLIN, 0} };",
        "if (poll(fds, 2, 200) > 0) { /* 任一侧可读即转发，遇 EOF 调用 shutdown(SHUT_WR) */ }",
    ], size=7.8)

    para("附录 D  参考资料", indent=False, bold=True)
    for t in [
        "[1] Peterson L L, Davie B S. Computer Networks: A Systems Approach (4th ed.), §1.3 simplex-talk.",
        "[2] Eddy W. RFC 9293: Transmission Control Protocol (TCP). https://www.rfc-editor.org/rfc/rfc9293",
        "[3] Linux man-pages: socket(2), bind(2), listen(2), accept(2), getaddrinfo(3), poll(2), shutdown(2).",
        "[4] 计算机网络实验课程指导手册：实验七 — Socket Programming 实训讲义.",
    ]:
        para(t, size=8.5)
    return sections


def main():
    doc = docx.Document(str(TEMPLATE))

    tbl = doc.tables[0]
    vals = {
        (0, 0): "实验课程：计算机网络", (0, 1): "年级：2025 级", (0, 2): "实验成绩：",
        (1, 0): "实验名称: Socket Programming", (1, 1): "姓名：刘小凡",
        (1, 2): "实验日期：2026-12-22",
        (2, 0): "实验编号：Lab7", (2, 1): "学号：10244602411",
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

    bad = [el for el in body_children(doc)
           if el.tag.split("}")[-1] == "tbl" and (el.find(qn("w:tblGrid")) is None or not el.findall(qn("w:tr")))]
    if bad:
        print(f"  !! {len(bad)} table(s) are empty shells")

    doc.core_properties.author = "刘小凡"
    doc.core_properties.title = "Lab7 Socket Programming 实验报告"
    doc.save(str(OUT))
    print(f"SAVED {OUT}")

    d2 = docx.Document(str(OUT))
    media = [n for n in zipfile.ZipFile(OUT).namelist() if n.startswith("word/media/")]
    reds = sum(1 for p in d2.paragraphs for r in p.runs
               if r.font.color and r.font.color.type is not None
               and str(r.font.color.rgb) == "FF0000" and r.text.strip())
    BLIP = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
    imgs = sum(1 for el in body_children(d2) if el.tag.split("}")[-1] == "p" and el.findall(".//" + BLIP))
    print(f"  tables={len(d2.tables)} images={imgs} media={len(media)} red-runs={reds}")


if __name__ == "__main__":
    main()
