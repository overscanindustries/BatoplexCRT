# Security Policy

## Reporting a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/overscanindustries/BatoplexCRT/security/advisories/new) instead of opening a public issue.

Include the BatoplexCRT version (from `/userdata/system/batoplex/VERSION`), Batocera version, and reproduction steps using invented names or test accounts.

**Keep sensitive data out of reports:**
- Never share sign-in codes, Plex tokens, server addresses, personal names, media URLs, or private keys.
- Never attach your `data/` directory, backups, full logs, or configuration files.
- Scrub location details from Weather screenshots and server addresses from `probe.sh` output.

## Local data and network safety

- Sign-in tokens are stored in `data/auth.json` (mode `0600`) inside `data/` (mode `0700`).
- On Batocera, `/userdata/system` is exposed over the `system` network share — restrict share permissions to trusted devices.
- Prefer HTTPS server connections; read [Server connections](docs/configuration.md#server-connections) before enabling plain HTTP fallback on a LAN.
- If a token is ever exposed, remove **Batoplex** at [plex.tv/devices](https://plex.tv/devices) and sign in again.

## External services

- [Weather](docs/configuration.md#weather) contacts third-party forecast, observation, climate, lunar, and radar APIs (without your Plex token).
- [Radio](docs/configuration.md#radio) sends station search queries to Radio Browser. Keep private stream URLs in `radio.m3u` out of reports.
- If testing the source-only [AirPlay bridge](tools/airplay/README.md), keep its token and private key out of reports and version control.
