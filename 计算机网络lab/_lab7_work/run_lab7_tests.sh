#!/usr/bin/env bash
set -u

WIN_WORK="/mnt/c/University Courses/计算机网络lab/_lab7_work"
RUN_DIR="/tmp/lab7_run"
rm -rf "$RUN_DIR"
mkdir -p "$RUN_DIR"

cp "$WIN_WORK/src/server.c" "$WIN_WORK/src/client.c" "$WIN_WORK/src/Makefile" "$RUN_DIR/"
cd "$RUN_DIR" || exit 1

echo "=== ENVIRONMENT ===" > "$RUN_DIR/01_build.log"
uname -a >> "$RUN_DIR/01_build.log"
gcc --version | head -n 1 >> "$RUN_DIR/01_build.log"
echo "" >> "$RUN_DIR/01_build.log"
echo "$ make clean && make" >> "$RUN_DIR/01_build.log"
make clean && make >> "$RUN_DIR/01_build.log" 2>&1
BUILD_RC=$?
echo "MAKE_EXIT=$BUILD_RC" >> "$RUN_DIR/01_build.log"
ls -la server client >> "$RUN_DIR/01_build.log"
if [ "$BUILD_RC" -ne 0 ]; then
    cp "$RUN_DIR/01_build.log" "$WIN_WORK/"
    exit 1
fi

# Start tcpdump on loopback for ports 7701 and 7702
CAP="/tmp/Lab7_Socket.pcapng"
rm -f "$CAP"
tcpdump -i lo -nn -s 0 "(tcp port 7701 or tcp port 7702)" -w "$CAP" >/tmp/tcpdump.log 2>&1 &
TD_PID=$!
sleep 1.2

# --- Test 1: Invalid arguments & bind conflict ---
{
    echo "=== TEST 1: INVALID ARGUMENTS & BIND CONFLICT ==="
    echo "$ ./server"
    ./server 2>&1; echo "[exit=$?]"
    echo "$ ./server abc"
    ./server abc 2>&1; echo "[exit=$?]"
    echo "$ ./server 99999"
    ./server 99999 2>&1; echo "[exit=$?]"
    echo "$ ./client 127.0.0.1"
    ./client 127.0.0.1 2>&1; echo "[exit=$?]"
    echo "$ ./client 127.0.0.1 0"
    ./client 127.0.0.1 0 2>&1; echo "[exit=$?]"
    echo "$ ./client nonexistent.invalid 7701"
    ./client nonexistent.invalid 7701 < /dev/null 2>&1; echo "[exit=$?]"
} > "$RUN_DIR/02_errors.log"

# --- Start live simplex server on port 7701 ---
./server 7701 > "$RUN_DIR/server_7701.out" 2> "$RUN_DIR/server_7701.err" &
SRV_PID=$!
sleep 0.5

# Bind conflict check while port 7701 is actively listening
{
    echo "$ ./server 7701   (while PID $SRV_PID already holds port 7701)"
    ./server 7701 2>&1; echo "[exit=$?]"
} >> "$RUN_DIR/02_errors.log"

# --- Test 2: Short interactive message + double-ENTER termination ---
printf 'Hello Server from Lab7!\nSecond line check.\n\nSHOULD_NOT_BE_SENT\n' > "$RUN_DIR/t2_input.txt"
./client 127.0.0.1 7701 < "$RUN_DIR/t2_input.txt"
T2_RC=$?
sleep 0.4
T2_OUT=$(cat "$RUN_DIR/server_7701.out")

# Save Test 2 output and clear tracking offset
cp "$RUN_DIR/server_7701.out" "$RUN_DIR/t2_received.txt"
T2_BYTES=$(wc -c < "$RUN_DIR/t2_received.txt")

# --- Test 3: Large message (>20 KB) via pipe + EOF without double-ENTER ---
python3 - <<'PY'
lines = []
total = 0
i = 1
while total < 25600:
    ln = f"[LAB7-25K line {i:03d}] The quick brown fox jumps over the lazy dog 0123456789 ABCDEF.\n"
    lines.append(ln)
    total += len(ln.encode("ascii"))
    i += 1
