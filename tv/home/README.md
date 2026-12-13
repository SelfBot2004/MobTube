# ModTube Home TV offline preview

Separate Android TV app for the Digihome 50T21UHDA Android TV 11 target. Package `com.selfbot2004.modtube.home`. It does not replace the TV launcher or the phone, Dad’s Tizen app, or VeyTube. It has no network permission, account, provider integration or playback. The one sample is labelled as an offline demo and exists solely to exercise the D-pad flow.

Build from the repository root with JDK 17, Android SDK 35 and Gradle 8.9:

```sh
gradle --project-dir tv/home assembleDebug
```

The independent Home TV workflow builds a disposable debug package and checks the TV launcher, visible focus, Home → Saved → demo, editing Saved, restart persistence, safe-default confirmation for removal, and Back with Android 11 TV emulator keys. An empty Saved screen focuses a direct link to the offline demo. Saving from Home focuses a direct Saved-library action rather than Remove; leaving that shortcut restores the same focus. It does not publish the APK or install on any physical TV. The QA driver refuses physical or non-TV devices. A pass will not verify the Digihome’s remote, screen overscan, or picture and sound.

Next: review the remote route and launcher art in the emulator; test TV font/overscan; agree and verify an authorised playback route separately from the phone blocker. No account/keys, release signing or hardware changes are part of this preview.
