# Changelog

## [1.0.0](https://github.com/ThechillBoy/AirPointer/releases/tag/v1.0.0)

First public Windows x64 release. Earlier local build numbers were used for development only.

### Desktop control

- Track up to two hands with a local MediaPipe model and a mirrored OpenCV preview.
- Choose the controlling hand from Dashboard or Gesture Studio. Physical handedness is evaluated before mirroring the preview.
- Move, click, drag and scroll with configurable gestures. Assign optional secondary-hand controls for volume, playback, application switching and horizontal scrolling.
- Tune cursor filtering, reach, dead zone, pinch thresholds and timing. Select one monitor or the virtual desktop.

### Safety and diagnostics

- Start with camera and cursor control off. Rehearse gestures before activating desktop input.
- Pause on hand selection changes and when leaving Dashboard. Disarm on camera cancellation and clear pointer history on stop.
- Register a configurable emergency shortcut and use a separate watchdog for held buttons.
- Inspect measured frame rates, latency, handedness confidence, memory, CPU and the current session log.

### Distribution

- Include a standalone Windows executable, a folder-based ZIP, SHA-256 checksums and source-level build and test instructions.
