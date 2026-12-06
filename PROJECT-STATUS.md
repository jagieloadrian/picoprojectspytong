# PROJECT-STATUS

## LedRoundScreen128-7Pin (ESP32-C3 + GC9A01 1.28" round, 2 MB flash)
- Done (2026-12-06): homelab status display. WiFi + services list in `env.json`;
  each URL probed with raw-socket `HEAD` every 30 s (`modules/homelab.py`).
- Decisions: up = HTTP status 1..499 (4xx = app answered, 5xx = proxy alive/app dead);
  raw socket instead of urequests (relative redirects break it); no TLS cert check;
  font trimmed to ASCII (12 KB); on-device files ~54 KB; max 8 services on screen.
- Next: verify on hardware (WiFi `txpower=8`, HTTPS handshake RAM); `env.json` committed
  with empty creds per repo convention, do not commit filled one.
