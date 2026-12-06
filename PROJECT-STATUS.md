# PROJECT-STATUS

## LedRoundScreen128-7Pin (ESP32-C3 + GC9A01 1.28" round, 2 MB flash)
- Done (2026-12-06): homelab status carousel. One slide per object, green background = Ready,
  red = not; failures first; 3 s per slide, data refreshed every 60 s.
- Source: k3s API (`api`, `token`, `ca` in `env.json`), server-side Table format, kinds in
  `modules/homelab.py` `KINDS`: Flux Kustomizations/HelmReleases, SecretStores (sealed Vault),
  Deployments, StatefulSets, DaemonSets. Plus one HTTP probe of the Istio gateway (`gateway`).
  RBAC + token/CA commands: homelab-infra `feature-20/status-display`, `docs/ui.md`.
- Decisions: API instead of per-app URL probes (probes stayed green on the 2026-12-03 Flux failure
  and on a sealed Vault); TLS with pinned cluster CA and SNI/host `kubernetes` (k3s cert SAN);
  NTP before TLS (cert dates); one SSLContext per refresh + `gc.collect()` (IDF heap);
  Flux `Unknown`/no status counts as OK. Needs MicroPython >= 1.23 (`ssl.SSLContext.load_verify_locations`).
- Checked: CPython simulation against a throwaway k3s v1.33 (RBAC, 401/403, Table, TLS pin, carousel).
- Next: verify on hardware (TLS RAM, `txpower=8`, NTP); merge + apply homelab-infra `feature-20`,
  then fill `env.json` (committed empty per repo convention, never commit the filled one).
  Token expires after 1 year (`HTTP 401` slide).
