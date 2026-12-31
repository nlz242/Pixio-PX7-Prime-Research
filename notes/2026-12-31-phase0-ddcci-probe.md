# 2026-12-31 — Phase 0: DDC/CI probe findings

## Environment
- Host: Windows, Python 3.15.1, `monitorcontrol` 4.2.0 (installed).
- GPU: AMD Radeon RX 6800 XT (+ SudoMaker & Sunshine virtual display drivers).
- Monitors: 2x "PX7 Prime", WMI manufacturer `HYC`, device id `HYC2700`.
  - Instance names: `DISPLAY\HYC2700\7&1f62f41e&0&UID256_0` and `...UID260_0` (different GPU outputs).

## Key findings
1. **DDC/CI works.** Both monitors answer; MCCS v2.1.
2. **Scaler is MStar** — confirmed by raw VCP capability report string "MStar".
3. Raw VCP report (monitor 0, identical on monitor 1):
   ```
   prot(monitor) type(lcd) MStar cmd(01 02 03 07 0C E3 F3)
   vcp(02 04 05 08 10 12 14(05 08 0B 0C) 16 18 1A 52
        60( 11 0F 10)
        AA(01 02) AC AE B2 B6 C6 C8 C9 D6(01 04 05) DC(00 02 03 05 ) DF FD)
   mccs_ver(2.1) mswhql(1)
   ```
   - Input select 0x60 advertises allowed values: **0x0F (DP1), 0x10 (DP2), 0x11 (HDMI1)**.
   - Note: `get_vcp_feature(0x60)` returns (current=15, **max=14**) — max field looks bogus
     (0x0E is not in the allowed list). Possibly a firmware quirk or parser artifact.
   - Vendor-ish codes present: 0x52, 0xAA, 0xAC, 0xAE, 0xB2, 0xB6, 0xC6, 0xC8, 0xC9,
     0xD6, 0xDC, 0xDF, 0xFD — candidates for vendor extensions (explore later).
   - Extra MCCS "cmd" bytes advertised: 01 02 03 07 0C E3 F3 (software app control etc.).
4. **Reads work**: input=0x0F (DP1), luminance=80, contrast=50, power=on. Luminance write
   80->81 sticks and reads back (so DDC/CI *writes* generally function).
5. **Input-select writes are ambiguous**:
   - `set_vcp_feature(0x60, 0x11)` and `(0x60, 0x10)` return OK (no error).
   - Immediately after the write, reading 0x60 sometimes fails with
     "invalid value in command field", then stabilizes reading **15 (DP1)** again.
   - Writing 0x0F (DP1, already active) itself raised the same DDC error once.
   - Interpretation A: monitor ignores 0x60 writes entirely (firmware no-op) and the transient
     read error is just DDC noise.
   - Interpretation B: monitor *does* switch, but target input (DP2/HDMI1) is not connected,
     so auto-source falls back to DP1 within ~1s, and 0x60 then truthfully reports DP1.
   - **Cannot distinguish from software alone** — need physical observation (did screens blink?)
     or connect a cable to DP2/HDMI1 and retest.

## Next steps
- [ ] Ask owner: which inputs are cabled? did screens blink during tests? OSD auto-source on?
- [ ] If DP2 is free: cable one monitor to DP2, retest write 0x10 — if it sticks at 16, VCP
      input select WORKS and the whole project may reduce to "use VCP 0x60".
- [ ] Explore vendor VCP codes (0x52, 0xAA, 0xAC, 0xAE, 0xB2, 0xB6, 0xC6, 0xC8, 0xC9, 0xD6,
      0xDC, 0xDF, 0xFD) — read-only sweep first.
- [ ] Dump EDID per monitor (not done yet).
- [ ] If VCP 0x60 truly no-ops: move to Phase 1 (UART on MStar scaler PCB).

## Tools
- `tools/probe_vcp.py` — read-only capability probe (+ optional --write tests).
- Raw dumps in `probes/vcp-probe-*.json`.