data = "".join(lines)
with open("/tmp/lab7_run/payload_25k.txt", "wb") as f:
    f.write(data.encode("ascii"))
print("Generated payload_25k.txt bytes:", len(data.encode("ascii")), "lines:", i-1)
PY
OFF_BEFORE_T3=$(wc -c < "$RUN_DIR/server_7701.out")
./client 127.0.0.1 7701 < "$RUN_DIR/payload_25k.txt"
T3_RC=$?
sleep 0.6
tail -c +$((OFF_BEFORE_T3 + 1)) "$RUN_DIR/server_7701.out" > "$RUN_DIR/t3_received.txt"
SHA_IN=$(sha256sum "$RUN_DIR/payload_25k.txt" | awk '{print $1}')
SHA_OUT=$(sha256sum "$RUN_DIR/t3_received.txt" | awk '{print $1}')
T3_BYTES=$(wc -c < "$RUN_DIR/t3_received.txt")

# --- Test 4: 5 simultaneous concurrent clients ---
python3 - <<'PY'
for cid in range(1, 6):
    lines = [f"=== CLIENT {cid} BEGIN ===\n"]
    for j in range(1, 21):
        lines.append(f"C{cid}-L{j:02d}: Concurrent socket stress message from client #{cid} payload padding.\n")
    lines.append(f"=== CLIENT {cid} END ===\n")
    with open(f"/tmp/lab7_run/c{cid}.txt", "wb") as f:
        f.write("".join(lines).encode("ascii"))
PY
OFF_BEFORE_T4=$(wc -c < "$RUN_DIR/server_7701.out")
./client 127.0.0.1 7701 < "$RUN_DIR/c1.txt" & P1=$!
./client 127.0.0.1 7701 < "$RUN_DIR/c2.txt" & P2=$!
./client 127.0.0.1 7701 < "$RUN_DIR/c3.txt" & P3=$!
./client 127.0.0.1 7701 < "$RUN_DIR/c4.txt" & P4=$!
./client 127.0.0.1 7701 < "$RUN_DIR/c5.txt" & P5=$!
wait $P1 $P2 $P3 $P4 $P5
T4_RC=$?
sleep 0.6
tail -c +$((OFF_BEFORE_T4 + 1)) "$RUN_DIR/server_7701.out" > "$RUN_DIR/t4_received.txt"

python3 - <<'PY' > "$RUN_DIR/t4_verify.txt"
data = open("/tmp/lab7_run/t4_received.txt", "r", encoding="ascii").read()
order = []
ok_all = True
for cid in range(1, 6):
    expected = open(f"/tmp/lab7_run/c{cid}.txt", "r", encoding="ascii").read()
    pos = data.find(expected)
    if pos < 0:
        print(f"CLIENT {cid}: FAIL (not contiguous or altered)")
        ok_all = False
    else:
        order.append((pos, cid))
        print(f"CLIENT {cid}: PASS (offset={pos}, len={len(expected)})")
order.sort()
expected_total = sum(len(open(f"/tmp/lab7_run/c{i}.txt", "rb").read()) for i in range(1, 6))
print(f"TOTAL_RECEIVED={len(data)} EXPECTED_TOTAL={expected_total} EXACT_MATCH={len(data)==expected_total and ok_all}")
print("ARRIVAL_ORDER=" + " -> ".join(f"C{cid}" for _, cid in order))
PY

# --- Test 6: Hostname resolution (localhost) ---
OFF_BEFORE_T6=$(wc -c < "$RUN_DIR/server_7701.out")
printf 'Hostname localhost resolution OK.\n\n' | ./client localhost 7701
T6_RC=$?
sleep 0.4
tail -c +$((OFF_BEFORE_T6 + 1)) "$RUN_DIR/server_7701.out" > "$RUN_DIR/t6_received.txt"

# Stop simplex server
kill -TERM $SRV_PID 2>/dev/null
wait $SRV_PID 2>/dev/null

