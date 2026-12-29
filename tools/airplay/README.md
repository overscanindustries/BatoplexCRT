# Batoplex AirPlay

This experimental feature is available in the source checkout. The standard installer excludes it.
To disable it, stop playback and remove `airplay.json` from the data directory. Restart Batoplex.

Start music, radio, or video. For music or radio, open Now Playing.
Press Start. Select AirPlay. Press A to select each speaker.
Use Left and Right to change the volume of a selected speaker.
Select Local only to disconnect all speakers.

Batoplex adds a delay to its local audio only while you use AirPlay.
The initial local delay is 550 ms. The initial video delay is 0.55 s.
These values are estimates. Receiver and amplifier delays can differ.

Use Left or Right on Local delay to adjust the local sound in 10 ms steps.
Increase the delay if you hear the local speakers first.
Decrease the delay if you hear the wireless speakers first.
The stream reconnects after this adjustment. Set the delay to zero to bypass the local delay.
Adjust Video delay separately in 0.05 s steps. Batoplex saves both settings in airplay-timing.json.

## Components

The optional module reads airplay.json in the Batoplex data directory.
The file contains host, cert (a trusted server certificate in PEM format), and token (a random secret).
Keep the file private. The server certificate must include the server address.
Without this file, the menus stay hidden.

The bridge uses Python 3.12. It accepts encrypted connections from BATOPLEX_HOST on port 13689 of OWNTONE_HOST.
It reads /private/cert, /private/key and /private/token.
It controls a dedicated OwnTone instance on the same server through port 3689.
Give only the server trusted access. Protect the administration interface with a password.
Mount the same named pipe at /media/Batoplex in the bridge and in the OwnTone library.
Set start_buffer_ms to 500 in the general section. Enable pipe_autostart.
The bridge sends 80 ms of silence before it requests audio from Batoplex.
This lets OwnTone start its playback clock before program audio enters the pipe.
Use a separate instance because the bridge stops playback and clears all outputs at disconnect.

The client uses pw-loopback to create a temporary output. It uses pw-metadata or pactl to move only the mpv stream.
The original output receives the delayed sound. The bridge receives audio before this delay.
The client uses pw-dump to find the audio stream for the current mpv process.
It uses parec to send 44.1 kHz stereo audio with 16 bits per sample.
The client does not use the system monitor as a fallback.
