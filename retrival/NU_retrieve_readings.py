#!/usr/bin/env python3
import os, sys, argparse, math
from datetime import datetime, timezone
from decimal import Decimal
from web3 import Web3
from dotenv import load_dotenv

# ---------- helpers ----------
def ts_iso(ts: int) -> str:
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat(timespec="seconds")

def log(msg: str):  # simple timestamped logger
    print(f"[{datetime.now(timezone.utc).isoformat(timespec='seconds')}] {msg}")

def wei_to_eth(wei): return Decimal(wei) / Decimal(10**18)

# ---------- CLI ----------
p = argparse.ArgumentParser(description="Retrieve & summarize on-chain sensor readings (fast reverse scan).")
p.add_argument("--from", dest="from_ts", type=int, required=True, help="Inclusive start UNIX timestamp (UTC).")
p.add_argument("--to", dest="to_ts", type=int, required=True, help="Inclusive end UNIX timestamp (UTC).")
p.add_argument("--threshold", type=float, default=25.0, help="Temperature threshold '>' filter (default 25.0C).")
p.add_argument("--rpc", default=None, help="Optional RPC URL (defaults to SEPOLIA_RPC_URL env).")
p.add_argument("--timeout", type=int, default=10, help="HTTP RPC timeout seconds (default 10).")
p.add_argument("--outdir", default="retrieve", help="Folder to save a human-readable TXT report (default: retrieve/).")
args = p.parse_args()

FROM = args.from_ts
TO   = args.to_ts
THRESH = args.threshold

# ---------- Web3 & contract ----------
load_dotenv()
RPC = args.rpc or os.getenv("SEPOLIA_RPC_URL")
if not RPC:
    print("Missing RPC. Provide --rpc or set SEPOLIA_RPC_URL in .env", file=sys.stderr)
    sys.exit(1)

w3 = Web3(Web3.HTTPProvider(RPC, request_kwargs={"timeout": args.timeout}))
try:
    chain_id = w3.eth.chain_id
except Exception as e:
    print(f"Could not connect to RPC: {e}", file=sys.stderr)
    sys.exit(1)

log(f"Connected to chain_id={chain_id}")
CONTRACT_ADDRESS = Web3.to_checksum_address("0x46Fd3b2Ca015282E71DeDCB7D6861a605b30BB77")

abi = [
    {"anonymous": False,"inputs":[
        {"indexed": False,"internalType":"string","name":"sensorType","type":"string"},
        {"indexed": False,"internalType":"string","name":"data","type":"string"},
        {"indexed": False,"internalType":"uint256","name":"timestamp","type":"uint256"}],
     "name":"DataStored","type":"event"},
    {"inputs":[],"name":"getCount","outputs":[{"internalType":"uint256","name":"","type":"uint256"}],
     "stateMutability":"view","type":"function"},
    {"inputs":[{"internalType":"uint256","name":"index","type":"uint256"}],
     "name":"getReading","outputs":[
        {"internalType":"string","name":"","type":"string"},
        {"internalType":"string","name":"","type":"string"},
        {"internalType":"uint256","name":"","type":"uint256"}],
     "stateMutability":"view","type":"function"},
]
contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=abi)

log(f"Window: {ts_iso(FROM)} → {ts_iso(TO)}")

try:
    total = contract.functions.getCount().call()
except Exception as e:
    print(f"Failed to call getCount(): {e}", file=sys.stderr)
    sys.exit(1)

log(f"Total on-chain rows: {total}")

# ---------- reverse scan with early exit ----------
matched = []          # all rows within [FROM, TO]
temps_over = []       # temperature rows > THRESH within [FROM, TO]
door_rows = []        # door rows within [FROM, TO] for interval compression

