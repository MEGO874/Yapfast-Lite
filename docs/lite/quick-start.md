# Yapfast Lite for Windows x64

Unzip the entire folder and keep the files together. No installer or Electron runtime is required. For the Russian guide, open `README.ru.md` in this folder.

**Before signing in**, remember that this is an unsigned, unofficial build of [Yapfast](https://github.com/yapfast/yapfast). Third-party clients can put your Discord account at [risk of suspension](https://github.com/yapfast/yapfast#will-discord-ban-me). You can try the demo without an account.

## First launch

- Run **Demo.cmd** to try fictional conversations locally. It uses `%LOCALAPPDATA%\YapfastLiteDemo`. The demo cannot place real calls.
- Run **YapfastLite.exe** for everyday use. Choose **Show the code** if you decide to sign in with the Discord mobile app. Only scan a code from your own window. Never send anyone a QR code or login credential.
- Lite has its own profile in `%LOCALAPPDATA%\YapfastLite`. Login details use the Windows credential store. Other clients can be closed after signing in.

## Calls and notifications

Join a voice channel or open a direct conversation to start a call. Select your devices in **Voice & Video**. If your microphone is silent, check Windows microphone permissions for desktop apps. Keep RNNoise enabled for lighter noise reduction.

Right-click the tray icon and choose **Test notification**. If the banner does not appear, check Windows notification permissions and Do not disturb. For real messages, check the app, server and channel settings as well.

Closing the window can leave Lite connected in the tray. Choose **Quit** in the tray to stop calls and notifications. Quitting the process preserves a saved login. To disconnect an account, sign out inside the application before deleting its data.

## Update or verify

Download updates from [MEGO874/Yapfast-Lite releases](https://github.com/MEGO874/Yapfast-Lite/releases). Compare the download with `SHA256SUMS.txt`, quit the running app and extract the new ZIP into a fresh folder. Keep the existing profile unless you intend to start over.

The [project README](https://github.com/MEGO874/Yapfast-Lite#readme) includes test results, source and build instructions. See `BUILD.json` for this build, `LICENSE.txt` for the GNU GPL and `ThirdParty.zip` for third-party notices. Original English guide © 2026 MEGO874, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The software is GPL-3.0-or-later.
