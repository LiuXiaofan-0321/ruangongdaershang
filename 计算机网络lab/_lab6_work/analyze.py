# -*- coding: utf-8 -*-
"""analyze.py (Lab6) - derive all TCP report metrics directly from Lab6_TCP.pcapng.

Extracts per-frame fields via tshark, then re-parses raw bytes (via tshark -x)
for representative segments (SYN, SYN-ACK, ACK, HTTP GET, middle data segment,
and FIN teardown frames), verifies TCP checksums with RFC 793 pseudo-header,
and computes exact throughput, content ratio, ACK upload rate, and Seq/Ack facts.
"""
import json
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"C:\University Courses\计算机网络lab")
WORK = ROOT / "_lab6_work"
CAP = WORK / "Lab6_TCP.pcapng"
TSHARK = r"C:\Program Files\Wireshark\tshark.exe"
OUT = WORK / "facts.json"

HOST_IP = "172.31.106.6"
REMOTE_IP = "3.136.61.53"

FIELDS = [
    "frame.number", "frame.time_relative", "frame.len",
    "eth.src", "eth.dst", "eth.type",
    "ip.hdr_len", "ip.len", "ip.proto", "ip.ttl", "ip.src", "ip.dst",
    "tcp.stream", "tcp.srcport", "tcp.dstport",
    "tcp.seq", "tcp.seq_raw", "tcp.ack", "tcp.ack_raw",
    "tcp.hdr_len", "tcp.len", "tcp.flags",
    "tcp.flags.syn", "tcp.flags.ack", "tcp.flags.fin", "tcp.flags.reset", "tcp.flags.push",
    "tcp.window_size", "tcp.window_size_value", "tcp.checksum",
    "tcp.options.mss_val", "tcp.options.wscale.shift", "tcp.options.sack_perm",
    "_ws.col.protocol", "_ws.col.info",
]


def tshark_fields(cap, fields, display_filter=None):
    cmd = [
        TSHARK, "-r", str(cap),
        "-o", "tcp.check_checksum:TRUE",
        "-T", "fields", "-E", "header=y",
        "-E", "separator=\t", "-E", "quote=d",
    ]
    if display_filter:
        cmd += ["-Y", display_filter]
    for f in fields:
        cmd += ["-e", f]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise SystemExit(f"tshark failed: {res.stderr[:400]}")
    lines = [ln for ln in res.stdout.splitlines() if ln.strip()]
    if not lines:
        return []
    head = [h.strip('"') for h in lines[0].split("\t")]
    rows = []
    for ln in lines[1:]:
        vals = [v.strip('"') for v in ln.split("\t")]
        rows.append(dict(zip(head, vals)))
    return rows


