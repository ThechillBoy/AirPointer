# Contributing to AirPointer

Small, focused pull requests are welcome. For a significant change, describe the use case and proposed behavior in an issue first. For security-sensitive issues, follow [SECURITY.md](SECURITY.md).

## Set up a development checkout

Use 64-bit Windows and CPython 3.13 x64. Fork the repository, clone your fork, and run these commands from Command Prompt in the repository root.

```bat
git switch -c fix/short-description
install.cmd
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe main.py --self-test
```

The core suite and self-test leave the webcam and desktop input off. Two image-based tests are optional. The self-test exercises the bundled model, Qt pages and watchdog. Use `run.cmd` to launch the app interactively.

## Optional photo tests

Download Google's original public MediaPipe fixtures to a directory outside the repository. Keep their filenames unchanged.

- [pointing_up.jpg](https://storage.googleapis.com/mediapipe-assets/pointing_up.jpg)
- [fist.jpg](https://storage.googleapis.com/mediapipe-assets/fist.jpg)
- [victory.jpg](https://storage.googleapis.com/mediapipe-assets/victory.jpg)
- [right_hands.jpg](https://storage.googleapis.com/mediapipe-assets/right_hands.jpg)

Set `AIRPOINTER_FIXTURES` to the directory containing all four files and rerun the suite. For example, if the directory is a sibling of your checkout named `fixtures`, use the following commands.

```bat
set "AIRPOINTER_FIXTURES=%CD%\..\fixtures"
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe scripts\benchmark.py "%AIRPOINTER_FIXTURES%\pointing_up.jpg"
```

The benchmark measures repeated still-image inference. Do not label these timings as live camera FPS.

## Check your change

- Keep pose geometry separate from timing and operating-system input. Add a regression test that fails before a bug fix.
- Keep desktop actions behind explicit activation and the shared output gate. Check hand loss, pause, stop and cancellation for changes involving held buttons.
- Use the mock emitter for tests. With live control off, `scripts\check_hotkey.py` briefly registers the default shortcut and posts a message only to its own thread.
- For interface changes, exercise both hand choices and the test-only flow. Report which hardware checks you actually performed.
- Keep camera frames, personal images, credentials, settings exports, local paths and build products out of Git and issue attachments.

## Build and submit

Run `build.cmd` to regenerate the two executables, test each one and produce the archive and checksums in `dist`. This replaces generated build outputs. Use a clean checkout for release builds.

Review `git diff --check` and `git status --short` before committing. In the pull request, explain the behavior change, testing and any remaining hardware limitations. Contributions are accepted under the project's [MIT License](LICENSE).
