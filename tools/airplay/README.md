# Experimental AirPlay Bridge

Available in source checkouts only (excluded from release installers). To disable it, stop playback, delete `airplay.json` from the BatoplexCRT data directory, and restart.

## Usage

1. Start music, radio, or video (for audio, open **Now Playing**).
2. Press **Start / Menu** and select **AirPlay**.
3. Press **A** to toggle speakers, **Left / Right** to adjust speaker volume, or **Local only** to disconnect all AirPlay outputs.

### Sync and delay

BatoplexCRT delays local audio only while AirPlay is active (defaults: `550 ms` local audio delay, `0.55 s` video delay). Because receiver delays vary:

- Adjust **Local delay** with **Left / Right** in `10 ms` steps (increase if local speakers play ahead of wireless speakers; set to `0` to bypass). The stream reconnects after changes.
- Adjust **Video delay** separately in `0.05 s` steps. Both values are saved to `airplay-timing.json`.

## Setup

### 1. Client config (`airplay.json`)

Create `airplay.json` in the BatoplexCRT data directory and keep it private (without it, AirPlay menus stay hidden):

```json
{
  "host": "192.168.1.50",
  "cert": "-----BEGIN CERTIFICATE-----\n...\n-----END CERTIFICATE-----\n",
  "token": "your-random-secret"
}
```

The PEM certificate must match `host`.

### 2. Bridge and OwnTone server

`tools/airplay/bridge.py` requires Python 3.12 and pairs with a dedicated OwnTone instance (the bridge stops playback and clears outputs on disconnect):

- Accepts TLS connections from `BATOPLEX_HOST` on port `13689` of `OWNTONE_HOST`, reading `/private/cert`, `/private/key`, and `/private/token`.
- Controls OwnTone on port `3689` (restrict trusted access to the server and password-protect the OwnTone admin UI).
- Mount the same named pipe at `/media/Batoplex` in both the bridge and the OwnTone library.
- In OwnTone's `general` config, set `start_buffer_ms = 500` and enable `pipe_autostart`. The bridge sends `80 ms` of silence before program audio so OwnTone starts its playback clock cleanly.

### How audio routing works

The client creates a temporary sink with `pw-loopback`, locates the active `mpv` stream via `pw-dump`, moves only that stream with `pw-metadata` or `pactl`, and pipes 44.1 kHz 16-bit stereo PCM via `parec` to the bridge before the local delay is applied (it never falls back to the system monitor).