# progress cadence
every = max(1, total // 50)  # ~2% progress steps

for i, idx in enumerate(range(total - 1, -1, -1)):
    if i % every == 0:
        log(f"…reading {i}/{total}")

    try:
        sType, data, ts = contract.functions.getReading(idx).call()
    except Exception as e:
        log(f"   ⚠️ read idx={idx} failed: {e}")
        continue

    ts = int(ts)

    # NEWEST entries first. If ts > TO (after window), skip & continue backwards.
    if ts > TO:
        continue

    # Once we drop below FROM, we can stop (assuming append-only chronological writes).
    if ts < FROM:
        break

    # In window → collect
    row = {"idx": idx, "sensorType": sType, "data": data, "timestamp": ts}
    matched.append(row)

    if sType == "Temperature":
        try:
            val = float(data)
            if val > THRESH:
                temps_over.append({"timestamp": ts, "value": val})
        except:
            pass

    if sType == "Door":
        door_rows.append({"timestamp": ts, "state": data})

log(f"Done. Matched {len(matched)} rows in the window.")

# ---------- summarize temperatures ----------
temps_over.sort(key=lambda r: r["timestamp"])
temp_summary_lines = []
if temps_over:
    temp_summary_lines.append(f"Temperature > {THRESH}°C count: {len(temps_over)}")
    temp_summary_lines.append("Examples (first 5):")
    for t in temps_over[:5]:
        temp_summary_lines.append(f"  - {ts_iso(t['timestamp'])} → {t['value']}°C")
else:
    temp_summary_lines.append(f"No temperatures > {THRESH}°C in window.")

# ---------- compress door “Open” runs ----------
# We have 10s-sampled states. Compress consecutive 'Open' into intervals.
door_rows.sort(key=lambda r: r["timestamp"])  # oldest → newest
intervals = []
current = None  # {"start": ts, "end": ts}

for r in door_rows:
    st = str(r["state"]).strip()
    ts = r["timestamp"]

    if st == "Open":
        if current is None:
            current = {"start": ts, "end": ts}
        else:
            # extend if consecutive (allow <=20s gap just in case one sample missing)
            if ts - current["end"] <= 20:
                current["end"] = ts
            else:
                intervals.append(current)
                current = {"start": ts, "end": ts}
    else:
        # Closed → close any open run
        if current is not None:
            intervals.append(current)
            current = None

# close trailing run
if current is not None:
    intervals.append(current)

door_summary_lines = []
if intervals:
    door_summary_lines.append(f"Door 'Open' intervals: {len(intervals)}")
    show = intervals[:10]
    for it in show:
        dur = it["end"] - it["start"]
        door_summary_lines.append(
            f"  - {ts_iso(it['start'])} → {ts_iso(it['end'])}  (≈{dur}s)"
        )
    if len(intervals) > len(show):
        door_summary_lines.append(f"  …and {len(intervals) - len(show)} more.")
else:
    door_summary_lines.append("No door 'Open' intervals in window.")

# ---------- print concise summary ----------
print()
print("===== SUMMARY =====")
print(f"Time window: {ts_iso(FROM)} → {ts_iso(TO)}")
print(f"Matched rows: {len(matched)}")
print()
print("— Temperature —")
for line in temp_summary_lines:
    print(line)
print()
print("— Door —")
for line in door_summary_lines:
    print(line)
print("===================")

# ---------- write a TXT report to retrieve/ ----------
os.makedirs(args.outdir, exist_ok=True)
report_path = os.path.join(args.outdir, f"retrieve_{FROM}_{TO}.txt")

with open(report_path, "w", encoding="utf-8") as f:
    f.write(f"Time window: {ts_iso(FROM)} → {ts_iso(TO)}\n")
    f.write(f"Matched rows: {len(matched)}\n\n")

    f.write(f"Temperature > {THRESH}°C\n")
    for line in temp_summary_lines:
        f.write(line + "\n")
    f.write("\n")

    f.write("Door 'Open' intervals\n")
    for line in door_summary_lines:
        f.write(line + "\n")
    f.write("\n")

    f.write("First 20 matched rows (chrono):\n")
    for r in sorted(matched, key=lambda x: x["timestamp"])[:20]:
        f.write(f"  - {ts_iso(r['timestamp'])}  {r['sensorType']}: {r['data']}\n")

