# Security policy

## Reporting a vulnerability

Use [GitHub's private vulnerability report form](https://github.com/ThechillBoy/AirPointer/security/advisories/new) for sensitive reports. If the form is unavailable, open an issue asking for a private contact channel and withhold sensitive details until one is available.

Include the affected version, Windows version, installation type, expected behavior, observed behavior and minimal steps to reproduce in a test environment. Describe the potential impact on camera privacy or desktop control. Remove personal file paths, device names and account details. Never submit credentials, private keys, camera footage or personal images.

The latest public release is the maintenance target. Please allow the maintainers time to investigate and coordinate a fix before disclosing details publicly.

## Using AirPointer safely

- Install from [this project's releases](https://github.com/ThechillBoy/AirPointer/releases) or build from reviewed source. Release binaries are unsigned. Check the listed SHA-256 against your download.
- Run as a normal user. Keep the physical mouse and keyboard accessible. Test the emergency shortcut before interacting with important content.
- Start in Gesture Studio and check the selected hand before enabling desktop control. Use **Stop** to turn off the camera. **Pause** leaves the preview running.
- Press **Ctrl+Shift+F8** by default if input behaves unexpectedly. If a button remains held after an interruption, press and release the corresponding physical mouse button.

AirPointer uses local camera processing and a separate button-release watchdog. The watchdog cannot guarantee recovery if Windows blocks input or both processes terminate together. Review any exported settings and diagnostic reports before sharing.
