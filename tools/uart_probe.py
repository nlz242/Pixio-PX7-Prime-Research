"""Phase 1: UART probe for the MStar scaler on the PX7 Prime.

Usage:
  python tools/uart_probe.py --list                 # list serial ports
  python tools/uart_probe.py --port COM5 [--baud 115200] [--log FILE]
                                                    # open port, log traffic; press Ctrl+C to stop
  python tools/uart_probe.py --port COM5 --tx "..." # send raw bytes (hex or ASCII) then listen 5s

Typical MStar factory UART: 3.3V logic, 8N1, 115200 baud (verify with logic
analyzer/oscilloscope if no boot chatter appears; try 9600/57600/230400 too).
"""
import argparse, sys, time

try:
    import serial
except ImportError:
    sys.exit("pip install pyserial first")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--log")
    ap.add_argument("--tx", help="bytes to send (hex like 'aa bb' or plain text)")
    ap.add_argument("--listen", type=float, default=5.0)
    a = ap.parse_args()

    if a.list or not a.port:
        for p in serial.tools.list_ports.comports():
            print(f"{p.device}: {p.description} hwid={p.hwid}")
        if not a.port:
            return

    ser = serial.Serial(a.port, a.baud, timeout=0.2)
    print(f"opened {a.port} @ {a.baud}")
    logf = open(a.log, "ab") if a.log else None

    if a.tx:
        data = bytes.fromhex(a.tx.replace(" ", "")) if all(
            c in "0123456789abcdefABCDEF " for c in a.tx) else a.tx.encode()
        ser.write(data)
        print(f"sent {data.hex()}")

    t_end = time.time() + a.listen
    try:
        while time.time() < t_end:
            chunk = ser.read(4096)
            if chunk:
                sys.stdout.write(repr(chunk) + "\n")
                if logf: logf.write(chunk); logf.flush()
    except KeyboardInterrupt:
        pass
    finally:
        ser.close()
        if logf: logf.close()

if __name__ == "__main__":
    main()
