# Verification scope

The first public release includes the fix for reversed hand labels found during development. The camera worker identifies the physical hand using the original image, then mirrors both the preview and the coordinates. The regression test moves a pointing-hand photo across the frame and checks the direction of pointer commands for both hands.

## Evidence

- The project owner reported a successful manual test on a Windows PC.
- The automated suite runs on Windows x64 with CPython 3.13. It checks camera selection and failure, stale frames, hand geometry, gesture timing, mapping, monitor boundaries, settings validation and the desktop input interlock.
- The model tests use the bundled MediaPipe model. A black-frame test runs by default. Two optional tests use public MediaPipe photos to check detection, classification, handedness and pointer direction. See [test setup](../CONTRIBUTING.md).
- Automated tests use a mock for Windows input. The separate shortcut check registers the real hotkey and sends a private message to its own thread. It cannot establish whether a physical keypress will reach another application.
- The packaging script checks both executables offscreen. Each check opens the five application pages, starts and closes the watchdog and processes 60 blank frames. It leaves the camera and desktop input off.

These checks do not establish a minimum frame rate or guarantee performance on other hardware. They also do not verify every live secondary-hand action, mixed-DPI monitor layout or crash scenario.

## Interpreting diagnostics

The camera rate counts completed reads. Tracking rate counts completed inference results. Latency covers time after a successful read through inference, including the worker handoff. Exposure, driver buffering, rendering and display refresh are outside that interval. Skipped frames count unread capture frames replaced with newer ones.

MediaPipe returns a handedness confidence score. The adjustable tracking threshold is a model input. These have different meanings. CPU usage measures AirPointer's share of total logical CPU capacity. Memory shows the process working set.

## Hardware checks for maintainers

Use a disposable window with no unsaved work and keep a physical mouse available. Check preview orientation, hand switching, calibration and gesture recognition before enabling control. Test the emergency shortcut with another window focused. Check button release on hand loss and device disconnection. Repeat with different cameras, display layouts and lighting. Record the environment and results without collecting footage.
