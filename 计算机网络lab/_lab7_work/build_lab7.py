# -*- coding: utf-8 -*-
r"""build_lab7.py - generate 10244602411_刘小凡_Socket_Programming.docx from template.docx + facts.json."""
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
        p.paragraph_format.left_indent = Cm(0.45)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.06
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
                e.set(qn("w:w"), "68")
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
                pp.paragraph_format.line_spacing = 1.06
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

    def mono(lines, size=8.5):
        put(new_mono(doc, lines, size))

    def table(heads, rows, widths, size=8.5):
        put(new_table(doc, heads, rows, widths, size))

    def figure(img, caption, width_cm=14.4):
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
    para(
        "前两次实验一直在 Wireshark 里从旁观者视角拆解 UDP 和 TCP 报文。到了 Lab 7，角色终于反过来了——"
        "要自己在 Linux 下用 C 语言调用 POSIX Socket 接口，亲手把客户端和服务端写出来跑通，再用抓包工具回头校验自己写出的流量到底规不规矩。"
        "结合手册要求，本次实验定下四个具体目标："
    )
    for t in [
        "1. 掌握 TCP 套接字被动打开（socket → bind → listen → accept）与主动打开（getaddrinfo → socket → connect）的完整生命周期及错误处理；",
        "2. 排查讲义经典 simplex-talk 示例代码里的常见工程缺陷（未初始化长度、fputs 越界截断、短写、缺少参数校验等），写出严格按字节流收发的 server.c 与 client.c；",
        "3. 实现交互式双击回车结束（不发送控制序列）、管道文件 EOF 完整透传、超过 20 KB 长消息校验以及至少 5 个客户端同时接入时的有序无交错输出；",
        "4. 在不影响默认单工标准输出纯净度的前提下，扩展可选 -d 全双工模式（对应 +5 加分项），并结合环回接口抓包观测并发重叠、大段合并与双向时序。"
    ]:
        para(t)

    # ================= 二、实验内容与实验步骤 =================
    sec(2)
    heading("1. 套接字接口与无边界字节流特性", size=11)
    para(
        "TCP 套接字对外呈现的是一条可靠的双向字节流，而不是一帧一帧的消息信封。客户端调用一次 send() 发出 24 B 或 25 KB，"
        "内核既可能拆成好几个 TCP 段，也可能把连续几行写操作合并成一个大段再投递给对端 recv()。"
        "所以服务端千万不能指望一次 recv() 刚好拿到一整行，更不能假设收到的数据末尾自动带字符串结束符 '\\0'。"
    )
    para(
        "连接建立侧，服务端需要 bind() 到 INADDR_ANY 与命令行指定端口，再调用 listen() 通知内核维护半连接与全连接队列。"
        "手册明确说过不需要强制上多线程或事件驱动，只要并发来的消息能逐条完整打印就行。实际上串行 accept() 循环反而更稳妥："
        "内核队列负责帮还没轮到的客户端完成三次握手并暂时排队，进程一次专注读完一个连接并写入 stdout，天然不会出现多客户端行间穿插。"
    )
    heading("2. 讲义 simplex-talk 的 5 处隐患与改进方案", size=11)
    para(
        "动手写代码前把手册附的 Peterson & Davie 经典 simplex-talk 示例通读了一遍。放进 2025 年的 Linux gcc 15 环境里，"
        "直接照抄其实藏着不少坑：最典型的是 accept() 前没有初始化 int len，在 64 位系统上属于未定义行为；"
        "服务端收完包直接调 fputs(buf, stdout)，既可能越界读出脏内存，又会在遇到空字节时提前截断。"
        "下表总结了这次动手修复的全部 5 处问题，图 2-1 给出了整体调用架构。"
    )
    table(
        ["隐患编号", "讲义 simplex-talk 原写法", "实际风险 / 不满足要求之处", "本次实现中的修复做法"],
        [
            ["缺陷 1", "int len; accept(..., &len);", "未初始化地址长度，64 位 Linux 下易触发 EINVAL 或越界", "socklen_t peer_len = sizeof(peer); 每次 accept 前重置"],
            ["缺陷 2", "fputs(buf, stdout) 输出 recv 结果", "recv() 不补 '\\0'，存在越界打印或遇空字节截断风险", "改用 fwrite(buf, 1, (size_t)n, stdout) + fflush(stdout)"],
            ["缺陷 3", "len = strlen(buf) + 1; send(...)", "往字节流硬塞多余 NUL 字节，且未处理 send 部分写入", "只发 strlen(buf) 有效字节，并封装 send_all() 循环写完"],
            ["缺陷 4", "gethostbyname() 与写死端口 7701", "接口已过时，无 CLI 参数、端口范围及 bind 失败校验", "改用 getaddrinfo()，校验 1–65535，错误统一写 stderr 退出码 1"],
            ["缺陷 5", "仅单向读取至 EOF", "不支持双击回车退出控制序列，也无法双向实时对话", "拦截空行 \\n\\n 且不发送；新增可选 -d 参数与 poll() 双工模式"],
        ],
        [1.6, 4.1, 4.6, 4.5],
        size=8.2,
    )
    figure("fig_socket_architecture.png", "图 2-1 TCP Socket 系统调用架构、双工 poll() 模式与 simplex-talk 5 处修复对照", width_cm=14.6)

    heading("3. 双回车退出规则与 -d 全双工加分设计", size=11)
    para(
        "手册要求客户端从 stdin 读入消息时，如果用户连按两次回车（产生一个紧跟换行后的空行），就立即退出且不要把这组控制序列发出去；"
        "如果输入来自管道重定向且直接遇到 EOF，则依然完整发完并退出。在 run_simplex() 里维护了一个标志 prev_ended_nl："
        "读到普通行就发送并置位 1；紧接着如果又读到仅含 '\\n' 或 '\\r\\n' 的空行，就直接 break 结束，不发这一行。"
    )
    para(
        "为了兼容自动测评又拿满双工加分项，代码把双工做成可选标志 -d（server -d <port> 与 client -d <host> <port>）。"
        "不加 -d 时就是纯粹的单工服务端，stdout 只吐客户端发来的原始字节，半个提示符都不掺；"
        "加上 -d 后，两边都用 poll() 同时监听 STDIN_FILENO 和已连接套接字，任一方向有键盘输入或网络数据到达就立刻转发/显示，"
        "客户端连按两次回车时调用 shutdown(sock, SHUT_WR) 半关闭写端，等服务端收完并关闭后双方干净退出。"
    )

    heading("4. 实验内容与步骤规划", size=11)
    para(
        "全部编译与测试都在本地 Kali Linux WSL2 中完成，同时用 tcpdump 在环回口 lo 上同步截取端口 7701/7702 的原始包："
        "（1）用 gcc -Wall -Wextra -Werror -O2 -std=c11 编译并确认零警告；（2）验证缺参、非法端口、越界端口、无效域名和端口占用 7 类错误；"
        "（3）依次跑短消息双回车、25,647 B 大文件 SHA-256 校验、5 客户端并发压力、localhost 解析与 -d 双工双向通信；"
        "（4）把抓到的 Lab7_Socket.pcapng 拉回 Windows Wireshark 做逐流拆解与脚本统计。"
    )

    # ================= 三、实验环境 =================
    sec(3)
    para(
        "这次没有再折腾物理无线网卡，而是直接用本机已经在跑的 Kali Linux WSL2 子系统完成全部编码、编译与环回抓包。"
        "环回接口 lo 的 MTU 是 65,536 B，没有外部路由和无线丢包干扰，正好拿来纯粹检验应用层 Socket 逻辑；"
        "而抓包文件保存后直接交给 Windows 端的 Wireshark 与 tshark 做图形化分析和统计核对。"
    )
    table(
        ["环境要素", "规格 / 版本实测值", "用途说明"],
        [
            ["运行平台", "Kali Linux (WSL2, Linux 6.6.87.2-microsoft-standard-WSL2)", "满足手册要求的 Linux Socket 开发与测试环境"],
            ["编译器与构建", "gcc (Debian 15.2.0-7) 15.2.0 + GNU Make", "启用 -Wall -Wextra -Werror -O2 -std=c11 严格编译"],
            ["网络接口", "lo (127.0.0.1/8, MTU=65536)", "本机环回抓包与客户端/服务端通信链路"],
            ["抓包工具", "tcpdump -i lo -nn -s 0 (port 7701 or 7702)", "全程记录 303 帧原始报文，零内核丢包"],
            ["源码交付物", f"server.c ({SS['server.c']['lines']} 行), client.c ({SS['client.c']['lines']} 行), Makefile", "按手册要求输出 server 与 client 两个可执行文件"],
            ["复核分析工具", "Wireshark / tshark + Python 3 (sha256sum)", "分流解析、字节一致性比对与图表绘制"],
        ],
        [2.9, 6.6, 5.3],
    )
    figure("01_build_and_env.png", "图 3-1 Kali WSL2 环境版本与 Makefile 严格编译输出（零警告，退出码 0）", width_cm=14.0)

    # ================= 四、实验过程与分析 =================
    sec(4)
    heading("4.1 编译与命令行异常处理验证", size=11)
    para(
        "写完 server.c、client.c 和 Makefile 后，在 /tmp/lab7_run 目录下执行 make clean && make，"
        "即便打开了 -Wall -Wextra -Werror，两个源文件也都一次编过（server 为 17,232 B，client 为 17,224 B），没有半条警告。"
    )
    para(
        "接下来专门测了一组「故意喂错参数」的用例：服务端缺参、端口填字母 abc、端口超上限 99999；"
        "客户端缺端口、端口填 0、域名填不存在的 nonexistent.invalid；以及在 PID 528 已经监听 7701 端口的情况下强行再起一个 ./server 7701。"
        "这里顺手验证了一个常见误解：虽然代码里开了 SO_REUSEADDR，但 Linux 下它只允许立即复用处于 TIME_WAIT 状态的旧地址，"
        "并不会允许两个进程同时抢占处于活跃 LISTEN 状态的端口，因此第二次启动依然稳稳地向 stderr 报出 Address already in use 并以退出码 1 结束。"
    )
    figure("02_error_handling.png", "图 4-1 非法参数、域名解析失败与端口占用冲突报错实测（均退出码 1）", width_cm=14.2)

    heading("4.2 短消息、25 KB 大文本与 5 并发客户端实测", size=11)
    para(
        "在正式测试前，先在后台启动 tcpdump -i lo 捕获 7701 与 7702 端口流量，并把 server 7701 的 stdout 和 stderr 分开重定向到文件。"
        "Test 2 送入包含两行正文、一个空行以及空行后脏尾巴 SHOULD_NOT_BE_SENT 的输入，服务端最终只收到 43 B 两行正文，"
        "后面的脏数据被双回车逻辑干净拦截。Test 3 用脚本生成了 25,647 B（309 行，无空行）的 payload_25k.txt 经管道喂给客户端，"
        "收发两侧 sha256sum 都是 b8896760fb95c5a4bd1e39a92541adf7694a48daf73ae82cc75b827a2144cf98，一个字节没差。"
    )
    para(
        "Test 4 准备了 5 份各 1,504 B、首尾带明确 CLIENT k BEGIN/END 标记且每行含编号的文本，"
        "用后台作业同时拉起 5 个 client 往 7701 端口灌数据。等全部进程退出后检查服务端输出："
        "总字节正好 7,520 B（5 × 1,504 B），5 块文本完整连续地按 C1 → C2 → C3 → C4 → C5 顺序落盘，没有一行被打碎或交错。"
    )
    figure("03_tests_25k_concurrent.png", "图 4-2 Test 2（双回车截断）、Test 3（25 KB SHA-256 校验）与 Test 4（5 并发）结果", width_cm=14.2)

    heading("4.3 双工 -d 双向收发、localhost 解析与抓包计数字段", size=11)
    para(
        "Test 5 在端口 7702 上用命名管道分别模拟 server -d 与 client -d 的键盘输入，交替发送两轮消息，最后向客户端送入空行触发双击回车半关闭。"
        "两端 stdout 各自原样收到了对方的两行文字，没有夹杂任何调试信息，整个测试期间 7701 和 7702 两个服务进程的 stderr 字节数都是 0。"
        "Test 6 用主机名 localhost 替代 127.0.0.1 验证了 getaddrinfo() 名称解析同样通畅。"
    )
    para(
        "收尾停掉 tcpdump 时输出了一行很容易让人犯迷糊的统计：303 packets captured / 606 packets received by filter / 0 packets dropped by kernel。"
        "这其实不是丢了一半包，而是 Linux 环回口 lo 上的已知特性——同一帧在内核发包与收包两个钩子上都会被过滤计数各统计一次，"
        "所以 received by filter 恰好是实际落盘帧数的 2 倍，真正打开 Lab7_Socket.pcapng 用 Wireshark 核对时是完整无缺的 303 帧。"
    )
    figure("04_duplex_and_localhost.png", "图 4-3 Test 5（-d 双工模式）、Test 6（localhost）及 tcpdump 环回统计输出", width_cm=14.2)

    heading("4.4 Wireshark 环回抓包逐流观测", size=11)
    para(
        "把 Lab7_Socket.pcapng 拉回 Windows 用 Wireshark 打开后，按 tcp.stream 逐个核验了全部 9 条会话。"
        "图 4-4 和图 4-5 是总体列表与 Stream 0（Test 2）的建连详情：环回口上的 Ethernet II 源/目的 MAC 全是 00:00:00:00:00:00，"
        "但 SYN 里的 MSS 直接宣告为 65,495 B（65,535 - 40），握手 RTT 只有 0.191 ms（冷启动首包），后面的热连接甚至降到了 0.014–0.031 ms。"
        "还有个有意思的小细节：Test 2 第 5 帧客户端把最后 19 B 正文（Second line check.\\n）和 FIN 标志合并成了一个 [FIN, PSH, ACK] 发出去，"
        "服务端直接回 ACK=45（1 + 24 + 19 + 1），干脆利落。"
    )
    para(
        "再看 Test 3 大文本（Stream 1，筛选 tcp.stream==1 && tcp.len>0）和并发测试（Stream 2 与 Stream 3）："
        "图 4-6 里 25,647 B 一共分成了 39 个上行数据段，开篇第 12–34 帧是整整齐齐的 83 B 单行 [PSH, ACK]；"
        "而图 4-7 则拍到了最关键的并发证据——就在 Stream 2（端口 58928）还在连续发数据的 1.146316 s 时刻，"
        "Stream 3（端口 58930）在第 109–110 帧已经完成了自己的 SYN/SYN-ACK 握手，两边帧号在列表里实实在在地交错穿插着。"
    )
    para(
        "最后查看双工模式 Stream 8（端口 7702）与整份抓包的 I/O 图表：图 4-8 里 14 帧清晰地交替出现了 38550→7702（36 B、36 B）与 7702→38550（33 B、39 B）四个双向数据帧，"
        "左下角 ASCII 栏还能直接读出 \"Client msg #1: Hello duplex server!\"。"
        "图 4-9 的 I/O 图表则跟上一次 Lab 6 公网下载形成鲜明反差——底部代表 TCP Errors 的红色柱状区干干净净一片空白，全流零重传、零乱序、零零窗口。"
    )
    figure("05_ws_overview.png", "图 4-4 Lab7_Socket.pcapng 抓包总览（前 12 帧覆盖 Stream 0 全程与 Stream 1 建连）", width_cm=15.6)
    figure("06_ws_stream0_handshake.png", "图 4-5 筛选 tcp.stream==0 查看环回握手详情（MSS=65495，帧 5 合并 FIN+PSH）", width_cm=15.6)
    figure("07_ws_stream1_25k.png", "图 4-6 Stream 1（25,647 B 管道传输）39 个上行数据段列表与第 12 帧载荷预览", width_cm=15.6)
    figure("08_ws_concurrent_overlap.png", "图 4-7 筛选 tcp.stream==2 || tcp.stream==3：第 109–110 帧证实两客户端真实并发重叠", width_cm=15.6)
    figure("09_ws_duplex_stream8.png", "图 4-8 Stream 8（-d 双工模式，端口 7702）双向数据交替发送与载荷实拍", width_cm=15.6)
    figure("10_ws_io_graph.png", "图 4-9 Wireshark I/O 图表（0–4 s 包率分布，TCP Errors 全程为 0）", width_cm=14.6)

    # ================= 五、必做题目与解答 =================
    sec(5)
    heading("五、必做题目与解答", 12)
    heading("5.1 手册 Requirements 与加分项逐条验收对照", size=11)
    para(
        "Lab 7 手册并没有像前几次抓包实验那样列出 Turn-in 简答题，而是给出了围绕 server.c / client.c 功能、健壮性、并发压力测试与加分项的具体验收条款。"
        "下表把每条要求与本次实测证据逐一挂钩核对："
    )
    table(
        ["要求项（源自实验手册）", "对应实现机制", "实测结果与证据索引", "达标"],
        [
            ["Linux 编译输出 server / client", "server.c + client.c + Makefile", "gcc 15.2.0 -Werror 零警告（图 3-1）", "通过"],
            ["server 首个参数指定监听端口", "argv[1] 经 parse_port() 解析", "7701/7702 正常；缺参/非法退出码 1（图 4-1）", "通过"],
            ["不假设固定 IP / 客户端地址", "bind INADDR_ANY，accept 任意来源", "127.0.0.1 与 localhost 均接入成功（图 4-3）", "通过"],
            ["bind 失败写 stderr 并退出", "检测 bind()<0 后 strerror(errno)", "重复监听 7701 报 Address already in use（图 4-1）", "通过"],
            ["server stdout 纯净无调试日志", "仅 fwrite 收到字节，错误全写 stderr", "7701/7702 stderr 均为 0 B（图 4-3）", "通过"],
            ["多客户端接入且逐条完整打印", "listen(32) + 串行 accept() 循环", "5 并发共 7,520 B 按 C1–C5 无交错（图 4-2/4-7）", "通过"],
            ["client 双击回车结束且不发送", "拦截前导换行后的空行直接 break", "43 B 精确接收，后接测试串未发出（图 4-2）", "通过"],
            ["管道读至 EOF 仍完整发送退出", "fgets 遇 EOF 自然收尾关闭连接", "25,647 B 管道传输 SHA-256 全匹配（图 4-2）", "通过"],
            ["client 参数/域名错误提示并退出", "getaddrinfo() + 端口校验写 stderr", "3 类异常用例均退出码 1（图 4-1）", "通过"],
            ["测试 ≥20 KB 长消息与 ≥5 并发", "payload_25k.txt + c1–c5 后台并发", "25,647 B & 5 并发均 100% 通过（表 5-2）", "通过"],
            ["【+5 加分】支持全双工通信", "可选 -d 模式 + poll() 双向事件循环", "Stream 8 双向 72 B <-> 72 B（图 4-8/5-1）", "达成"],
        ],
        [3.9, 3.8, 5.4, 1.3],
        size=8.0,
    )

    heading("5.2 全部 9 条 TCP 会话统计、并发重叠与双工帧序列", size=11)
    para(
        "从 facts.json 导出的全部 9 条会话完整覆盖了 5 类功能测试（表 5-2）。"
        "对比持续时间最耐人寻味：前 8 条单工管道会话全是毫秒级闪电收发（0.248–1.674 ms），"
        f"而 Test 5 的双工会话（Stream 8）为了模拟真实人工一问一答的 300 ms 间隔，跨越了 {T5['duration_ms']} ms，"
        "四帧应用数据在左右两个方向上清晰交替推进。"
    )
    table(
        ["流号", "对应测试场景", "客户端→服务端", "帧区间 (总数)", "c2s / s2c 载荷", "数据帧数", "握手 RTT", "持续时长"],
        [
            [str(s["stream"]), s["label"], f":{s['cli_port']}→{s['srv_port']}",
             f"{s['frame_start']}–{s['frame_end']} ({s['frame_count']})",
             f"{s['c2s_bytes']} / {s['s2c_bytes']} B",
             f"{s['c2s_data_frames']} / {s['s2c_data_frames']}",
             f"{s['hs_rtt_ms']} ms", f"{s['duration_ms']} ms"]
            for s in F["streams"]
        ],
        [0.9, 3.25, 2.2, 2.1, 2.1, 1.4, 1.5, 1.85],
        size=8.0,
    )
    figure("fig_socket_streams_timeline.png", "图 5-1 Test 4 五客户端并发重叠时间轴（左）与 Test 5 双工双向帧序列（右）", width_cm=14.6)
    para(
        "仔细看图 5-1 左半边：Stream 2（C1，帧 91–168）和 Stream 3（C2，帧 109–171）在时间轴上有一段很扎实的红框重叠窗。"
        "也就是说，服务端正在处理 C1 的时候，Linux 内核已经替 C2 走完三次握手并把它停进 accept 队列；等 C1 写完 1,504 B 关闭后，"
        "服务端马上无缝取出 C2 接着收齐 1,504 B，既没拒连也没把两份数据揉成一团。"
        f"右半边 Stream 8 的 4 帧双向载荷则分别是帧 293（{T5F[3]['tcp_len']} B）、帧 295（{T5F[5]['tcp_len']} B）、帧 297（{T5F[7]['tcp_len']} B）和帧 299（{T5F[9]['tcp_len']} B），"
        "随后客户端双回车调用 shutdown(SHUT_WR) 触发第 301 帧 [FIN, ACK]，服务端检测到对端关闭后同步发出第 302 帧 [FIN, ACK] 并收到最终确认帧 303，干净利落收尾。"
    )

    heading("5.3 25 KB 分段合并现象与 Lab 6 公网链路对比", size=11)
    figure("fig_socket_25k_segments.png", "图 5-2 Stream 1（25,647 B）分段载荷分布与 Lab 7 环回 vs Lab 6 公网参数对比", width_cm=14.6)
    para(
        "从图 5-2 左图把 Test 3 的 39 个上行数据段挨个画出来的结果里，能看到一个很有意思的操作系统内核细节："
        "虽然 client.c 里是用 fgets() 一行一行（每行 83 B）调用 send_all() 发出去的，但实际抓包只有最开始十几段是老老实实的 83 B，"
        f"往后越发越快，内核开始把几十行连续写入合并成 1–3.5 KB 乃至最后一帧高达 {T3['max_tcp_len']:,} B 的大段。"
        "这是因为环回口 lo 的 MTU 高达 65,536 B（MSS=65,495 B），完全不受以太网 1,460 B 上限约束，当客户端进程灌数据的速度高于服务端线程被调度消费的速度时，"
        "内核发送缓冲和 Nagle/GRO 合并策略就自然把多行攒到一帧里一并投递了。"
    )
    para(
        f"再把这次结果摆回 Lab 6 的公网下载旁边看（右表），TCP 在两种极端环境里的脾气一目了然："
        f"Lab 6 走校园 Wi-Fi 到 AWS 俄亥俄州节点，RTT 高达 316.832 ms、路径把 MSS 压到 1,386 B、1.24 MB 文件途中吃了 14 次重传和 444 个重复 ACK；"
        f"Lab 7 走本地内存环回，RTT 跌到 0.031 ms（差了整整一万倍），{EVS['retransmissions']} 重传、{EVS['out_of_order']} 乱序、{EVS['zero_window']} 零窗口。"
        "但不管底层是零损耗内存拷贝还是颠簸跨境公网，上面跑的都是同一套序号递增、按序交付的 TCP 语义。"
    )

    # ================= 六、实验结果总结 =================
    sec(6)
    heading("六、实验结果总结", 12)
    heading("6.1 实验结论", 11)
    para(
        "本次实验在 Kali Linux WSL2 下独立完成了 server.c、client.c 与 Makefile 的编写、严格编译（-Wall -Wextra -Werror 零警告）及全部功能与压力验证。"
        f"7 类异常输入/端口占用场景均输出明确 stderr 提示并以退出码 1 结束；短消息双击回车准确截断控制序列（接收 43 B）；"
        f"25,647 B 管道长文本收发 SHA-256（{P25['sha256'][:16]}...）逐字节一致；5 并发客户端总计 7,520 B 零丢包零交错；"
        "可选 -d 双工模式实现双向实时收发（72 B <-> 72 B）。配套 303 帧环回抓包（9 条 TCP 流）完整印证了上述全部行为，且全程零重传、零乱序、零异常 RST。"
    )
    heading("6.2 工程复盘与心得体会", 11)
    para(
        "亲手把 C 语言 Socket 写完跑一遍，跟前几次光在 Wireshark 里看别人现成的包确实不是一回事。"
        "最深的一个体会就是别盲目信任教材里的示例片段：simplex-talk 为了篇幅省掉了 accept() 长度初始化、错误检查和短写循环，"
        "甚至往 TCP 字节流里多塞了一个 '\\0'。放在当年课堂演示里也许勉强能动，可真放到 20 KB 管道和 5 并发压测下，哪怕少写一行 fwrite 或忘掉 flush，都会瞬间露馅。"
    )
    para(
        "另一个让我印象挺深的地方是双回车规则与现实文本的边界取舍。如果按最直觉的办法，把任何连续两个换行都当作退出信号，那遇到普通带空行分段的论文或 Markdown 文件时就会在第一段就意外断开；"
        "交互场景下它又必须立刻停掉而且不能把空行发过去。这次的实现老实按手册语义做了精确匹配（紧跟换行的独立空行即结束），并在测试文件里确认管道 EOF 无控制序列也能完整投递，"
        "如果将来要扩展成更通用的聊天工具，其实可以再加一个独立开关或改用 EOF/明确指令作为边界。"
    )
    para(
        "从 Lab 5 抓 UDP、Lab 6 抓公网 TCP，再到 Lab 7 自己写双工 TCP 程序并回头用 Wireshark 检验每一帧 Seq/Ack 与并发队列，"
        "这一套传输层实验算是完整串起来了：课本里抽象的 listen backlog、MSS、FIN 捎带确认和字节流合并，终于都能在自己敲出来的代码和抓包里一一对上号。"
    )

    # ================= 七、附录 =================
    sec(7)
    heading("七、附录", 12)
    para("附录 A  交付文件与证据包清单", indent=False, bold=True)
    table(["文件 / 路径", "说明"], [
        ["server.c / client.c / Makefile", f"手册要求的 Linux Socket 源码与构建脚本（{SS['server.c']['lines']} / {SS['client.c']['lines']} 行，支持 -d 双工）"],
        ["Lab7_Socket.pcapng", f"Kali WSL2 环回口实测抓包（{F['total_frames']} 帧，{F['stream_count']} 条 TCP 会话，零丢包）"],
        ["evidence/01..10_*.png", "10 张真实软件截图（4 张 WSL 编译/测试输出 + 6 张 Wireshark 界面与 I/O 图表）"],
        ["evidence/fig_socket_*.png", "3 张基于 facts.json 与实测逻辑绘制的架构、时序并发与分段对比图"],
        ["01_build.log / 02_errors.log / 03_tests_summary.log", "编译、7 项异常报错与 6 项功能/压力测试原始运行日志"],
        ["payload_25k.txt / facts.json", "25,647 B 长消息校验样本与 analyze.py 生成的全量统计数据"],
    ], [6.2, 10.6], size=8.2)
    para("附录 B  关键编译、复现测试与过滤命令", indent=False, bold=True)
    mono([
        "# 1. Linux (Kali WSL2) 严格编译与默认单工 / -d 双工运行",
        "make clean && make   # gcc -Wall -Wextra -Werror -O2 -std=c11",
        "./server 7701 > server.out  &   ./client 127.0.0.1 7701 < payload_25k.txt",
        "./server -d 7702            &   ./client -d 127.0.0.1 7702",
        "",
        "# 2. 环回接口抓包与 Wireshark 常用显示过滤器",
        "tcpdump -i lo -nn -s 0 \"(tcp port 7701 or tcp port 7702)\" -w Lab7_Socket.pcapng",
        "tcp.stream==0  |  tcp.stream==1 && tcp.len>0  |  tcp.stream==2 || tcp.stream==3  |  tcp.stream==8",
    ], size=8.5)
    para("附录 C  核心源码节选（完整文件见交付包 src/ 目录）", indent=False, bold=True)
    mono([
        "// server.c: 串行原子输出（修复 fputs 越界）与 accept 地址长度初始化",
        "struct sockaddr_storage peer; socklen_t peer_len = sizeof(peer);",
        "int client_fd = accept(listen_fd, (struct sockaddr *)&peer, &peer_len);",
        "while ((n = recv(client_fd, buf, sizeof(buf), 0)) > 0) {",
        "    fwrite(buf, 1, (size_t)n, stdout); fflush(stdout);",
        "}",
        "",
        "// client.c: 拦截双击回车空行（不发送控制序列），管道 EOF 自然结束",
        "while (fgets(buf, sizeof(buf), stdin) != NULL) {",
        "    size_t len = strlen(buf);",
        "    if (prev_ended_nl && (strcmp(buf, \"\\n\") == 0 || strcmp(buf, \"\\r\\n\") == 0)) break;",
        "    send_all(sock, buf, len);",
        "    prev_ended_nl = (len > 0 && buf[len - 1] == '\\n');",
        "}",
        "",
        "// server.c (-d 双工加分模式): poll() 同时监听套接字与标准输入",
        "struct pollfd fds[2] = { {client_fd, POLLIN, 0}, {STDIN_FILENO, POLLIN, 0} };",
        "if (poll(fds, 2, 200) > 0) { /* 任一侧可读即转发，EOF 时 shutdown(SHUT_WR) */ }",
    ], size=7.8)
    para("附录 D  参考资料", indent=False, bold=True)
    for t in [
        "[1] Peterson L L, Davie B S. Computer Networks: A Systems Approach (4th ed.), §1.3 simplex-talk.",
        "[2] Eddy W. RFC 9293: Transmission Control Protocol (TCP). IETF, 2022.",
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
