# Virtual Mic Mixer

A small Linux command-line utility that combines a physical microphone and desktop playback into a virtual microphone, without intentionally monitoring your microphone through your speakers.

Use the mixed input with browser-based voice assistants, transcription tools, recording software, or other applications that accept a PulseAudio microphone. No audio is recorded to disk or uploaded by this utility.

```mermaid
flowchart LR
    M[Physical microphone] --> V[Virtual mixing sink]
    D[Desktop playback] --> S[Physical speakers / headphones]
    S -->|Output monitor| V
    V --> I[Virtual Mixed Microphone]
    I --> A[Selected application]
```

## Requirements

- Linux with native PulseAudio (Ubuntu 22.04 is the initial target).
- Bash 4+, `pactl`, and standard GNU/Linux utilities.
- An ALSA or Bluetooth microphone and playback device exposed by PulseAudio.
- PipeWire's PulseAudio compatibility server is not supported by this release.

```bash
sudo apt install pulseaudio-utils pavucontrol
```

## Quick start

From the repository root:

```bash
bash virtual-mic-mixer
```

Choose **Virtual_Mixed_Microphone** as the input in your application. Keep the application's playback on your normal headphones or speakers. If the input is not listed, restart the application or select the source from the Recording tab in `pavucontrol` while recording.

The script uses the current physical default devices when possible; if there is only one supported candidate it uses that, otherwise it prompts. It does not unmute your physical microphone or deliberately change unrelated default devices.

### Select devices explicitly

```bash
bash virtual-mic-mixer --list
bash virtual-mic-mixer --mic SOURCE_NAME --speaker SINK_NAME
```

Replace the placeholders with the second-column names from the device lists. `--speaker` selects the output to capture; it does not move application playback to that output.

### Inspect and stop

```bash
bash virtual-mic-mixer --status
bash virtual-mic-mixer --cleanup
```

Re-running setup replaces the previous mixer routes rather than stacking them. Stop and re-run setup after unplugging or switching audio devices. The mixer is not installed as a service and does not persist across audio-server restarts. Run as your desktop user, never with sudo.

### Optional installation

```bash
mkdir -p ~/.local/bin
install -m 755 virtual-mic-mixer ~/.local/bin/virtual-mic-mixer
```

If `~/.local/bin` is on your PATH, run `virtual-mic-mixer` directly. To uninstall, run `virtual-mic-mixer --cleanup` first and then remove the installed file.

## Routing and limitations

- The internal sink `vmm_mix` receives the microphone and the selected playback monitor. A remapped source `vmm_mic` exposes their mixed audio. These names are reserved for the utility.
- Both loopback endpoints are explicitly pinned with `source_dont_move=true` and `sink_dont_move=true`. The actual stream endpoints are checked by owner module ID; setup errors trigger rollback of newly loaded modules. This is a setup-time check, not a continuous watchdog.
- Cleanup unloads the reserved remapped source and loopbacks before removing the mixing sink; unrelated module names are left alone. Do not use the reserved names in other tools or run concurrent instances of setup/cleanup.
- All audio played on the selected device is captured, including notifications, other participants, and the receiving application's own speech. This is **not** a mix-minus system or echo canceller. Do not use the mixed source as the microphone in the same voice call whose output is being captured. For ordinary calls use the physical mic, or route the receiving app's output to a different device.
- Headset sidetone, application monitoring, clipping and acoustic feedback are separate issues. If you hear your own voice, run cleanup, then check the headset and application settings. The utility does not guarantee silence on every hardware configuration.
- Be aware of privacy and obtain any necessary consent before sending other people's audio to an application. The application, not this utility, controls transmission and recording.

### Migrating from the old ChatGPT-specific script

Run the old script's cleanup first: `bash setup-chatgpt-audio.sh --cleanup`. The new utility deliberately does not remove the legacy `chatgpt_mix` or `chatgpt_mic` devices automatically.

## Tests

```bash
bash -n virtual-mic-mixer
python3 -m unittest discover -s tests -v
```

Tests use a simulated `pactl` server to validate routing arguments, re-setup, rollback, default preservation, and cleanup isolation. They do not test live audio. Before a public stable release, test on real PulseAudio hardware (including USB disconnect/reconnect and application feedback).

PulseAudio module reference: https://www.freedesktop.org/projects/pulseaudio/Documentation/User/Modules/
