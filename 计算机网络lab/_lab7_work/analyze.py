# -*- coding: utf-8 -*-
"""analyze.py - parse Lab7_Socket.pcapng streams and build facts.json."""
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TSHARK = r"C:\Program Files\Wireshark\tshark.exe"
WORK = Path(r"C:\University Courses\计算机网络lab\_lab7_work")
CAP = WORK / "Lab7_Socket.pcapng"

def run_tshark(args):
    r = subprocess.run([TSHARK, "-r", str(CAP)] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    return r.stdout

# Export packet summary fields
fields = [
    "-T", "fields", "-E", "separator=\t", "-E", "occurrence=f",
    "-e", "frame.number",
    "-e", "frame.time_relative",
    "-e", "frame.len",
    "-e", "tcp.stream",
    "-e", "ip.src",
    "-e", "ip.dst",
    "-e", "tcp.srcport",
    "-e", "tcp.dstport",
    "-e", "tcp.seq",
    "-e", "tcp.ack",
    "-e", "tcp.len",
    "-e", "tcp.flags.str",
    "-e", "tcp.window_size",
    "-e", "tcp.options.mss_val",
    "-e", "ip.id",
    "-e", "ip.ttl",
    "-e", "tcp.checksum",
]
raw = run_tshark(fields)

frames = []
streams = defaultdict(list)
for line in raw.splitlines():
    if not line.strip():
        continue
    parts = line.split("\t")
    if len(parts) < 17:
        parts += [""] * (17 - len(parts))
    f = {
        "frame": int(parts[0]),
        "t": float(parts[1]),
        "len": int(parts[2]),
        "stream": int(parts[3]) if parts[3] != "" else -1,
        "ip_src": parts[4],
        "ip_dst": parts[5],
        "src_port": int(parts[6]) if parts[6] else 0,
        "dst_port": int(parts[7]) if parts[7] else 0,
        "seq": int(parts[8]) if parts[8] != "" else 0,
        "ack": int(parts[9]) if parts[9] != "" else 0,
        "tcp_len": int(parts[10]) if parts[10] != "" else 0,
        "flags": parts[11],
        "win": int(parts[12]) if parts[12] else 0,
        "mss": int(parts[13]) if parts[13] else None,
        "ip_id": parts[14],
        "ttl": int(parts[15]) if parts[15] else 0,
        "cksum": parts[16],
    }
    frames.append(f)
    streams[f["stream"]].append(f)

stream_summaries = []
for sid in sorted(streams.keys()):
    sfs = streams[sid]
    if sid < 0 or not sfs:
        continue
    syn = sfs[0]
    srv_port = syn["dst_port"]
    cli_port = syn["src_port"]
    c2s_bytes = sum(x["tcp_len"] for x in sfs if x["src_port"] == cli_port)
    s2c_bytes = sum(x["tcp_len"] for x in sfs if x["src_port"] == srv_port)
    c2s_data_frames = [x for x in sfs if x["src_port"] == cli_port and x["tcp_len"] > 0]
    s2c_data_frames = [x for x in sfs if x["src_port"] == srv_port and x["tcp_len"] > 0]
    max_tcp_len = max((x["tcp_len"] for x in sfs), default=0)
    mss_vals = sorted(set(x["mss"] for x in sfs if x["mss"] is not None))
    syn_t = sfs[0]["t"]
    synack_t = sfs[1]["t"] if len(sfs) > 1 else syn_t
    dur_ms = round((sfs[-1]["t"] - sfs[0]["t"]) * 1000, 3)
    hs_rtt_ms = round((synack_t - syn_t) * 1000, 3)

    # Label stream based on observed byte count & port
    if srv_port == 7702:
        label = "Test 5: Duplex (-d)"
    elif c2s_bytes == 43:
        label = "Test 2: Short + Enter×2"
    elif c2s_bytes >= 25000:
        label = "Test 3: 25 KB Pipe"
    elif c2s_bytes == 1504:
        label = "Test 4: Concurrent Client"
    elif c2s_bytes == 34:
        label = "Test 6: localhost"
    else:
        label = "Other"

    stream_summaries.append({
        "stream": sid,
        "label": label,
        "cli_port": cli_port,
        "srv_port": srv_port,
        "frame_start": sfs[0]["frame"],
        "frame_end": sfs[-1]["frame"],
        "frame_count": len(sfs),
        "t_start_s": round(sfs[0]["t"], 6),
        "t_end_s": round(sfs[-1]["t"], 6),
        "duration_ms": dur_ms,
        "hs_rtt_ms": hs_rtt_ms,
        "c2s_bytes": c2s_bytes,
        "s2c_bytes": s2c_bytes,
        "c2s_data_frames": len(c2s_data_frames),
        "s2c_data_frames": len(s2c_data_frames),
        "max_tcp_len": max_tcp_len,
        "mss_vals": mss_vals,
    })

# Find Test 3 stream and list its data segment lengths
t3 = [s for s in stream_summaries if s["c2s_bytes"] >= 25000][0]
t3_frames = [
    {"frame": x["frame"], "t_ms": round((x["t"] - t3["t_start_s"]) * 1000, 3), "dir": "c2s" if x["src_port"] == t3["cli_port"] else "s2c",
     "seq": x["seq"], "ack": x["ack"], "tcp_len": x["tcp_len"], "frame_len": x["len"], "flags": x["flags"]}
    for x in streams[t3["stream"]]
]

# Find Test 5 duplex stream and list all frames
t5 = [s for s in stream_summaries if s["srv_port"] == 7702][0]
t5_frames = [
    {"frame": x["frame"], "t_ms": round((x["t"] - t5["t_start_s"]) * 1000, 3), "dir": "c2s" if x["src_port"] == t5["cli_port"] else "s2c",
     "seq": x["seq"], "ack": x["ack"], "tcp_len": x["tcp_len"], "frame_len": x["len"], "flags": x["flags"]}
    for x in streams[t5["stream"]]
]

# Find Test 2 stream frames
t2 = [s for s in stream_summaries if s["c2s_bytes"] == 43][0]
t2_frames = [
    {"frame": x["frame"], "t_ms": round((x["t"] - t2["t_start_s"]) * 1000, 3), "dir": "c2s" if x["src_port"] == t2["cli_port"] else "s2c",
     "seq": x["seq"], "ack": x["ack"], "tcp_len": x["tcp_len"], "frame_len": x["len"], "flags": x["flags"]}
    for x in streams[t2["stream"]]
]

# Check payload_25k SHA-256
p25 = (WORK / "payload_25k.txt").read_bytes()
sha_25k = hashlib.sha256(p25).hexdigest()

# Check source file stats
def file_stats(p):
    txt = p.read_text(encoding="utf-8")
    return {"lines": len(txt.splitlines()), "bytes": p.stat().st_size}

# Count concurrent streams
t4_streams = [s for s in stream_summaries if s["c2s_bytes"] == 1504]

# TCP retrans / dupack / ooo
def count_filter(expr):
    out = run_tshark(["-Y", expr, "-T", "fields", "-e", "frame.number"])
    return len([x for x in out.splitlines() if x.strip()])

events = {
    "retransmissions": count_filter("tcp.analysis.retransmission"),
    "dup_acks": count_filter("tcp.analysis.duplicate_ack"),
    "out_of_order": count_filter("tcp.analysis.out_of_order"),
    "zero_window": count_filter("tcp.analysis.zero_window"),
    "resets": count_filter("tcp.flags.reset==1"),
}

# Number concurrent clients cleanly
for idx, s in enumerate(t4_streams, 1):
    s["label"] = f"Test 4: Client #{idx}"

facts = {
    "capture": CAP.name,
    "capture_bytes": CAP.stat().st_size,
    "total_frames": len(frames),
    "duration_s": round(frames[-1]["t"] - frames[0]["t"], 3),
    "stream_count": len(stream_summaries),
    "streams": stream_summaries,
    "t2_stream": t2,
    "t2_frames": t2_frames,
    "t3_stream": t3,
    "t3_frames": t3_frames,
    "t4_streams": t4_streams,
    "t5_stream": t5,
    "t5_frames": t5_frames,
    "payload_25k": {
        "bytes": len(p25),
        "lines": len(p25.splitlines()),
        "sha256": sha_25k,
    },
    "events": events,
    "src_stats": {
        "server.c": file_stats(WORK / "src" / "server.c"),
        "client.c": file_stats(WORK / "src" / "client.c"),
        "Makefile": file_stats(WORK / "src" / "Makefile"),
    },
}

out_path = WORK / "facts.json"
out_path.write_text(json.dumps(facts, indent=2, ensure_ascii=False), encoding="utf-8")

print(f"WROTE {out_path}")
print(f"Total frames: {facts['total_frames']}  Streams: {facts['stream_count']}  Duration: {facts['duration_s']} s")
print("Events:", events)
print("Payload 25k:", facts["payload_25k"])
print("\nStreams summary:")
for s in stream_summaries:
    print(f"  stream {s['stream']}: {s['label']:20s} :{s['cli_port']}->{s['srv_port']} frames {s['frame_start']}-{s['frame_end']} ({s['frame_count']}) c2s={s['c2s_bytes']}B s2c={s['s2c_bytes']}B c2s_pkts={s['c2s_data_frames']} s2c_pkts={s['s2c_data_frames']} max_seg={s['max_tcp_len']}B mss={s['mss_vals']} rtt={s['hs_rtt_ms']}ms dur={s['duration_ms']}ms")
