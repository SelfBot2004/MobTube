# Offline AVC fixture

`mobtube_offline_avc.mp4` is an original synthetic test pattern. It contains no third-party footage, audio, credentials or network data. It is copied only into the `androidTestStmobile` source set, after the application APK is built. The test APK is not a release asset.

The checked-in file is 3310 bytes with 120 AVC constrained baseline frames (160×90, yuv420p, 15 fps, 8 seconds), fully decoded during preparation. The workflow checks SHA-256 before copying it:

`21e9429cfa52ce34f8bf121aa6151bbdb2bd4f8e5ccd42a46c92aa9be8301e69`

Regeneration equivalent (encoder versions may produce different bytes):

```sh
ffmpeg -f lavfi -i testsrc2=size=160x90:rate=15 \
  -vf 'drawbox=x=0:y=0:w=iw:h=ih:color=navy:t=fill,drawbox=x=24:y=24:w=112:h=42:color=white:t=fill' \
  -t 8 -c:v libx264 -profile:v baseline -pix_fmt yuv420p -threads 1 -an \
  -movflags +faststart mobtube_offline_avc.mp4
```

A passing offline check verifies a local renderer path, not online playback or the shipping app's visible surface.
