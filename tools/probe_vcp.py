"""Phase 0 probe: enumerate monitors, dump VCP capability report, test input select (0x60).

Usage: python tools/probe_vcp.py [--write]
  --write : attempt VCP 0x60 writes (input switching), not just reads.
"""
import sys, json, datetime

from monitorcontrol import get_monitors, get_input_name

def describe_caps(caps):
    out = {}
    def rec(obj, prefix=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                rec(v, f"{prefix}{k}=" if prefix else str(k))
        else:
            out[prefix] = str(obj)
    rec(caps)
    return out

def probe(m, idx):
    r = {"index": idx, "capabilities": {}, "reads": {}, "errors": []}
    try:
        with m:
            try:
                r["capabilities"] = describe_caps(m.get_vcp_capabilities())
            except Exception as e:
                r["errors"].append(f"get_vcp_capabilities: {e!r}")
            for label, fn in [("input_source", m.get_input_source),
                              ("luminance", m.get_luminance),
                              ("contrast", m.get_contrast),
                              ("power_mode", m.get_power_mode)]:
                try:
                    r["reads"][label] = str(fn())
                except Exception as e:
                    r["errors"].append(f"{label}: {e!r}")
    except Exception as e:
        r["errors"].append(f"open: {e!r}")
    return r

def main():
    do_write = "--write" in sys.argv
    monitors = get_monitors()
    print(f"Found {len(monitors)} monitor(s)\n")
    results = []
    for i, m in enumerate(monitors):
        print(f"=== Monitor {i} ===")
        r = probe(m, i)
        print(json.dumps(r, indent=2))
        results.append(r)

        if do_write and not r["errors"]:
            print(f"--- write test on monitor {i} ---")
            try:
                with m:
                    cur = m.get_input_source()
                    print("current input:", cur, get_input_name(cur) if cur is not None else "")
                    for target in (0x0F, 0x11, 0x12, 0x10):  # DP1?, HDMI1, HDMI2, VGA/DP2 guesses
                        try:
                            m.set_input_source(target)
                            after = m.get_input_source()
                            print(f"set_input_source(0x{target:02X}) -> now {after} "
                                  f"({get_input_name(after)})")
                        except Exception as e:
                            print(f"set_input_source(0x{target:02X}) failed: {e!r}")
            except Exception as e:
                print("write test error:", repr(e))
        print()

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = f"probes/vcp-probe-{stamp}.json"
    with open(path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved -> {path}")

if __name__ == "__main__":
    main()
