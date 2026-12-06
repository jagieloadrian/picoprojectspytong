# PROJECT-STATUS

## LedRoundScreen128-7Pin (ESP32-C3 + GC9A01 1.28" round, 2 MB flash)
- Done (2026-12-06): homelab status display. WiFi + services list in `env.json`;
  each URL probed with raw-socket `GET` (status line only) every 30 s (`modules/homelab.py`).
- Services (2026-12-06) taken from homelab-infra, not invented: Vault `/v1/sys/health` (route added in
  homelab-infra `feature-20/vault-health`, needs merge + Flux), statistics API `/api/v2/auth/config`
  (its `/health/ready` is not routed, only `/api/`), statistics UI, mon-home-ass and server-mcp-kotlin `/health/ready`.
- Decisions: up = HTTP status 1..499 (4xx = app answered, 5xx = proxy alive/app dead);
  raw socket instead of urequests (relative redirects break it); no TLS cert check;
  font trimmed to ASCII (12 KB); on-device files ~54 KB; max 8 services on screen.
- Not added: Home Assistant (storage node IP:8123, IP kept out of git), NATS (no HTTP), Vaultwarden (not deployed, no domain).
- Next: verify on hardware (WiFi `txpower=8`, HTTPS handshake RAM); `env.json` committed
  with empty creds per repo convention, do not commit filled one.
