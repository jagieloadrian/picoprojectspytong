# PROJECT-STATUS

## Repository
- Done (2026-12-31): feature-2, feature-3 and feature-4 squash-merged into `main`; WiFi credentials removed from the
  history of all branches (`git filter-repo --replace-text`), so every commit id since "Feature 1" changed.
- Done (2026-12-31): review and cleanup of all projects, `LedTest` and `LedNeoPixelTest` removed, README and
  `tests/run.sh` (MicroPython in Docker) added. `env.json` is ignored by git, `env.example.json` is the template.
- Decisions: Epidemic detects the board with `sys.platform` (no `deviceType`); the ISS day/night shading was removed,
  because the next lines overwrote it and it never reached the screen.
- Done (2026-12-31): all WiFi projects retry a lost connection every 30 seconds. Epidemic keeps exactly `population`
  people on the grid (they used to vanish on colliding positions) and saves its state every 50 generations. The ISS
  track keeps the last 1000 map pixels, about one orbit. Runs before this date have too high a `population`.
- Decision: the ISS track is drawn into the frame before it is sent, so its length does not slow down SPI.
- Open: nothing of the cleanup was checked on hardware.
- Done (2026-12-31): cleaned `main` force-pushed. A checkout of an older commit overwrites the local `env.json`.
- Next: treat the old WiFi password as leaked and change it (public repo, `refs/pull/*` on GitHub keep old commits).

## OledWithTemp (Pico 2 W + AHT10 + SSD1306)
- Done (2026-12-31): readings go to the homelab queue (NATS JetStream, subject `stats.ingest.oled-with-temp`) instead of
  HTTP. The device waits for the ack of the stream, so "Queued as N" means stored. Statistics can be down meanwhile.
- Checked: `modules/sender.py` under MicroPython 1.30 (unix port) against NATS with the homelab configuration and a local
  statistics-service; wrong password, foreign subject and wrong source token are refused. Not checked on the hardware.
- Next: fill `env.json` (never commit the filled one), flash, look for "Queued as" on the serial console.
- `natsHost` is any node of the cluster. If the Pi is on WiFi only and the device gets ETIMEDOUT, use the address of wyse.

## LedRoundScreen128-7Pin (ESP32-C3 + GC9A01 1.28" round, 2 MB flash)
- Done (2026-12-06): Material 3 style status carousel. One card per app/object: tonal container
  (green OK / red error), status icon, kind chip, name (Roboto 20 Medium), error text on red
  (Roboto 14), circular progress ring = carousel position. Failures first, 4 s per card.
- Source: one plain HTTP/1.1 GET (`Connection: close`, chunked body decoded) every 5 min of
  `http://prometheus.home.arpa/api/v1/query?query=homelab%3Astatus` (homelab-infra
  `feature-20/status-endpoint`, `docs/ui.md` "Status of everything"). No token or TLS on the device.
- Fixed (2026-12-06): the device sent HTTP/1.0 and the home gateway's Envoy answers that with
  `426 Upgrade Required`, so the screen showed one red Prometheus card. Checked: self-check, and
  `homelab.fetch` from CPython against the live endpoint (chunked, 59 series parsed).
- Fixed (2026-12-06): `ETIMEDOUT` on connect to 192.168.0.149. Packet captures on rpi5-ai (WiFi
  only, `eth0` down) and wyse (wired) showed the router passes the ESP32's ARP broadcast to the
  wired LAN but not to the Pi, so the ESP32 never learns the Pi's MAC (works only for ~5 min after
  the Pi itself ARPs for the ESP32). MicroPython has no static ARP, so `env.json` got an optional
  `connect` (`host:port` dialled instead of the URL host, Host header kept), set locally to wyse's
  NodePort of `home-gateway-istio` (port 80 -> 32482). Pins now match the wiring (SCK 4, MOSI 3,
  CS 0, DC 1, RST 10, `SPI(1)`); logs print WiFi ifconfig and each HTTP step, the red card names it.
- Decisions: Prometheus recording rule does all the logic, device only draws; fonts generated with
  `tools/make_font.py` (Pillow, Roboto variable font from google/fonts) into the driver's `write()`
  format; `SWAP_RED_BLUE` knob in `main.py` if the panel shows red as blue. On-device files ~65 KB.
- Checked: CPython render of every card to PNG from a real Prometheus answer (throwaway k3s with
  broken workloads and Flux/ESO objects), `python3 modules/homelab.py` self-check.
- Next: once rpi5-ai is on Ethernet, remove `connect` from the local `env.json` (the NodePort is
  auto-assigned and changes if the gateway Service is recreated); verify on hardware (colors/BGR,
  text speed, `txpower=8`); merge + apply homelab-infra
  `feature-20`; fill `env.json` (committed without credentials, never commit the filled one).