def frame_bytes(cap, num):
    res = subprocess.run(
        [TSHARK, "-r", str(cap), "-Y", f"frame.number == {num}", "-x"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    hexes = []
    started = False
    for ln in res.stdout.splitlines():
        if not ln.strip():
            if started:
                break
            continue
        if len(ln) < 7 or ":" in ln[:6]:
            continue
        off_str = ln[:4].strip()
        if not (len(off_str) == 4 and all(c in "0123456789abcdefABCDEF" for c in off_str)):
            continue
        if started and off_str == "0000":
            break
        started = True
        for tok in ln[6:54].split():
            if len(tok) == 2 and all(c in "0123456789abcdefABCDEF" for c in tok):
                hexes.append(tok.lower())
    return "".join(hexes)


def ones_complement_sum(data: bytes) -> int:
    if len(data) % 2 == 1:
        data = data + b"\x00"
    total = 0
    for i in range(0, len(data), 2):
        total += (data[i] << 8) | data[i + 1]
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return total


def parse_tcp_options(opt_bytes: bytes):
    opts = []
    i = 0
    while i < len(opt_bytes):
        kind = opt_bytes[i]
        if kind == 0:
            opts.append({"kind": 0, "name": "EOL", "len": 1})
            break
        if kind == 1:
            opts.append({"kind": 1, "name": "NOP", "len": 1})
            i += 1
            continue
        if i + 1 >= len(opt_bytes):
            break
        olen = opt_bytes[i + 1]
        val = opt_bytes[i + 2 : i + olen]
        if kind == 2 and olen == 4:
            opts.append({"kind": 2, "name": "MSS", "len": 4, "value": int.from_bytes(val, "big")})
        elif kind == 3 and olen == 3:
            opts.append({"kind": 3, "name": "Window Scale", "len": 3, "shift": val[0], "multiplier": 1 << val[0]})
        elif kind == 4 and olen == 2:
            opts.append({"kind": 4, "name": "SACK Permitted", "len": 2})
        elif kind == 5:
            blocks = []
            for j in range(0, len(val), 8):
                if j + 8 <= len(val):
                    blocks.append((int.from_bytes(val[j:j+4], "big"), int.from_bytes(val[j+4:j+8], "big")))
            opts.append({"kind": 5, "name": "SACK", "len": olen, "blocks": blocks})
        elif kind == 8 and olen == 10:
            tsval = int.from_bytes(val[0:4], "big")
            tsecr = int.from_bytes(val[4:8], "big")
            opts.append({"kind": 8, "name": "Timestamps", "len": 10, "tsval": tsval, "tsecr": tsecr})
        else:
            opts.append({"kind": kind, "name": f"Opt-{kind}", "len": olen, "hex": val.hex()})
        i += olen
    return opts


def parse_tcp_frame(raw_hex: str):
    b = bytes.fromhex(raw_hex)
    eth_dst = ":".join(f"{x:02x}" for x in b[0:6])
    eth_src = ":".join(f"{x:02x}" for x in b[6:12])
    eth_type = f"0x{int.from_bytes(b[12:14], 'big'):04x}"
    ip = b[14:]
    ver = ip[0] >> 4
    ip_hdr_len = (ip[0] & 0x0F) * 4
    ip_total_len = int.from_bytes(ip[2:4], "big")
    ip_ttl = ip[8]
    ip_proto = ip[9]
    assert ver == 4 and ip_proto == 6
    ip_src_b = ip[12:16]
    ip_dst_b = ip[16:20]
    ip_src = ".".join(str(x) for x in ip_src_b)
    ip_dst = ".".join(str(x) for x in ip_dst_b)

    tcp = ip[ip_hdr_len:ip_total_len]
    src_port = int.from_bytes(tcp[0:2], "big")
    dst_port = int.from_bytes(tcp[2:4], "big")
    seq_raw = int.from_bytes(tcp[4:8], "big")
    ack_raw = int.from_bytes(tcp[8:12], "big")
    tcp_hdr_len = (tcp[12] >> 4) * 4
    flags_12b = int.from_bytes(tcp[12:14], "big") & 0x0FFF
    flags_byte = tcp[13]
    win = int.from_bytes(tcp[14:16], "big")
    cksum = int.from_bytes(tcp[16:18], "big")
    urg_ptr = int.from_bytes(tcp[18:20], "big")
    tcp_payload_len = len(tcp) - tcp_hdr_len
    opts_raw = tcp[20:tcp_hdr_len]
    opts = parse_tcp_options(opts_raw) if opts_raw else []

    # Verify RFC 793 TCP checksum with IPv4 pseudo-header
    pseudo = ip_src_b + ip_dst_b + bytes([0, ip_proto]) + len(tcp).to_bytes(2, "big")
    tcp_zero = tcp[:16] + b"\x00\x00" + tcp[18:]
    comp_sum = ones_complement_sum(pseudo + tcp_zero)
    comp_ck = (~comp_sum) & 0xFFFF
    verify_fold = ones_complement_sum(pseudo + tcp)

    return {
        "frame_len": len(b),
        "eth_hdr_len": 14,
        "eth_src": eth_src,
        "eth_dst": eth_dst,
        "eth_type": eth_type,
        "ip_hdr_len": ip_hdr_len,
        "ip_total_len": ip_total_len,
        "ip_ttl": ip_ttl,
        "ip_proto": ip_proto,
        "ip_src": ip_src,
        "ip_dst": ip_dst,
        "tcp_hdr_len": tcp_hdr_len,
        "tcp_payload_len": tcp_payload_len,
        "tcp_src_port": src_port,
        "tcp_dst_port": dst_port,
        "seq_raw": seq_raw,
        "ack_raw": ack_raw,
        "flags_hex": f"0x{flags_12b:03x}",
        "flags_byte": f"0x{flags_byte:02x}",
        "window_raw": win,
        "checksum": f"0x{cksum:04x}",
        "checksum_computed": f"0x{comp_ck:04x}",
        "checksum_valid": (verify_fold == 0xFFFF),
        "urgent_ptr": urg_ptr,
        "options_len": len(opts_raw),
        "options": opts,
        "tcp_header_hex": tcp[:tcp_hdr_len].hex(),
    }


def main():
    rows = tshark_fields(CAP, FIELDS)
    if not rows:
        raise SystemExit("no frames parsed")

    # Ensure single TCP stream
    streams = sorted({r["tcp.stream"] for r in rows})
    assert streams == ["0"], f"Expected single stream 0, got {streams}"

    row_by_num = {int(r["frame.number"]): r for r in rows}

    # Find key handshake, middle data packet, and teardown frames
    syn_row = next(r for r in rows if r["tcp.flags.syn"] == "True" and r["tcp.flags.ack"] == "False")
    synack_row = next(r for r in rows if r["tcp.flags.syn"] == "True" and r["tcp.flags.ack"] == "True")
    hs_ack_row = row_by_num[int(synack_row["frame.number"]) + 1]
    get_row = next(r for r in rows if r["tcp.dstport"] == "80" and int(r["tcp.len"]) > 0)

    # Pick a clean middle full-MSS download segment (preferring Protocol == TCP if available, else HTTP Continuation)
    mid_candidates = [
        r for r in rows
        if r["tcp.srcport"] == "80" and int(r["tcp.len"]) == 1386
        and r["_ws.col.protocol"] == "TCP"
        and "[" not in r["_ws.col.info"]
        and 200 <= int(r["frame.number"]) <= 1200
    ]
    if not mid_candidates:
        mid_candidates = [
            r for r in rows
            if r["tcp.srcport"] == "80" and int(r["tcp.len"]) == 1386
            and "[" not in r["_ws.col.info"]
            and 200 <= int(r["frame.number"]) <= 1200
        ]
    mid_row = mid_candidates[len(mid_candidates) // 2]

    # Teardown frames (from first FIN/RST to end)
    first_fin_idx = next(
        i for i, r in enumerate(rows)
        if r["tcp.flags.fin"] == "True" or r["tcp.flags.reset"] == "True"
    )
    teardown_rows = rows[first_fin_idx:]

    # Parse raw bytes of key frames
    key_nums = sorted({
        int(syn_row["frame.number"]),
        int(synack_row["frame.number"]),
        int(hs_ack_row["frame.number"]),
        int(get_row["frame.number"]),
        int(mid_row["frame.number"]),
    } | {int(r["frame.number"]) for r in teardown_rows})

    parsed = {}
    for num in key_nums:
        r = row_by_num[num]
        parsed[str(num)] = {
            "frame_number": num,
            "time_s": round(float(r["frame.time_relative"]), 6),
            "time_ms": round(float(r["frame.time_relative"]) * 1000.0, 3),
            "direction": "client->server" if r["ip.src"] == HOST_IP else "server->client",
            "seq_rel": int(r["tcp.seq"]),
            "ack_rel": int(r["tcp.ack"]) if r["tcp.flags.ack"] == "True" else None,
            "flags_str": r["_ws.col.info"].split("[")[-1].split("]")[0] if "[" in r["_ws.col.info"] else "",
            "protocol": r["_ws.col.protocol"],
            "info": r["_ws.col.info"],
            "window_scaled": int(r["tcp.window_size"]),
            "b": parse_tcp_frame(frame_bytes(CAP, num)),
        }

    # Handshake RTT and Teardown RTT
    t_syn = float(syn_row["frame.time_relative"]) * 1000.0
    t_synack = float(synack_row["frame.time_relative"]) * 1000.0
    handshake_rtt_ms = round(t_synack - t_syn, 3)

    fin_frames = [r for r in teardown_rows if r["tcp.flags.fin"] == "True"]
    teardown_rtt_ms = None
    if len(fin_frames) >= 2:
        t_fin1 = float(fin_frames[0]["frame.time_relative"]) * 1000.0
        t_fin2 = float(fin_frames[1]["frame.time_relative"]) * 1000.0
        teardown_rtt_ms = round(t_fin2 - t_fin1, 3)

    # Data transfer window & rates
    dl_rows = [r for r in rows if r["tcp.srcport"] == "80"]
    ul_rows = [r for r in rows if r["tcp.dstport"] == "80"]
    dl_data_rows = [r for r in dl_rows if int(r["tcp.len"]) > 0]
    ul_ack_rows = [
        r for r in ul_rows
        if int(r["tcp.len"]) == 0 and r["tcp.flags.syn"] == "False" and r["tcp.flags.fin"] == "False"
    ]

    t_xfer_start = float(dl_data_rows[0]["frame.time_relative"])
    t_xfer_end = float(dl_data_rows[-1]["frame.time_relative"])
    xfer_dur = t_xfer_end - t_xfer_start

    # Overall download rates over data transfer window
    dl_data_frames = len(dl_data_rows)
    dl_data_wire_bytes = sum(int(r["frame.len"]) for r in dl_data_rows)
    dl_data_payload_bytes = sum(int(r["tcp.len"]) for r in dl_data_rows)
    dl_all_frames = len(dl_rows)
    dl_all_wire_bytes = sum(int(r["frame.len"]) for r in dl_rows)

    # Steady-state window (1.0s to 8.0s, active steady flow before late-tail slowdowns)
    steady_t0, steady_t1 = 1.0, 8.0
    steady_dur = steady_t1 - steady_t0
    steady_dl = [r for r in dl_data_rows if steady_t0 <= float(r["frame.time_relative"]) <= steady_t1]
    steady_ul_ack = [r for r in ul_ack_rows if steady_t0 <= float(r["frame.time_relative"]) <= steady_t1]

    # Typical large download segment metrics
    typ_frame_len = int(mid_row["frame.len"])
    typ_ip_len = int(mid_row["ip.len"])
    typ_tcp_hdr = int(mid_row["tcp.hdr_len"])
    typ_tcp_len = int(mid_row["tcp.len"])
    typ_content_pct_wire = round(100.0 * typ_tcp_len / typ_frame_len, 2)
    typ_content_pct_ip = round(100.0 * typ_tcp_len / typ_ip_len, 2)
    overall_content_pct_wire = round(100.0 * dl_data_payload_bytes / dl_data_wire_bytes, 2)

    # Upload ACK rates (both full transfer and steady-state)
    ul_ack_count = len(ul_ack_rows)
    ul_ack_wire_bytes = sum(int(r["frame.len"]) for r in ul_ack_rows)

    # Verify upload Seq invariance after HTTP GET
    post_get_ul = [r for r in ul_rows if int(r["frame.number"]) > int(get_row["frame.number"])]
    ul_seqs_after_get = sorted({int(r["tcp.seq"]) for r in post_get_ul})

    # Find a clean in-order consecutive pair verifying: recv Seq=X, Len=L -> next transmitted ACK=X+L
    seq_ack_example = None
    for i, r in enumerate(rows):
        if (20 <= int(r["frame.number"]) <= 500
                and r["ip.src"] == REMOTE_IP and int(r["tcp.len"]) == 1386
                and "Out-Of-Order" not in r["_ws.col.info"]
                and "Retransmission" not in r["_ws.col.info"]):
            nxt = rows[i + 1] if i + 1 < len(rows) else None
            if (nxt and nxt["ip.src"] == HOST_IP
                    and "Dup ACK" not in nxt["_ws.col.info"]
                    and "SLE=" not in nxt["_ws.col.info"]
                    and int(nxt["tcp.ack"]) == int(r["tcp.seq"]) + int(r["tcp.len"])):
                seq_ack_example = {
                    "server_frame": int(r["frame.number"]),
                    "server_seq": int(r["tcp.seq"]),
                    "server_len": int(r["tcp.len"]),
                    "expected_ack": int(r["tcp.seq"]) + int(r["tcp.len"]),
                    "client_ack_frame": int(nxt["frame.number"]),
                    "client_ack": int(nxt["tcp.ack"]),
                }
                break

    # IO Graph 0.5s bins for original throughput diagram
    bin_w = 0.5
    max_t = float(rows[-1]["frame.time_relative"])
    n_bins = int(max_t / bin_w) + 1
    io_bins = []
    for bi in range(n_bins):
        t0, t1 = bi * bin_w, (bi + 1) * bin_w
        dl_b = sum(int(r["frame.len"]) for r in dl_rows if t0 <= float(r["frame.time_relative"]) < t1)
        ul_b = sum(int(r["frame.len"]) for r in ul_rows if t0 <= float(r["frame.time_relative"]) < t1)
        io_bins.append({
            "t": round(t0 + bin_w / 2, 2),
            "dl_kbps": round(dl_b * 8 / bin_w / 1000.0, 2),
            "ul_kbps": round(ul_b * 8 / bin_w / 1000.0, 2),
        })

    # Anomalies / TCP events in Info
    retrans = [int(r["frame.number"]) for r in rows if "Retransmission" in r["_ws.col.info"]]
    dup_acks = [int(r["frame.number"]) for r in rows if "Dup ACK" in r["_ws.col.info"]]
    ooo = [int(r["frame.number"]) for r in rows if "Out-Of-Order" in r["_ws.col.info"]]
    prev_unseen = [int(r["frame.number"]) for r in rows if "Previous segment not captured" in r["_ws.col.info"]]
    sack_frames = [int(r["frame.number"]) for r in rows if "SLE=" in r["_ws.col.info"]]
    min_win = min(int(r["tcp.window_size"]) for r in rows)
    max_win = max(int(r["tcp.window_size"]) for r in rows)

    facts = {
        "capture": CAP.name,
        "duration_s": round(max_t, 3),
        "frame_count": len(rows),
        "host": {
            "wlan_ip": HOST_IP,
            "wlan_mac": "14:ac:60:56:df:85",
            "wlan_gw": "172.31.0.1",
            "local_port": int(syn_row["tcp.srcport"]),
        },
        "remote": {
            "host": "nginx.org",
            "ip": REMOTE_IP,
            "port": 80,
            "resource": "/download/nginx-1.26.2.tar.gz",
            "http_content_length": 1244789,
        },
        "handshake": {
            "frames": [int(syn_row["frame.number"]), int(synack_row["frame.number"]),
                       int(hs_ack_row["frame.number"]), int(get_row["frame.number"])],
            "syn_frame": int(syn_row["frame.number"]),
            "synack_frame": int(synack_row["frame.number"]),
            "ack_frame": int(hs_ack_row["frame.number"]),
            "get_frame": int(get_row["frame.number"]),
            "rtt_ms": handshake_rtt_ms,
        },
        "teardown": {
            "frames": [int(r["frame.number"]) for r in teardown_rows],
            "fin_frames": [int(r["frame.number"]) for r in fin_frames],
            "rtt_ms": teardown_rtt_ms,
        },
        "middle_segment_frame": int(mid_row["frame.number"]),
        "typical_segment": {
            "frame_len": typ_frame_len,
            "eth_hdr_len": 14,
            "ip_hdr_len": int(mid_row["ip.hdr_len"]),
            "ip_total_len": typ_ip_len,
            "tcp_hdr_len": typ_tcp_hdr,
            "tcp_payload_len": typ_tcp_len,
            "content_pct_wire": typ_content_pct_wire,
            "content_pct_ip": typ_content_pct_ip,
        },
        "transfer": {
            "t_start_s": round(t_xfer_start, 3),
            "t_end_s": round(t_xfer_end, 3),
            "duration_s": round(xfer_dur, 3),
            "dl_all_frames": dl_all_frames,
            "dl_data_frames": dl_data_frames,
            "dl_data_wire_bytes": dl_data_wire_bytes,
            "dl_data_payload_bytes": dl_data_payload_bytes,
            "dl_pkt_rate_overall": round(dl_data_frames / xfer_dur, 2),
            "dl_bps_overall": round(dl_data_wire_bytes * 8 / xfer_dur, 1),
            "dl_kbps_overall": round(dl_data_wire_bytes * 8 / xfer_dur / 1000.0, 2),
            "dl_payload_kbps_overall": round(dl_data_payload_bytes * 8 / xfer_dur / 1000.0, 2),
            "overall_content_pct_wire": overall_content_pct_wire,
            "steady_window": [steady_t0, steady_t1],
            "steady_dl_frames": len(steady_dl),
            "steady_dl_wire_bytes": sum(int(r["frame.len"]) for r in steady_dl),
            "steady_dl_pkt_rate": round(len(steady_dl) / steady_dur, 2),
            "steady_dl_kbps": round(sum(int(r["frame.len"]) for r in steady_dl) * 8 / steady_dur / 1000.0, 2),
            "ul_all_frames": len(ul_rows),
            "ul_ack_frames": ul_ack_count,
            "ul_ack_wire_bytes": ul_ack_wire_bytes,
            "ul_ack_pkt_rate_overall": round(ul_ack_count / xfer_dur, 2),
            "ul_ack_bps_overall": round(ul_ack_wire_bytes * 8 / xfer_dur, 1),
            "ul_ack_kbps_overall": round(ul_ack_wire_bytes * 8 / xfer_dur / 1000.0, 2),
            "steady_ul_ack_frames": len(steady_ul_ack),
            "steady_ul_ack_pkt_rate": round(len(steady_ul_ack) / steady_dur, 2),
            "steady_ul_ack_kbps": round(sum(int(r["frame.len"]) for r in steady_ul_ack) * 8 / steady_dur / 1000.0, 2),
            "dl_per_ack_ratio": round(dl_data_frames / ul_ack_count, 2),
            "ul_seqs_after_get": ul_seqs_after_get,
            "seq_ack_example": seq_ack_example,
        },
        "events": {
            "retransmissions": len(retrans),
            "retrans_sample": retrans[:10],
            "dup_acks": len(dup_acks),
            "dup_ack_sample": dup_acks[:10],
            "out_of_order": len(ooo),
            "ooo_sample": ooo[:10],
            "prev_unseen": len(prev_unseen),
            "sack_frames": len(sack_frames),
            "min_window": min_win,
            "max_window": max_win,
        },
        "io_bins_05s": io_bins,
        "key_frames": parsed,
    }

    OUT.write_text(json.dumps(facts, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"capture: {facts['capture']}  frames={facts['frame_count']}  duration={facts['duration_s']}s")
    print("handshake:", facts["handshake"])
    print("teardown :", facts["teardown"])
    print("typical  :", facts["typical_segment"])
    print("transfer :", {k: v for k, v in facts["transfer"].items() if k != "io_bins_05s"})
    print("events   :", facts["events"])
    for k in sorted(parsed, key=int):
        v = parsed[k]
        b = v["b"]
        opts_str = ", ".join(o["name"] + (f"={o.get('value', o.get('multiplier', ''))}" if "value" in o or "multiplier" in o else "") for o in b["options"] if o["name"] not in ("NOP", "EOL"))
        print(f"  frame {k:>4s} t={v['time_ms']:8.3f}ms {v['direction']:14s} "
              f"len={b['frame_len']:4d}B tcp_hdr={b['tcp_hdr_len']}B tcp_len={b['tcp_payload_len']:4d}B "
              f"seq={v['seq_rel']} ack={v['ack_rel']} ck={b['checksum']}(ok={b['checksum_valid']}) opts=[{opts_str}]")


if __name__ == "__main__":
    main()
