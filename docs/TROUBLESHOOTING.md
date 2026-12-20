# Troubleshooting

## Startup

For a ZIP installation, extract the complete archive to a writable local directory. Keep `AirPointer.exe` next to `_internal`. The standalone `AirPointer-Windows-x64.exe` extracts its own runtime and needs writable temporary storage. Both are unsigned x64 Windows builds.

A model integrity error means the bundled model did not match the expected checksum. Restore the original package. In a source checkout, use 64-bit CPython 3.13 and run `install.cmd` from Command Prompt. Use a dedicated environment with only the pinned OpenCV distribution.

For an offline check, run the applicable command in a writable directory. In PowerShell, wait for the GUI process to exit before reading the report.

```powershell
Start-Process -FilePath .\AirPointer-Windows-x64.exe -ArgumentList '--self-test','report.json' -Wait
Get-Content .\report.json
```

Use `AirPointer.exe` instead for the folder build. Review reports for local paths before sharing anything.

## No camera or interrupted preview

Check Windows camera privacy settings for desktop apps and close competing camera previews. Try 640 × 480 at 30 fps. Automatic selection probes indices 0 through 7 using DirectShow and Media Foundation. Choose a camera index manually if needed. Drivers may ignore a requested format. Check the actual resolution and rate in Diagnostics.

A read failure or stalled stream stops desktop control. Reconnect the camera and start a new preview. Some drivers can take time to release a device. If a driver never returns, close and reopen AirPointer.

## Cursor stays still

1. Check the Dashboard badge. **Preview only** and **Test mode** leave desktop control off. Click **Enable control** on Dashboard and keep that page open.
2. Match the Dashboard hand selector to the label near the wrist. Some drivers mirror the source image. Switching hands requires **Resume control**.
3. Extend only your index finger. Confirm **Active gesture** reads **Index finger** and the target coordinates change. Verify the binding is **Move cursor** in Gesture Studio.
4. Spread your palm after a fist pause. Use **Resume control** after a manual pause.
5. Release any held mouse buttons or modifier keys. Test in an ordinary window. Windows can block input on secure desktops and in elevated programs.

If another program owns the emergency shortcut, select a different combination in Settings. Control stays disabled if Windows refuses registration or the safety process fails to start.

## Precision and performance

Keep the wrist and fingertips in frame with even lighting. Try one hand first. Draw a comfortable tracking area in Calibration. Smaller areas or higher sensitivity increase pointer travel. Increase smoothing and the pixel dead zone for jitter. Reduce smoothing if small movements lag.

The index gap is thumb-to-index distance relative to palm size. Choose a threshold between the open and closed readings. The release threshold adds 12 percentage points. For accidental clicks, lower the threshold or increase cooldown. If taps become drags, increase drag delay.

Efficiency, Balanced and Detail cap inference width at 480, 720 and 1280 pixels respectively. A smaller input is never enlarged for inference. Use Efficiency if processing runs behind. After monitor changes, reselect the display. All-displays mode clamps positions in gaps to the closest monitor edge.

## Preferences and logs

Export a backup in Settings. To reset preferences, close the app and rename `%LOCALAPPDATA%\AirPointer\settings.json`. Invalid settings fall back to defaults. The session log is available in Diagnostics until you close the app. Copy only relevant lines and remove personal paths, account identifiers and device names.
