# AGENTS.md

You are working in the **Pixio PX7 Prime Research** project.

**Start by reading `PROJECT.md`** — it contains the full goal, roadmap, status, and rules.

TL;DR:
- Goal: switch monitor inputs programmatically from Windows; monitor may lack working VESA VCP/MCCS.
- Roadmap: probe DDC/CI & VCP → find alternate control channels (UART/HID) → dump/patch firmware → ship a Windows tool.
- Keep `PROJECT.md` updated with findings and status.
