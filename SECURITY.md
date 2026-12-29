# Security Policy

## Reporting a vulnerability

Please use [GitHub private vulnerability reporting](https://github.com/overscanindustries/BatoplexCRT/security/advisories/new) instead of opening a public issue.

Include the Batoplex version, Batocera version, expected behavior, and actual behavior. Use test accounts and invented names when describing reproduction steps.

**Keep sensitive data out of reports:**
- Never share sign-in codes, Plex tokens, server addresses, personal names, media URLs, or private keys.
- Never attach your `data/` directory, full logs, or configuration files.
- If a log excerpt is needed, include only the relevant lines with private details removed.

## Local data and network safety

- Batoplex stores sign-in tokens in `data/auth.json`. The installer sets the data directory to `0700`, and the app writes `auth.json` with mode `0600`.
- On Batocera, `/userdata/system` is visible on the `system` network share — review share permissions and restrict access to trusted users.
- Prefer encrypted HTTPS server connections. Read [Server connections](docs/configuration.md#server-connections) before enabling unencrypted local playback.
- If a token is ever exposed, remove the **Batoplex** device at [plex.tv/devices](https://plex.tv/devices) and sign in again to issue a fresh token.
