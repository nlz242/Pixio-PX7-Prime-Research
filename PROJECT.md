# Pixio PX7 Prime — Project Briefing

> **Read this first.** Every agent (human or AI) working in this folder should read this file
> before doing anything. Keep it updated as the project evolves.
>
> Last updated: 2026-12-31

## 1. Project goal

**Primary objective:** Switch monitor inputs programmatically from a Windows host PC.

The monitors are **Pixio PX7 Prime** gaming monitors. They appear **not to support VESA MCCS**
(Monitor Configuration Command Set, "VESA VCP" / DDC/CI control commands) in the standard way —
i.e. the usual `WriteCommand(0x60, input_source)` approach may not work, or the DDC/CI channel
may be absent/non-standard.

**Stretch goal:** Dump the monitor firmware from the panel and, if needed, write a custom
firmware to add the missing VCP functionality.

## 2. Hardware background

- **Monitor:** Pixio PX7 Prime — 27" 1440p 240Hz IPS gaming monitor (VA variants exist;
  confirm exact model/revision on the unit before relying on specs).
- Common Pixio panels of this family use **Mstar/MTK scalar chips** (e.g. MST-series scalers).
  This is a hypothesis to verify, not a confirmed fact.
- The monitor has multiple inputs (at least HDMI x2 + DisplayPort, per typical PX7 Prime).
- The host OS for control is **Windows**.

## 3. Why VESA VCP might "not work" — known possibilities to investigate

1. **DDC/CI is disabled in the OSD** (common; check the OSD for a "DDC/CI" toggle).
2. The monitor responds to DDC/CI but exposes **few or no VCP codes** (empty/limited capability
   report), especially for input select (VCP code 0x60).
3. The input-select VCP code exists but **doesn't actually switch** the mux (firmware ignores it).
4. DDC/CI is blocked through **KVMs, adapters, DP-to-HDMI converters**, or certain cable/DP
   versions.
5. Some monitors only handle input switching via their **own USB/serial/hid protocol** or via
   vendor software.

## 4. Work plan / research roadmap

### Phase 0 — Baseline probing (do this first)
- [ ] Identify exact monitor model/revision (photos of label, EDID dump).
- [ ] Dump **EDID** and analyze (does DDC support bit say the monitor has DDC? what CEA/VESA
      blocks exist?).
- [ ] Enumerate VCP capability report (code 0x02) via DDC/CI — which codes are supported?
- [ ] Try reading/writing VCP 0x60 (input source) directly.
- [ ] Test with multiple cables/ports; test through any KVM/dock in the signal chain.
- [ ] Tools on Windows: off-the-shelf first — `ControlMyMonitor` (NirSoft),
      `ClickMonitorDDC`, or `wormly/monitor-control` scripts; for scripted control use
      **Python + `pyDDC`** (or a small C tool using the Windows DDC/CI IOCTLs over the GPU's
      monitor device interface).

### Phase 1 — Find alternative control channels
- [ ] Check if the monitor exposes **USB HID** (some Pixio models have USB hubs; does DDC get
      tunneled over USB?).
- [ ] Investigate **serial/UART** access: open the shell, look for UART test pads on the
      scaler PCB (very common on Mstar-based monitors: TX/RX/GND at 3.3V, often 115200 baud).
- [ ] Look for **vendor software** (Pixio "Screen+Rail" or similar) that changes inputs and
      sniff what it sends (USB capture or serial logging).

### Phase 2 — Firmware investigation
- [ ] Identify the scaler chip part number (open the back cover, photograph the main PCB).
- [ ] Research the chip's firmware interface: SPI flash (dump with a **CH341A / bus pirate /
      official vendor programmer**), possible bootrom/UART console.
- [ ] If firmware is dumpable and re-flashable: analyze for VCP handling and, if the input
      select is hard-wired to front-panel keys only, patch/add VCP 0x60 handling.
- [ ] Document the SPI flash chip (part number), dump procedure, and backup strategy.

### Phase 3 — Implementation
- [ ] Build a small Windows CLI/tool that switches inputs programmatically using whichever
      channel worked (DDC/CI write, HID, serial, or custom firmware protocol).
- [ ] Document usage + failure modes; add a regression test script.

## 5. Current status

- **Phase:** 0 — in progress. First DDC/CI probe done 2026-12-31
  (see `notes/2026-12-31-phase0-ddcci-probe.md`).
- **Verified facts:**
  - 2x PX7 Prime (WMI: `HYC` / `HYC2700`) on AMD RX 6800 XT, Windows host.
  - **DDC/CI works**; MCCS v2.1; scaler string says **MStar**.
  - VCP 0x60 (input select) advertises 0x0F=DP1, 0x10=DP2, 0x11=HDMI1; reads work
    (currently DP1 on both). Luminance writes stick.
  - Input-select *writes* return OK but readback stays DP1, with a transient DDC error right
    after each write — either the firmware ignores 0x60, or it switches and auto-falls-back
    because the target input is unconnected. **Unresolved — needs physical observation or a
    cable on DP2/HDMI1.**
- **Phase 0 verdict (2026-12-31, conclusive):** DDC/CI works (MCCS 2.1, MStar scaler), but
  VCP 0x60 writes are **ignored by firmware** — no mux switching. Additional discovery:
  DDC/CI only responds while **DP1 is the active input** (reads die when monitor shows DP2).
  Details: `notes/2026-12-31-phase0-ddcci-probe.md` (incl. addendum).
- **Cabling:** both monitors: DP1 = this PC (RX 6800 XT), DP2 = laptop via Dell dock.
  Auto-source: OFF.
- **Next:** Phase 1 hardware investigation — open monitor, identify scaler/UART/SPI flash,
  look for factory menu. See Phase 1 checklist in the notes addendum.

## 6. Git workflow

- Repo: https://github.com/nlz242/Pixio-PX7-Prime-Research (public)
- **`main` is protected**: no direct pushes (admins included). All changes go through a
  branch + pull request, then merge the PR.
- Suggested branch naming: `phase<N>/<short-topic>` or `docs/<topic>`, `fix/<topic>`.
- Commit messages: imperative, describe the *what and why* of the research finding.
- After merging a PR, keep `PROJECT.md` §5 status in sync with reality.

## 7. Folder conventions

- This file (`PROJECT.md`) = living project knowledge. **Update it** when you learn something
  durable (e.g. "VCP 0x60 exists but doesn't switch", "scaler chip is XYZ", "UART at 115200").
- `AGENTS.md` = quick pointer for agents (read `PROJECT.md`).
- Suggested future layout (create as needed):
  - `probes/` — raw dumps (EDID, firmware, VCP enumeration logs)
  - `tools/` — test scripts (Python/C), flashing helpers
  - `notes/` — dated investigation notes
  - `photos/` — PCB, label, connector photos
- Don't overwrite previous notes; append or create dated files.

## 8. Rules for agents working here

1. Read `PROJECT.md` before acting; update §5 (Current status) and relevant sections after
   findings.
2. Prefer **measurable evidence** (dumps, logs) over assumptions; mark unverified claims as
   such.
3. This is a research project on Windows; hardware actions (opening the monitor, connecting
   programmers) may need the human owner — ask when unsure.
4. When a hypothesis is disproved, record it ("tried X, result Y") so it isn't repeated.
