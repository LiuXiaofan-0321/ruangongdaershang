# -*- coding: utf-8 -*-
"""capture_lab6.py - capture complete TCP connection (HTTP download) on WLAN."""
import subprocess
import time
from pathlib import Path

TSHARK = r"C:\Program Files\Wireshark\tshark.exe"
WORK = Path(r"C:\University Courses\计算机网络lab\_lab6_work")
CAP = WORK / "Lab6_TCP.pcapng"
DL = WORK / "nginx-1.26.2.tar.gz"
LOG = WORK / "curl_download.txt"

WLAN_IF = r"\Device\NPF_{C59C96C9-17AD-4F4E-ADD7-2E166380D039}"
HOST_IP = "172.31.106.6"
REMOTE_HOST = "nginx.org"
REMOTE_IP = "3.136.61.53"
URL = "http://nginx.org/download/nginx-1.26.2.tar.gz"


def main():
    for f in (CAP, DL):
        if f.exists():
            f.unlink()

    print(f"Starting tshark capture on WLAN (filter: tcp and host {REMOTE_IP})...")
    p = subprocess.Popen([
        TSHARK, "-i", WLAN_IF,
        "-f", f"tcp and host {REMOTE_IP}",
        "-p", "-a", "duration:75",
        "-w", str(CAP),
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")

    time.sleep(2.5)
    t0 = time.time()
    cmd = [
        "curl.exe", "-4", "--noproxy", "*", "--interface", HOST_IP,
        "--resolve", f"{REMOTE_HOST}:80:{REMOTE_IP}",
        "--max-time", "68",
        "-o", str(DL),
        "-w", "http_code=%{http_code}\nsize_download=%{size_download}\ntime_total=%{time_total}\nspeed_download=%{speed_download}\nremote_ip=%{remote_ip}\nremote_port=%{remote_port}\nlocal_ip=%{local_ip}\nlocal_port=%{local_port}\n",
        URL,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=70)
    elapsed = time.time() - t0
    LOG.write_text(
        "$ curl.exe -4 --noproxy \"*\" --interface 172.31.106.6 "
        f"--resolve nginx.org:80:{REMOTE_IP} -o nginx-1.26.2.tar.gz {URL}\n\n"
        + res.stdout.strip() + f"\nwall_elapsed={elapsed:.3f}s\n",
        encoding="utf-8",
    )
    print(res.stdout.strip())
    stdout, stderr = p.communicate(timeout=80)
    print("tshark rc:", p.returncode, "stderr:", stderr.strip())

    # Quick summary
    chk = subprocess.run([
        TSHARK, "-r", str(CAP), "-T", "fields",
        "-e", "frame.number", "-e", "tcp.flags.syn", "-e", "tcp.flags.fin",
        "-e", "tcp.flags.reset", "-e", "tcp.srcport", "-e", "tcp.dstport", "-e", "tcp.len"
    ], capture_output=True, text=True, encoding="utf-8", errors="replace")
    rows = chk.stdout.splitlines()
    print(f"Captured {len(rows)} TCP frames")
    print("First 5:", rows[:5])
    print("Last 6 :", rows[-6:])


if __name__ == "__main__":
    main()
