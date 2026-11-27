# cabin

When Claude Code finishes a reply, cabin plays a warm chord and reads the opening line out loud, the way a cabin crew announcement starts with a chime. It runs on your own machine with a local voice model, so it makes no API calls and costs no tokens.

It's built for leaving Claude working in one window while you do something else. You hear when it's done, or when it needs your approval, without checking back.

## What it does

- **Reply finished:** a wide string chord, then the first sentence or two of Claude's reply.
- **Approval needed:** the same chord with a rising sweep in front, then Claude Code's notification text.
- **Waiting on you:** a softer chord, then the notification.
- **Music playing:** if Spotify (or any app you list) is producing sound, cabin plays the chord only and leaves your music alone. It checks the app's real audio output, so a paused player doesn't count.
- **Several sessions finishing at once:** announcements queue up and play one at a time.
- **Missed one:** `cabin replay` says the last line again, and running it a second time while it's playing stops it.

The voice is Kokoro's `af_heart`, upsampled to 48 kHz stereo. It's lightly filtered, compressed and given a little room reverb, so it holds up on good headphones. You can also set your name: when a line opens with it, cabin says the name on its own, pauses, and then reads the rest.

## Cost

These numbers come from a Ryzen 5 5600:

| | Chord only | Chord and voice |
|---|---|---|
| Peak RAM | small | about 290 MB, freed when it finishes |
| CPU | under a second | about 6 s of CPU time on 2 threads, at below-normal priority |
| Network | none | none |

Nothing stays running between announcements. Each one starts a process, plays, and exits.

## Requirements

- Windows 10 or 11. Playback, the queue and the music check all use Windows APIs.
- Python 3.11 or newer.
- [Claude Code](https://docs.claude.com/en/docs/claude-code).
- About 120 MB for the voice model files.

## Install

```powershell
git clone https://github.com/qreater/cabin
cd cabin
uv venv --python 3.12
uv pip install -e .
.venv\Scripts\cabin download-models
.venv\Scripts\cabin preview
```

With plain `pip`, `python -m venv .venv` followed by `.venv\Scripts\pip install -e .` works the same way.

`preview` plays a chord and a sample line straight away. If you hear it, the audio side works.

## Hook it into Claude Code

Add the two hooks from [examples/claude-settings.json](examples/claude-settings.json) to `%USERPROFILE%\.claude\settings.json`, and replace the path with your clone:

```json
"command": "C:/path/to/cabin/.venv/Scripts/pythonw.exe -m cabin hook stop"
```

Use `pythonw.exe` so no console window flashes up. Both hooks run with `"async": true`, so Claude never waits on the audio. cabin speaks the first paragraph of each reply, so it sounds best when that paragraph is a plain sentence. Adding a line like this to your `CLAUDE.md` helps:

> Open each reply with one or two plain sentences that make sense read aloud. No paths, code or markdown in that opening.

## Configure

cabin reads `%APPDATA%\cabin\config.toml`, or the file named in `CABIN_CONFIG`. Every key is optional. Copy [config.example.toml](config.example.toml) to get started, and run `cabin config` to see the values in effect.

The settings people change most:

```toml
[user]
name = "Alex"                 # said on its own when a line opens with it

[chimes]
done = "majestic"             # welcome, glass, nightdrive, majestic, majestic_rise
permission = "majestic_rise"
idle = "nightdrive"

[behavior]
media_apps = ["spotify.exe", "chrome.exe"]   # chord only while these make sound
require_process = ""          # e.g. "handy.exe": stay silent unless this app is running
```

If the voice mispronounces a word, add a phoneme fix under `[pronunciations]`. Set the environment variable `CABIN=off` to silence everything.

## Replay hotkey

[examples/replay-hotkey.ahk](examples/replay-hotkey.ahk) is an AutoHotkey v2 script that runs `cabin replay` when you double-tap Right Shift in your terminal. Set `TARGET` to your terminal's window (for example `ahk_exe WindowsTerminal.exe`) and `CABIN` to your `pythonw.exe`.

## How it works

1. Claude Code runs `cabin hook stop` or `cabin hook notify` and passes a JSON payload on stdin.
2. cabin picks the line. For a reply, it takes the first paragraph of the last message, strips the markdown, and stops at about 240 characters. For a notification, it uses the message as is.
3. It reads the peak meter of each app in `media_apps` for about a third of a second.
4. It loads a cached chord, and renders the voice with Kokoro unless music is playing.
5. It waits on a system-wide mutex, plays the result, and exits.

The chords are synthesized in code (`src/cabin/chimes.py`) and cached as WAV files after the first render. Errors go to `cabin.log` in the data folder and never reach Claude Code.

## Development

```powershell
uv pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check src tests
```

The tests don't need an audio device or the model files.

## Credits

- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) by hexgrad, the voice model.
- [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), which runs it on ONNX Runtime.
- [Pedalboard](https://github.com/spotify/pedalboard) from Spotify, for the filters and reverb.
- [pycaw](https://github.com/AndreMiras/pycaw), for the per-app audio meters.

cabin is an independent project and isn't affiliated with Anthropic.

## License

MIT
