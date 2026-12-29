# Report a security problem

Use [GitHub private reporting](https://github.com/overscanindustries/BatoplexCRT/security/advisories/new).
Include the Batoplex version, Batocera version, expected result and actual result.
Use test accounts and invented names.

Keep sign-in codes, tokens, addresses, personal names, media links and private keys out of reports.
Do not attach the data directory, raw logs or configuration files.
If a report needs a log, include only the relevant lines after you remove private information.

## Local data

Batoplex stores sign-in tokens in `data/auth.json`. The installer sets directory permissions to 0700.
The application sets file permissions to 0600 for this file. Check access through the Batocera network share separately.
Restrict the share to trusted users.

Use encrypted server connections. Read the [connection settings](docs/configuration.md#server-connections) before you enable unencrypted playback.
If you accidentally share a token, remove the Batoplex device from [Plex](https://plex.tv/devices).
Sign in again to get a new token.
