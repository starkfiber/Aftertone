# Aftertone

A native macOS system-audio recorder for Apple Silicon, macOS 14.2 or later. Aftertone writes the stereo system mix to a 32-bit float CAF at the tap's sample rate. Recordings stay in your Music/Aftertone folder.

## Record

Open Aftertone.app, choose **Start Recording**, and grant system audio permission if macOS asks. The cyan and violet traces reflect separate channels of captured audio. A red recording indicator stays visible during silence. **Mark** stores a frame position. **Stop and Save** finalizes the recording and writes a JSON sidecar with its capture check and markers.

The sidebar opens the recorder, the nine most recent takes, and settings. Each take has playback, rename and Finder actions. The Marker button plays from the first saved marker. The folder button in the toolbar opens older takes too. Settings controls the live waveform and local automation. The menu bar item can start and stop the same session.

## Local commands and MCP

Use the executable inside the bundle. The catalog works with the studio closed. For session commands, open the app and turn on **Settings → Enable local recording control**, or launch the studio with the executable's `--control` flag.

    AT=./build/Aftertone.app/Contents/MacOS/Aftertone
    "$AT" list
    "$AT" start
    "$AT" status
    "$AT" mark
    "$AT" stop

For MCP, configure the executable's absolute path with arguments `["mcp"]` for read-only discovery or `["mcp","--control"]` for session control. The transport uses newline-delimited JSON-RPC on stdio. The read-only tool is list_recordings. Control mode also exposes start, status, mark and stop. For example, a local audio QA client can start a take, mark a playback event, stop, and read the take path and its frame-indexed marker metadata.

The Unix socket is aftertone-v1.sock under Foundation's NSTemporaryDirectory for the current user. Send one binary byte per connection (1 status, 2 start, 3 mark, 4 stop, 5 list), then read the JSON response through EOF. Both ends check the peer user ID. Local control defaults to off on normal app launch.

## Edit an export

Commands below produce new files. Trim uses an inclusive start frame and exclusive end frame. Split creates a new directory with 01.caf and 02.caf. Join appends matching formats. Mix aligns frame zero, gives each input half gain and keeps the longer tail. Normalize sets the sample peak to −1 dBFS. All use bounded PCM buffers. These exports operate on audio and do not transfer capture-verification metadata or markers.

    "$AT" trim take.caf 48000 96000 clip.caf
    "$AT" split take.caf 48000 split-take
    "$AT" join first.caf second.caf joined.caf
    "$AT" mix music.caf voice.caf mix.caf
    "$AT" normalize mix.caf master.caf

## Build and verify

All application code is in Flow/*.flow. RiverFlow calls AppKit, Core Audio, AudioToolbox, AVFAudio and Accelerate directly. The project-local MIT compiler patch adds native calls, callback addresses, selected floating-point ABI support and atomic transport. Build scripts and verification tools run outside the application.

Use the Apple Silicon RiverFlow 0.36 development compiler and matching native/compiler/compiler.rf2 source. The build verifies the source hash, runs a native ABI probe, and ad-hoc signs the app for local use. Move any prior build/Aftertone.app aside before building.

    bash Scripts/build.sh /absolute/path/to/rf2c /absolute/path/to/native/compiler/compiler.rf2
    python3 Tests/verify-controls.py build/Aftertone.app/Contents/MacOS/Aftertone
    python3 Tests/verify-edits.py build/Aftertone.app/Contents/MacOS/Aftertone

Tests/verify-capture.py checks a saved 48 kHz stereo take containing a known two-tone fixture. Device changes, protected streams and sustained recording performance still need qualification.

## License

MIT. See [LICENSE](LICENSE).
