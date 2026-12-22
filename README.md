![AirPointer — Control Your PC. Touch Nothing. An illustrated fingertip points toward the cursor.](assets/images/banner.png)

# <img src="assets/images/logo.png" width="40" height="40" alt=""> AirPointer

Control your Windows desktop with a webcam. Point to move the cursor, pinch to click or drag, and raise two fingers to scroll. AirPointer processes frames on your PC and lets you practice in Gesture Studio before you enable desktop control.

<kbd>Windows x64</kbd> <kbd>Python 3.13</kbd> <kbd>MediaPipe</kbd> <kbd>OpenCV</kbd> <kbd>NumPy</kbd> <kbd>PySide6</kbd>

**[Download for Windows x64](https://github.com/ThechillBoy/AirPointer/releases/latest)** · [Gestures](#default-gestures) · [Architecture](#architecture) · [Install](#install) · [First session](#your-first-session) · [Troubleshooting](docs/TROUBLESHOOTING.md)

## Product showcase

![AI-generated illustration of a tracked fingertip guiding a pointer across a desktop monitor.](assets/images/showcase.png)

*The banner, logo, showcase and diagrams are AI-generated promotional illustrations. They contain no screenshots of the software or webcam captures.*

## Features

- **Either hand.** Choose your controlling hand on the Dashboard or in Gesture Studio. Use the other hand for optional media and navigation controls.
- **Gesture Studio.** Assign compatible actions and rehearse them with desktop input disabled.
- **Pointer calibration.** Draw your tracking area and tune sensitivity, smoothing, dead zone, pinch distance, drag delay and click cooldown.
- **Multiple displays.** Map your reach to one monitor or the entire virtual desktop.
- **Live feedback.** View the mirrored preview, landmarks, active gesture and latency. Diagnostics reports measured frame rates, CPU usage and memory.
- **Local preferences.** Save and import validated JSON settings. Choose Graphite, Midnight or High contrast.

## Default gestures

![AI-generated guide showing the hand poses for pointer movement, left click, right click, dragging, scrolling and pausing.](assets/images/gestures.png)

Begin with a steady point or open palm. The difference between a click and a drag is how long you hold the pinch. A hand that first appears already pinching cannot start a click or drag.

| Dominant hand | Action |
| --- | --- |
| Extend only the index finger and move it | Move the pointer |
| Briefly touch thumb to index finger, then separate | Left click |
| Briefly touch thumb to middle finger, then separate | Right click |
| Hold the index pinch for 450 ms, move and release | Drag and drop |
| Extend index and middle fingers and move vertically | Scroll up or down |
| Hold a closed fist | Pause gesture output |
| Spread an open palm after a fist pause | Resume gesture output |

Manual pause and emergency stop require explicit reactivation. The open palm only reverses a fist pause.

### Optional second hand

Turn on **Enable secondary hand** in Gesture Studio. Start with both hands open and hold the dominant palm open while using the other hand. Return to an open hand between commands.

| Secondary hand | Default action |
| --- | --- |
| Pinch thumb and index, then move vertically | Raise or lower volume |
| Touch thumb to middle finger | Play or pause media |
| Point and swipe sideways | Switch applications |
| Raise two fingers and move sideways | Scroll horizontally |

## Architecture

![AI-generated diagram showing the path from webcam input through hand tracking and gesture recognition to cursor control.](assets/images/architecture.png)

1. **Webcam.** OpenCV reads frames on a capture thread. Each new frame replaces any unread frame so older frames cannot accumulate.
2. **Hand tracking.** A separate worker uses MediaPipe to identify up to two hands and 21 landmarks per hand. AirPointer identifies the physical hand before mirroring the preview and coordinates.
3. **Gesture recognition.** The Qt event loop evaluates hand shape, movement and timing to distinguish actions such as a quick tap and a sustained pinch.
4. **Cursor control.** AirPointer filters pointer movement and checks screen boundaries. It sends desktop input through the Windows API only when you enable control on the Dashboard.

| Modules in `airpointer/` | Responsibility |
| --- | --- |
| `camera.py`, `tracking.py` | Device selection, frame handoff, model validation and inference |
| `recognition.py`, `gestures.py` | Pose geometry, debounce, hysteresis, timing and gesture priority |
| `precision.py` | Adaptive One Euro filtering, sensitivity and screen bounds |
| `windows.py`, `guard.py` | Native mouse and key output, emergency shortcut and crash recovery |
| `app.py`, `pages.py`, `art.py`, `style.py` | Session management, desktop pages and overlays |
| `config.py`, `diagnostics.py`, `selftest.py` | Preferences, counters and offline checks |

## Requirements

| Component | Requirement |
| --- | --- |
| Operating system | 64-bit Windows on x86-64 |
| Camera | A webcam accessible to Windows desktop apps |
| Processing | CPU inference. A dedicated GPU is unnecessary. |
| Building from source | 64-bit CPython 3.13 on PATH and an internet connection for the initial dependency installation |

The project has been manually tested on a Windows PC. Camera compatibility and sustained frame rates depend on the device, lighting and driver. See [verification scope](docs/VERIFICATION.md).

## Install

### Windows download

Choose a file from [Releases](https://github.com/ThechillBoy/AirPointer/releases/latest). Both builds include Python and the hand model.

| File | How to use it |
| --- | --- |
| [`AirPointer-Windows-x64.exe`](https://github.com/ThechillBoy/AirPointer/releases/latest/download/AirPointer-Windows-x64.exe) | Launch the standalone application. It unpacks its runtime into a temporary directory at startup. |
| [`AirPointer-Windows-x64.zip`](https://github.com/ThechillBoy/AirPointer/releases/latest/download/AirPointer-Windows-x64.zip) | Extract the full archive and launch `AirPointer.exe` inside the AirPointer folder. Keep the adjacent `_internal` directory. |
| [`SHA256SUMS.txt`](https://github.com/ThechillBoy/AirPointer/releases/latest/download/SHA256SUMS.txt) | Compare the checksum for the file you downloaded with the one listed here. |

The binaries are unsigned. To check a download in PowerShell, run the corresponding command in the download folder.

```powershell
Get-FileHash .\AirPointer-Windows-x64.exe -Algorithm SHA256
Get-FileHash .\AirPointer-Windows-x64.zip -Algorithm SHA256
```

### From source

Open Command Prompt in a writable directory.

```bat
git clone https://github.com/ThechillBoy/AirPointer.git
cd AirPointer
install.cmd
run.cmd
```

The installer creates a project-local virtual environment, checks for compatible binary wheels, installs the pinned dependencies, runs `pip check` and performs an offline self-test. Launch with `run.cmd` on subsequent runs. See [CONTRIBUTING.md](CONTRIBUTING.md) to test or build the executables.

## Your first session

1. **Practice.** Open Gesture Studio, choose your dominant hand and click **Start test**. Point with only your index finger extended. Watch the recognized gesture and target coordinates. Try a pinch and release. The desktop stays under physical control.
2. **Calibrate.** Open Calibration and drag a rectangle around your comfortable range of movement. Choose your target display. A smaller rectangle requires less hand travel.
3. **Enable.** Return to Dashboard. If the camera is off, click **Start preview**. Check that the selected hand matches the label near your wrist, then click **Enable control**. The badge should read **Control on**.
4. **Stop.** Press **Ctrl+Shift+F8** to end the session. Test this shortcut before working with important files. You can change it in Settings.

**Pause** releases a drag and keeps the preview open. **Resume control** reactivates input. Changing hands or leaving the Dashboard also pauses active desktop control. **Stop** ends the camera session.

## Privacy and safety

Camera access starts only after you start a preview or test. Inference runs locally. AirPointer keeps frames in memory, writes no camera footage and sends no camera data to a service. It has no telemetry or background startup service. Settings live in `%LOCALAPPDATA%\AirPointer\settings.json`. A font cache can also be created. Session logs stay in memory unless you copy them.

Desktop input requires explicit activation. AirPointer checks the global emergency shortcut and the watchdog before enabling control. Hand loss releases an active drag. Camera failure ends the session. A separate process attempts to release an AirPointer-held button after a crash or unresponsive application. Recovery is best effort if both processes stop or Windows blocks input. Keep the physical mouse within reach and run as a regular user.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Skeleton visible, pointer stationary | Stay on Dashboard, select the hand shown at the wrist and check for **Control on**. |
| No preview | Close other camera apps, check Windows camera permissions and try 640 × 480 at 30 fps. |
| Shortcut unavailable | Select a different emergency combination in Settings. |
| Pointer shakes | Increase smoothing or the dead zone a little at a time. |
| Taps become drags | Increase **Drag delay** and separate your fingers clearly. |

The [troubleshooting guide](docs/TROUBLESHOOTING.md) covers camera recovery, precision and display mapping. Use the [security policy](SECURITY.md) for sensitive reports.

## Project resources

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Security policy](SECURITY.md) · [Verification scope](docs/VERIFICATION.md)

## License

AirPointer's original code and artwork are available under the [MIT License](LICENSE). The bundled model and dependencies retain their upstream terms. See [third-party notices](THIRD_PARTY.md).
