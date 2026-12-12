# ModTube Dads TV: package and test

**Target:** Samsung UE32T4307AKXXU (2020 T4307 family), Tizen TV Web App. Build only `tv/dads`; the phone APK and Digihome Android TV APK are unrelated. A GitHub source ZIP or desktop browser preview does not install on the TV.

## Check before signing

From the repo root, run `sh scripts/verify-dads-tv.sh`. This only checks the manifest and local assets. Use a real 117×117 launcher PNG and retain the same application ID and package ID on upgrades. Package from the exact tested commit; record its commit hash, version, SDK version and WGT checksum separately from the installed-TV verdict.

## Build and sign on the authorised development computer

1. Install Tizen Studio with the Samsung TV Extension and Samsung Certificate Extension. In Certificate Manager, create or select a **Samsung → TV** profile. It needs an author certificate and a distributor certificate for the permitted test TV’s DUID. Keep DUID, certificate backups, passwords and the signing profile local. Never commit or send them in chat. Reuse the original author certificate for upgrades.
2. Run these commands from the repo root after making `tizen` available on PATH. Replace the profile placeholder with the profile name shown in Certificate Manager.

   ```sh
   SAMSUNG_TV_PROFILE='your existing certificate profile'
   stage="$(sh scripts/stage-dads-tv.sh)" &&
     sh scripts/verify-dads-tv.sh "$stage" &&
     tizen build-web -- "$stage" &&
     tizen package -t wgt -s "$SAMSUNG_TV_PROFILE" -- "$stage/.buildResult"
   ```

If your Studio release expects project metadata, create a separate Samsung TV Web Application project from the empty template, copy the same six runtime files into that project and verify the finished WGT. Do not import the whole MobTube repo.

3. Inspect the actual output filename in `$stage/.buildResult`. Run `sh scripts/verify-dads-tv.sh tv/dads "$stage/.buildResult/<actual filename>.wgt"` and record the checksum (`shasum -a 256` on macOS, or `sha256sum` on Linux). Two signature XML documents are necessary but not sufficient: this check is not cryptographic verification and does not establish the TV’s acceptance. A ZIP renamed to .wgt is not signed.

## Optional playback destination check (no install)

With the TV owner's agreement, open `https://youtu.be/aqz-KE-bpKQ` in the TV's existing Internet app. Note whether Internet or YouTube handles it and check for both picture and sound. If it doesn't work, don't change settings; note what opens or what error appears. This tests only the destination the app links to. It does not verify the signed package, Samsung Application Control, or return focus.

## Owner-approved physical check (not part of CI)

Only with the owner’s agreement, follow Samsung’s TV Device guide to use Developer Mode with a development computer on the same local network. Do not change ports, router settings, or existing TV apps. Use `sdb devices` to confirm the intended target, then Samsung Studio **Run As → Tizen Web Application**, or the CLI below. Use the **application ID** from the manifest, not just its package ID.

```sh
TV_TARGET='target name shown by sdb devices'
WGT_BASENAME='actual filename ending .wgt'
APP_ID='application ID from config.xml'
tizen install -t "$TV_TARGET" --name "$WGT_BASENAME" -- "$stage/.buildResult" &&
  tizen run -t "$TV_TARGET" -p "$APP_ID"
```

Record each gate independently: owner-approved install and cold launch; D-pad selection and Back; input keyboard; Saved persistence after app restart; official watch-link handler launch, actual video picture and sound, and return to Saved. Check 1280×720 app layout on the physical screen and test offline error handling. If the TV has no usable watch handler, say so; browser preview or a successful package does not prove video playback. Leave the Android variants untouched.

Official references: [Install Samsung TV SDK](https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/installing-tv-sdk.html), [Samsung TV certificates](https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/creating-certificates.html), [CLI commands](https://developer.samsung.com/smarttv/develop/getting-started/using-sdk/command-line-interface.html), [Test on the TV](https://developer.samsung.com/smarttv/develop/getting-started/using-sdk/tv-device.html).
