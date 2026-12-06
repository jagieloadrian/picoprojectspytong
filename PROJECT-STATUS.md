# PROJECT-STATUS

## LedRoundScreen128-7Pin (ESP32-C3 + GC9A01 1.28" round, 2 MB flash)
- Done (2026-12-06): Material 3 style status carousel. One card per app/object: tonal container
  (green OK / red error), status icon, kind chip, name (Roboto 20 Medium), error text on red
  (Roboto 14), circular progress ring = carousel position. Failures first, 4 s per card.
- Source: one plain HTTP GET every 20 min (3x per hour) of
  `http://prometheus.home.arpa/api/v1/query?query=homelab%3Astatus` (homelab-infra
  `feature-20/status-endpoint`, `docs/ui.md` "Status of everything"). No token or TLS on the device.
- Decisions: Prometheus recording rule does all the logic, device only draws; fonts generated with
  `tools/make_font.py` (Pillow, Roboto variable font from google/fonts) into the driver's `write()`
  format; `SWAP_RED_BLUE` knob in `main.py` if the panel shows red as blue. On-device files ~65 KB.
- Checked: CPython render of every card to PNG from a real Prometheus answer (throwaway k3s with
  broken workloads and Flux/ESO objects), `python3 modules/homelab.py` self-check.
- Next: verify on hardware (colors/BGR, text speed, `txpower=8`); merge + apply homelab-infra
  `feature-20`; fill `env.json` (committed without credentials, never commit the filled one).
