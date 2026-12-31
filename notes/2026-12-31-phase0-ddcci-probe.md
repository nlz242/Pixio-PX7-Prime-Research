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

---

## Addendum (same day, later): conclusive tests

### Test results
1. **Write 0x60=0x10 (DP2) while on DP1** → returns OK, screen unchanged, readback stays 15.
   Owner confirmed visually: "both still show this PC's desktop unchanged".
2. **Burst writes** (0x60=0x10 x5, 400ms apart) → all OK, readback still 15, no screen change.
3. **OSD switch to DP2 (manual joystick)** → screen switches fine. Then **all DDC reads over
   the DP1 cable fail** ("invalid value in command field", 15/15 failures over 30s), while
   writes still return OK but have no effect.
4. **Write 0x60=0x0F while monitor displays DP2** → OK, screen stays on DP2.
5. **OSD switch back to DP1** → DDC reads work again immediately.
6. Luminance write 80→81 works and sticks (when DP1 active).

### DDC gating rule discovered
**DDC/CI (reads at least) only functions on the monitor while DP1 is the active input.**
When the active input is DP2/HDMI1, the DP1 AUX channel gets no valid DDC/CI responses.
Consequence: we cannot query or control a monitor while it is displaying another input —
unless we cable the *target* input to the controlling PC (impossible for all inputs at once).

### Vendor VCP sweep (monitor 0, read-only)
```
0x02=1/2  0x04=0/255  0x05=0/1  0x08=0/255  0x10=80/100  0x12=50/100
0x14=5/12 0x16=46/100 0x18=47/100 0x1A=50/100 0x52=0/255 0x60=15/14
0xAA=1/255 0xAC=17692/3 0xAE=14678/0 0xB2=1/8 0xB6=3/5 0xC6=17868/65535
0xC8=22021/0 0xC9=0/65535 0xD6=1/255 0xDC=0/255 0xDF=513/255 0xFD=116/65535
0x6C=50/255 (unadvertised but responds!)
0x62,0x6D,0x86,0x87,0x88,0x8D,0x8E,0xEF,0xF1,0xF3,0xF8 -> not supported
```
- 16-bit-looking values (0xAC, 0xC6, 0xC8, 0xDF, 0xFD) suggest vendor telemetry/extended
  data, not input control. No obvious alternate input-select code found by reading alone.
- 0x6C responds although unadvertised — worth a cautious write test later.

### CONCLUSION (Phase 0 verdict)
**VESA VCP 0x60 is advertised and accepted at the I2C level but ignored by the MStar
firmware for actual mux switching.** The owner's original impression ("no VESA VCP support")
is confirmed for input control. Brightness/contrast/etc. DO work over DDC/CI when DP1 is
active — so DDC/CI itself is fine; only input-select is dead.

### Phase 1 plan (hardware)
- [ ] Open monitor back cover; photograph main PCB: scaler chip marking (MStar part #),
      SPI flash chip (part #), UART test pads (TX/RX/GND), any internal headers.
- [ ] Check for a hidden factory/service menu in the OSD (some MStar panels: hold joystick
      in a corner, or key combo).
- [ ] Identify UART protocol: MStar scalers often expose a factory UART (commonly 115200 8N1,
      3.3V logic). If found: USB-TTL adapter (e.g. CP2102/CH343), log boot messages,
      look for commands that switch input mux.
- [ ] If UART yields a command interface → test input switching over it from Windows
      (USB-TTL on the PC side; note: monitor must be disassembled or pads accessible).
- [ ] Fallback: SPI flash dump (CH341A) → analyze firmware for 0x60 handler → patch to
      actually switch the mux (Phase 2).
- [ ] Alternative cheap trick to evaluate: since DDC only works on active input, a
      *second* control path (UART/HID) is mandatory for switching *away* from DP1.

### EDID dump (completed)
- Both monitors: identical EDID (md5 45b764cde5ed146a61f45909c452c6e2), 256 bytes (1 CEA ext).
- PnP manufacturer `IZD`, product code `0x2700`, serial 0x00000000, week 21 / 2019,
  EDID v1.4, 60x34 cm (~27"), video-input-def says analog (quirk).
- Saved: `probes/edid-HYC2700-2019w21.bin`