# --- Test 5: Extra Credit Duplex Communication (-d) on port 7702 ---
mkfifo "$RUN_DIR/srv_in" "$RUN_DIR/cli_in"
./server -d 7702 < "$RUN_DIR/srv_in" > "$RUN_DIR/t5_srv_recv.txt" 2> "$RUN_DIR/t5_srv.err" &
D_SRV_PID=$!
sleep 0.4
./client -d 127.0.0.1 7702 < "$RUN_DIR/cli_in" > "$RUN_DIR/t5_cli_recv.txt" 2> "$RUN_DIR/t5_cli.err" &
D_CLI_PID=$!
exec 3>"$RUN_DIR/cli_in"
exec 4>"$RUN_DIR/srv_in"
sleep 0.2
printf 'Client msg #1: Hello duplex server!\n' >&3
sleep 0.3
printf 'Server reply #1: Loud and clear!\n' >&4
sleep 0.3
printf 'Client msg #2: Sending second line.\n' >&3
sleep 0.3
printf 'Server reply #2: Duplex ACK confirmed.\n' >&4
sleep 0.3
printf '\n' >&3   # Double-ENTER ends client cleanly
sleep 0.4
exec 3>&-
exec 4>&-
wait $D_CLI_PID 2>/dev/null
D_CLI_RC=$?
kill -TERM $D_SRV_PID 2>/dev/null
wait $D_SRV_PID 2>/dev/null

# Stop tcpdump
sleep 0.8
kill -INT $TD_PID 2>/dev/null
wait $TD_PID 2>/dev/null

# Summary report
{
    echo "=== TEST 2: SHORT MESSAGE & DOUBLE-ENTER ==="
    echo "client_exit=$T2_RC received_bytes=$T2_BYTES"
    echo "received_text:"
    cat "$RUN_DIR/t2_received.txt"
    echo "contains_SHOULD_NOT_BE_SENT=$(grep -c SHOULD_NOT_BE_SENT "$RUN_DIR/t2_received.txt" || true)"
    echo ""
    echo "=== TEST 3: LARGE MESSAGE (>20 KB) SHA-256 ==="
    echo "client_exit=$T3_RC bytes_received=$T3_BYTES"
    echo "sha256_in =$SHA_IN"
    echo "sha256_out=$SHA_OUT"
    echo "sha256_match=$([ "$SHA_IN" = "$SHA_OUT" ] && echo TRUE || echo FALSE)"
    echo ""
    echo "=== TEST 4: 5 SIMULTANEOUS CLIENTS ==="
    echo "wait_exit=$T4_RC"
    cat "$RUN_DIR/t4_verify.txt"
    echo ""
    echo "=== TEST 5: DUPLEX MODE (-d) ==="
    echo "client_exit=$D_CLI_RC"
    echo "--- server stdout received ---"
    cat "$RUN_DIR/t5_srv_recv.txt"
    echo "--- client stdout received ---"
    cat "$RUN_DIR/t5_cli_recv.txt"
    echo ""
    echo "=== TEST 6: HOSTNAME localhost ==="
    echo "client_exit=$T6_RC"
    cat "$RUN_DIR/t6_received.txt"
    echo ""
    echo "=== SERVER STDERR (port 7701 / 7702) ==="
    echo "7701 err bytes=$(wc -c < "$RUN_DIR/server_7701.err")"
    echo "7702 err bytes=$(wc -c < "$RUN_DIR/t5_srv.err")"
    echo "=== TCPDUMP ==="
    cat /tmp/tcpdump.log
} > "$RUN_DIR/03_tests_summary.log"

cp "$CAP" "$WIN_WORK/Lab7_Socket.pcapng"
cp "$RUN_DIR/01_build.log" "$RUN_DIR/02_errors.log" "$RUN_DIR/03_tests_summary.log" "$RUN_DIR/payload_25k.txt" "$RUN_DIR/t4_received.txt" "$WIN_WORK/"
cat "$RUN_DIR/01_build.log"
echo "--------------------------------"
cat "$RUN_DIR/02_errors.log"
echo "--------------------------------"
cat "$RUN_DIR/03_tests_summary.log"
