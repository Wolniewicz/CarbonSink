"""USB receipt timestamps are UTC. Sensor timestamps are board uptime."""
import argparse
import csv

from datetime import datetime, timezone

FIELDS = ("run_id sequence timestamp_utc uptime_ms sensor_a_id sensor_b_id "
          "a_ppm b_ppm a_temp_C b_temp_C a_rh_pct b_rh_pct control_minus_test_ppm "
          "pressure_hPa flow_control_L_min flow_test_L_min status flags "
          "a_ms b_ms control_sensor").split()


def parse(line, run, control="A", previous=None):
    parts = line.strip().split(",")
    if len(parts) != 14 or parts[0] != "CS" or control not in ("A", "B"):
        raise ValueError("bad frame or assignment")
    seq, now, pressure = map(int, parts[1:4])
    if min(seq, now) < 0 or (pressure and not 700 <= pressure <= 1400):
        raise ValueError("bad metadata")
    row = dict(run_id=run, sequence=seq, uptime_ms=now, pressure_hPa=pressure or "",
               sensor_a_id="A-ch0", sensor_b_id="B-ch1", control_sensor=control,
               timestamp_utc=datetime.now(timezone.utc).isoformat(),
               control_minus_test_ppm="")
    flags = []
    if previous is not None and seq != previous + 1:
        flags.append("restart" if seq <= previous else "gap")
    for key, start in (("a", 4), ("b", 9)):
        status, stamp, ppm, temp, rh = parts[start:start+5]
        if status != "OK":
            if status not in {"INIT", "I2C", "NOT_READY", "READ_ERROR"} or any((stamp, ppm, temp, rh)):
                raise ValueError("invalid fault")
            flags.append(key + "_" + status)
            continue
        t = int(stamp)
        c, h, r = map(float, (ppm, temp, rh))
        row.update({key+"_ms": t, key+"_ppm": c, key+"_temp_C": h, key+"_rh_pct": r})
        if (now - t) % 2**32 > 2000:
            flags.append(key+"_stale")
        if not 400 <= c <= 10000:
            flags.append(key+"_ppm_range")
        if not 0 <= h <= 50:
            flags.append(key+"_temperature")
        if not 0 <= r <= 100:
            flags.append(key+"_humidity")
        if r >= 95:
            flags.append(key+"_condensation_risk")
    if not flags:
        age = lambda k: (now - row[k+"_ms"]) % 2**32
        if abs(age("a") - age("b")) > 1000:
            flags.append("skew")
        else:
            delta = row["a_ppm"] - row["b_ppm"]
            row["control_minus_test_ppm"] = delta if control == "A" else -delta
    row.update(status="INVALID" if flags else "OK", flags="|".join(flags))
    return row


def main():
    import serial
    args = argparse.ArgumentParser()
    args.add_argument("port")
    args.add_argument("run_id")
    args.add_argument("--control", choices=["A", "B"], default="A")
    opts = args.parse_args()
    previous = None
    total = valid = rejected = 0
    with serial.Serial(opts.port, 115200, timeout=4) as usb, open(
            opts.run_id + ".csv", "x", newline="") as output:
        writer = csv.DictWriter(output, FIELDS)
        writer.writeheader()
        try:
            while True:
                line = usb.readline().decode("ascii", errors="replace").strip()
                if not line.startswith("CS,"):
                    print(line or "USB timeout")
                    continue
                try:
                    row = parse(line, opts.run_id, opts.control, previous)
                except ValueError:
                    rejected += 1
                    print("Malformed frame", line)
                    continue
                writer.writerow(row)
                output.flush()
                previous = row["sequence"]
                total += 1
                valid += row["status"] == "OK"
                print(previous, row["status"], row["flags"], row["control_minus_test_ppm"])
        except KeyboardInterrupt:
            pass
        finally:
            print(f"{valid}/{total} valid pairs, {rejected} malformed frames")


if __name__ == "__main__":
    main()
