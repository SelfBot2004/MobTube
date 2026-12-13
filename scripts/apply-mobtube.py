"""Apply the MobTube-only flavor to a fresh pinned SmartTube checkout."""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = "0fa4c75120950ba951684ee9ba6b02895e449f4e"
target = Path(sys.argv[1]).resolve()
actual = subprocess.check_output(["git", "-C", str(target), "rev-parse", "HEAD"], text=True).strip()
if actual != UPSTREAM:
    raise SystemExit(f"Wrong upstream commit: {actual}")
app = target / "smarttubetv"
gradle = app / "build.gradle"
src = gradle.read_text()
marker = "    productFlavors {"
if "        stmobile {" not in src:
    assert src.count(marker) == 1, "Unexpected upstream flavor layout"
    src = src.replace(marker, marker + """
        stmobile {
            applicationId "com.selfbot2004.mobtube"
            matchingFallbacks = ['stfdroid']
            minSdkVersion 26
            targetSdkVersion project.properties.compileSdkVersion
            versionCode 1
            versionName "0.1.0"
            ndk {
                abiFilters 'armeabi-v7a', 'arm64-v8a', 'x86'
            }
        }""")
    src = src.replace('def project = "SmartTube"', 'def project = variant.flavorName == "stmobile" ? "MobTube" : "SmartTube"')
    gradle.write_text(src)
# Resolve a modern AndroidX stack only in the MobTube instrumentation APK.
# Android 12+ requires explicit exports on AndroidX Test's internal activities.
test_core = "    androidTestStmobileImplementation 'androidx.test:core:1.5.0'"
if test_core not in src:
    anchor = "    androidTestImplementation 'androidx.test.ext:junit:' + testXSupportVersion"
    if src.count(anchor) != 1:
        raise SystemExit("Unexpected upstream test dependencies")
    src = src.replace(anchor, anchor + "\n" + test_core + """
    androidTestStmobileImplementation 'androidx.test:runner:1.5.2'
    androidTestStmobileImplementation 'androidx.test.ext:junit:1.1.5'""", 1)
    gradle.write_text(src)
shutil.copytree(ROOT / "mobtube" / "overlay", app, dirs_exist_ok=True)

# The Activity hook checks this exact APK and its log pipeline independently of Exo.
playback_activity = app / "src/main/java/com/liskovsoft/smartyoutubetv2/tv/ui/playback/PlaybackActivity.java"
activity_source = playback_activity.read_text()
activity_anchor = "        super.onCreate(savedInstanceState);"
if "STAGE ACTIVITY_ENTRY" not in activity_source:
    assert activity_source.count(activity_anchor) == 1, "Unexpected playback activity layout"
    playback_activity.write_text(activity_source.replace(activity_anchor, '''
        if (com.liskovsoft.smartyoutubetv2.tv.BuildConfig.DEBUG
                && "stmobile".equals(com.liskovsoft.smartyoutubetv2.tv.BuildConfig.FLAVOR)) {
            android.util.Log.i("MobTubePlaybackQa", "STAGE ACTIVITY_ENTRY");
        }
''' + activity_anchor, 1))

# Fixed labels for one-press delayed Back diagnosis; no change to navigation.
def add_back_hook(path, anchor, replacement, sentinel):
    source = path.read_text()
    if sentinel not in source:
        if source.count(anchor) != 1:
            raise SystemExit(f"Unexpected delayed Back hook layout: {path.name}")
        path.write_text(source.replace(anchor, replacement, 1))

def back_marker(label):
    return ('if (com.liskovsoft.smartyoutubetv2.tv.BuildConfig.DEBUG'
            ' && "stmobile".equals(com.liskovsoft.smartyoutubetv2.tv.BuildConfig.FLAVOR)) '
            '{ android.util.Log.i("MobTubePlaybackQa", "' + label + '"); }')

back_dispatch = "        return super.dispatchKeyEvent(event);"
add_back_hook(playback_activity, back_dispatch, """        boolean backUp = event.getKeyCode() == KeyEvent.KEYCODE_BACK && event.getAction() == KeyEvent.ACTION_UP;
        if (backUp) { """ + back_marker("BACK_UP_DELIVERED") + """ }
        boolean handled = super.dispatchKeyEvent(event);
        if (backUp) {
            if (handled) { """ + back_marker("BACK_UP_HANDLED") + """ }
            else { """ + back_marker("BACK_UP_UNHANDLED") + """ }
        }
        return handled;""", "BACK_UP_DELIVERED")
for method, label in (("finish", "BACK_FINISH_REQUESTED"), ("finishReally", "BACK_FINISH_REALLY")):
    anchor = "    public void " + method + "() {"
    add_back_hook(playback_activity, anchor, anchor + "\n        " + back_marker(label), label)

events_back = playback_activity.parent / "mod" / "EventsOverridePlaybackFragment.java"
overlay_hide = "                        hideControlsOverlay(true);"
add_back_hook(events_back, overlay_hide, "                        " + back_marker("BACK_OVERLAY_CONSUMED") + "\n" + overlay_hide,
              "BACK_OVERLAY_CONSUMED")


# MobTube phone playback keeps Android's own navigation visible. Do not change the
# device-wide immersive confirmation or SmartTube's preference for other activities.
mother_activity = target / "common/src/main/java/com/liskovsoft/smartyoutubetv2/common/misc/MotherActivity.java"
mother_pref = "        mIsFullscreenModeEnabled = GeneralData.instance(this).isFullscreenModeEnabled();"
mother_hook = "    private void applyFullscreenModeIfNeeded() {"
add_back_hook(mother_activity, mother_pref, """        mIsFullscreenModeEnabled = !shouldKeepSystemBarsVisible()
                && GeneralData.instance(this).isFullscreenModeEnabled();""", "!shouldKeepSystemBarsVisible()")
add_back_hook(mother_activity, mother_hook, """    protected boolean shouldKeepSystemBarsVisible() {
        return false;
    }

""" + mother_hook, "protected boolean shouldKeepSystemBarsVisible()")
phone_hook = "    @Override\n    protected void initTheme() {"
add_back_hook(playback_activity, phone_hook, """    @Override
    protected boolean shouldKeepSystemBarsVisible() {
        return "stmobile".equals(com.liskovsoft.smartyoutubetv2.tv.BuildConfig.FLAVOR);
    }

""" + phone_hook, "protected boolean shouldKeepSystemBarsVisible()")


# Keep the control scoped to the phone flavor without replacing normal key handling.
if "private void attachMobTubeClosePlayer()" not in playback_activity.read_text():
    close_source = playback_activity.read_text()
    create_anchor = "            mPlaybackFragment = (PlaybackFragment) fragment;\n"
    pip_anchor = "        super.onPictureInPictureModeChanged(isInPictureInPictureMode);\n"
    field_anchor = "    @Override\n    public void onCreate(Bundle savedInstanceState) {\n"
    if any(close_source.count(a) != 1 for a in (create_anchor, pip_anchor, field_anchor)):
        raise SystemExit("Unexpected phone-only Close player hook layout")
    close_source = close_source.replace(create_anchor, create_anchor + "            attachMobTubeClosePlayer();\n", 1)
    close_source = close_source.replace(
        pip_anchor, pip_anchor + """
        if (mMobTubeClosePlayer != null) {
            mMobTubeClosePlayer.setVisibility(isInPictureInPictureMode ? android.view.View.GONE : android.view.View.VISIBLE);
        }
""", 1)
    close_source = close_source.replace(field_anchor, r'''
    // stmobile only: explicitly close the current player, without altering Android Back.
    private android.widget.Button mMobTubeClosePlayer;

    private void attachMobTubeClosePlayer() {
        if (!"stmobile".equals(com.liskovsoft.smartyoutubetv2.tv.BuildConfig.FLAVOR)
                || mPlaybackFragment == null || mMobTubeClosePlayer != null) return;
        float density = getResources().getDisplayMetrics().density;
        int gap = Math.round(8 * density);
        int minimum = (int) Math.ceil(48 * density);
        android.widget.FrameLayout overlay = new android.widget.FrameLayout(this);
        android.widget.Button button = new android.widget.Button(this);
        button.setText("Close player");
        button.setContentDescription("Close player");
        button.setTextColor(android.graphics.Color.WHITE);
        button.setTextSize(14);
        button.setAllCaps(false);
        button.setMinHeight(minimum);
        button.setMinWidth(minimum);
        button.setMinimumHeight(minimum);
        button.setMinimumWidth(minimum);
        android.graphics.drawable.GradientDrawable fill = new android.graphics.drawable.GradientDrawable();
        fill.setColor(0xED18202A);
        fill.setCornerRadius(Math.round(10 * density));
        button.setBackground(new android.graphics.drawable.RippleDrawable(
                android.content.res.ColorStateList.valueOf(0x40FFFFFF), fill, null));
        button.setPadding(gap * 2, gap, gap * 2, gap);
        button.setVisibility(isInPictureInPictureMode() ? android.view.View.GONE : android.view.View.VISIBLE);
        button.setOnClickListener(view -> {
            if (isFinishing() || isDestroyed() || isInPictureInPictureMode() || !button.isEnabled()) return;
            button.setEnabled(false);
            finishReally();
        });
        android.widget.FrameLayout.LayoutParams params = new android.widget.FrameLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.WRAP_CONTENT, android.view.ViewGroup.LayoutParams.WRAP_CONTENT,
                android.view.Gravity.TOP | android.view.Gravity.END);
        overlay.setPadding(gap, gap, gap, gap);
        overlay.setOnApplyWindowInsetsListener((view, insets) -> {
            int left = insets.getSystemWindowInsetLeft();
            int top = insets.getSystemWindowInsetTop();
            int right = insets.getSystemWindowInsetRight();
            int bottom = insets.getSystemWindowInsetBottom();
            if (android.os.Build.VERSION.SDK_INT >= 28 && insets.getDisplayCutout() != null) {
                android.view.DisplayCutout cutout = insets.getDisplayCutout();
                left = Math.max(left, cutout.getSafeInsetLeft());
                top = Math.max(top, cutout.getSafeInsetTop());
                right = Math.max(right, cutout.getSafeInsetRight());
                bottom = Math.max(bottom, cutout.getSafeInsetBottom());
            }
            view.setPadding(gap + left, gap + top, gap + right, gap + bottom);
            return insets; // Don't consume insets for the playback content.
        });
        overlay.addView(button, params);
        mMobTubeClosePlayer = button;
        addContentView(overlay, new android.view.ViewGroup.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT, android.view.ViewGroup.LayoutParams.MATCH_PARENT));
        overlay.requestApplyInsets();
    }

''' + field_anchor, 1)
    playback_activity.write_text(close_source)

# Debug-only observability for the actual rendering event. No URLs or account data are logged.
fragment = app / "src/main/java/com/liskovsoft/smartyoutubetv2/tv/ui/playback/PlaybackFragment.java"
needle = "        mExoPlayerController.setPlayer(mPlayer);"
source = fragment.read_text()
if "MobTubePlaybackQa" not in source:
    if source.count(needle) != 1:
        raise SystemExit("Unexpected playback initializer layout")
    fragment.write_text(source.replace(needle, needle + """
        if (com.liskovsoft.smartyoutubetv2.tv.BuildConfig.DEBUG
                && "stmobile".equals(com.liskovsoft.smartyoutubetv2.tv.BuildConfig.FLAVOR)) {
            android.util.Log.i("MobTubePlaybackQa", "STAGE PLAYER_BOUND");
            final SimpleExoPlayer observedPlayer = mPlayer;
            mPlayer.addVideoListener(new com.google.android.exoplayer2.video.VideoListener() {
                private boolean sampled;

                private Object currentPeriodUid() {
                    com.google.android.exoplayer2.Timeline timeline = observedPlayer.getCurrentTimeline();
                    int period = observedPlayer.getCurrentPeriodIndex();
                    return period >= 0 && period < timeline.getPeriodCount() ? timeline.getUidOfPeriod(period) : null;
                }

                @Override public void onRenderedFirstFrame() {
                    android.util.Log.i("MobTubePlaybackQa", "FIRST_FRAME");
                    if (sampled || mPlayer != observedPlayer || !isResumed() || getView() == null
                            || observedPlayer.isPlayingAd()) return;
                    final Video renderedVideo = getVideo();
                    final Object renderedPeriod = currentPeriodUid();
                    if (renderedVideo == null || renderedPeriod == null) return;
                    sampled = true;
                    final long session = android.os.SystemClock.elapsedRealtimeNanos();
                    final android.os.Handler observer = new android.os.Handler(observedPlayer.getApplicationLooper());
                    observer.post(new Runnable() {
                        private int seq;
                        @Override public void run() {
                            if (mPlayer != observedPlayer || !isResumed() || getView() == null
                                    || getVideo() != renderedVideo || observedPlayer.isPlayingAd()
                                    || !renderedPeriod.equals(currentPeriodUid())) return;
                            long position = observedPlayer.getContentPosition();
                            long duration = observedPlayer.getDuration();
                            if (position < 0 || (duration >= 0 && position > duration)) return;
                            android.util.Log.i("MobTubePlaybackQa", "CONTROL_SAMPLE session=" + session
                                    + " seq=" + seq + " t=" + android.os.SystemClock.elapsedRealtime()
                                    + " pos=" + position + " ready=" + (observedPlayer.getPlayWhenReady() ? 1 : 0)
                                    + " playing=" + (observedPlayer.isPlaying() ? 1 : 0));
                            if (++seq < 160) observer.postDelayed(this, 250);
                        }
                    });
                }
            });
            mPlayer.addListener(new com.google.android.exoplayer2.Player.EventListener() {
                @Override public void onPlayerError(com.google.android.exoplayer2.ExoPlaybackException error) {
                    String type;
                    switch (error.type) {
                        case 0: type = "SOURCE"; break;
                        case 1: type = "RENDERER"; break;
                        case 2: type = "UNEXPECTED"; break;
                        case 3: type = "REMOTE"; break;
                        case 4: type = "OOM"; break;
                        default: type = "OTHER";
                    }
                    String cause = "OTHER";
                    Throwable current = error.getCause();
                    for (int depth = 0; current != null && depth < 8; depth++, current = current.getCause()) {
                        switch (current.getClass().getSimpleName()) {
                            case "UnknownHostException": cause = "DNS"; break;
                            case "SSLHandshakeException": case "CertPathValidatorException": cause = "TLS"; break;
                            case "SocketTimeoutException": cause = "TIMEOUT"; break;
                            case "InvalidResponseCodeException": cause = "HTTP_STATUS"; break;
                            case "HttpDataSourceException": cause = "HTTP_IO"; break;
                            case "UnrecognizedInputFormatException": case "ParserException": cause = "FORMAT"; break;
                            case "BehindLiveWindowException": cause = "LIVE_WINDOW"; break;
                            case "DecoderInitializationException": case "DecoderException": case "CodecException": cause = "CODEC"; break;
                            default: continue;
                        }
                        if (!"HTTP_IO".equals(cause)) break;
                    }
                    android.util.Log.i("MobTubePlaybackQa", "PLAYER_ERROR type=" + type + " category=" + cause);
                }
            });
        }""", 1))

# Fixed stage labels only. Keep the original behavior and never log media URLs.
loader = target / "common/src/main/java/com/liskovsoft/smartyoutubetv2/common/app/models/playback/controllers/VideoLoaderController.java"
loader_source = loader.read_text()
def stage(label):
    return ('if (com.liskovsoft.smartyoutubetv2.common.BuildConfig.DEBUG'
            ' && getContext() != null && "com.selfbot2004.mobtube".equals(getContext().getPackageName())) '
            '{ android.util.Log.i("MobTubePlaybackQa", "STAGE ' + label + '"); }')
if "MobTubePlaybackQa" not in loader_source:
    for anchor, label in (
        ("        mFormatInfoAction = mediaItemManager.getFormatInfoObserve(video.videoId)", "FORMAT_REQUEST"),
        ("                               mErrorFixerController.runFormatErrorAction(error);", "FORMAT_ERROR"),
        ('            Log.d(TAG, "Empty format info received.', "FORMAT_EMPTY"),
    ):
        if loader_source.count(anchor) != 1:
            raise SystemExit("Unexpected player load stage layout")
        indent = anchor[:len(anchor) - len(anchor.lstrip())]
        loader_source = loader_source.replace(anchor, indent + stage(label) + "\n" + anchor, 1)
    block = "        if (formatInfo.isUnplayable()) {\n"
    if loader_source.count(block) != 1:
        raise SystemExit("Unexpected playability check layout")
    loader_source = loader_source.replace(block, block + "            " + stage("FORMAT_UNPLAYABLE") + "\n", 1)
    loader.write_text(loader_source)

# Fixed-label lifecycle only; leave scheduling/transport/playback unchanged.
if "STAGE FORMAT_COMPLETED" not in loader_source:
    request = "        mFormatInfoAction = mediaItemManager.getFormatInfoObserve(video.videoId)\n"
    callback = "    private void processFormatInfo(MediaItemFormatInfo formatInfo) {\n"
    boundary = "    private void reloadVideo(int delayMs) {\n"
    if any(loader_source.count(a) != 1 for a in (request, callback, boundary)):
        raise SystemExit("Unexpected format lifecycle layout")
    loader_source = loader_source.replace(
        request,
        request + "                .doOnComplete(() -> { " + stage("FORMAT_COMPLETED") + " })\n"
        "                .doOnDispose(() -> { " + stage("FORMAT_DISPOSED") + " })\n",
        1,
    )
    before, rest = loader_source.split(callback, 1)
    handler, after = rest.split(boundary, 1)
    target_check = "        if (player == null || getVideo() == null) {\n"
    if handler.count(target_check) != 1:
        raise SystemExit("Unexpected format handler target guard")
    handler = handler.replace(target_check, target_check + "            " + stage("FORMAT_NO_TARGET") + "\n", 1)
    lines = handler.splitlines(keepends=True)
    for method in ("openMerged", "openDash", "openSabr", "openDashUrl", "openHlsUrl", "openUrlList"):
        prefix = "player." + method + "("
        indices = [i for i, line in enumerate(lines) if line.lstrip().startswith(prefix)]
        if len(indices) != 1:
            raise SystemExit("Unexpected format handoff: " + method)
        idx = indices[0]
        line = lines[idx]
        indent = line[:len(line) - len(line.lstrip())]
        lines.insert(idx, indent + stage("FORMAT_HANDOFF") + "\n")
    loader_source = before + callback + "        " + stage("FORMAT_VALUE") + "\n" + "".join(lines) + boundary + after
    loader.write_text(loader_source)

# Debug-phone format boundary: observe the existing callable, never alter its scheduling,
# timeout, response, or retry. No video identifiers, URLs, or exception text in these labels.
format_service = target / "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/service/YouTubeMediaItemService.java"
service_source = format_service.read_text()
if "Runnable onWorkerEnter, Runnable onWorkerExit" not in service_source:
    hook = """    @Override
    public Observable<MediaItemFormatInfo> getFormatInfoObserve(String videoId, String clickTrackingParams) {
"""
    if service_source.count(hook) != 1:
        raise SystemExit("Unexpected format worker boundary")
    service_source = service_source.replace(hook, """    public Observable<MediaItemFormatInfo> getFormatInfoObserve(String videoId,
            Runnable onWorkerEnter, Runnable onWorkerExit) {
        return RxHelper.fromCallable(() -> {
            onWorkerEnter.run();
            try {
                return getFormatInfo(videoId);
            } finally {
                onWorkerExit.run();
            }
        });
    }

""" + hook, 1)
    format_service.write_text(service_source)
loader_source = loader.read_text()
if "STAGE FORMAT_MAIN_HEARTBEAT" not in loader_source:
    hook = "        mFormatInfoAction = mediaItemManager.getFormatInfoObserve(video.videoId)\n"
    if loader_source.count(hook) != 1:
        raise SystemExit("Unexpected format main boundary")
    loader_source = loader_source.replace(hook, """        boolean mobTubeFormatQa = com.liskovsoft.smartyoutubetv2.common.BuildConfig.DEBUG
                && getContext() != null && "com.selfbot2004.mobtube".equals(getContext().getPackageName());
        io.reactivex.Observable<MediaItemFormatInfo> formatSource;
        if (mobTubeFormatQa && mediaItemManager instanceof com.liskovsoft.youtubeapi.service.YouTubeMediaItemService) {
            formatSource = ((com.liskovsoft.youtubeapi.service.YouTubeMediaItemService) mediaItemManager)
                    .getFormatInfoObserve(video.videoId,
                            () -> android.util.Log.i("MobTubePlaybackQa", "STAGE FORMAT_WORKER_ENTER"),
                            () -> android.util.Log.i("MobTubePlaybackQa", "STAGE FORMAT_WORKER_EXIT"));
            Utils.postDelayed(() -> android.util.Log.i("MobTubePlaybackQa", "STAGE FORMAT_MAIN_HEARTBEAT"), 2000);
        } else {
            formatSource = mediaItemManager.getFormatInfoObserve(video.videoId);
        }
        mFormatInfoAction = formatSource
""", 1)
    loader.write_text(loader_source)

# Split the observed pending worker into monitor wait vs serialized lookup. Only the
# debug-phone overload passes callbacks; all normal lookups use the existing two-arg API.
format_wrapper = target / "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/service/internal/FormatInfoWrapper.kt"
wrapper_source = format_wrapper.read_text()
if "onLookupReturned: Runnable?" not in wrapper_source:
    start = "    fun getFormatInfo(videoId: String?, clickTrackingParams: String?): MediaItemFormatInfo? {\n"
    next_method = "    @JvmStatic\n    fun switchNextClient(force: Boolean) {"
    if wrapper_source.count(start) != 1 or wrapper_source.count(next_method) != 1:
        raise SystemExit("Unexpected serialized format layout")
    before, rest = wrapper_source.split(start, 1)
    lookup, after = rest.split(next_method, 1)
    for anchor, label in (
        ("            synchronized(lock) {\n", "                onMonitorAcquired?.run()\n"),
        ("                checkSigned()\n", "                onLookupPrepared?.run()\n"),
        ("                val formatInfo = firstPlayable(videoId, clickTrackingParams)\n",
         "                onLookupReturned?.run()\n"),
    ):
        if lookup.count(anchor) != 1:
            raise SystemExit("Unexpected serialized format phase")
        lookup = lookup.replace(anchor, anchor + label, 1)
    wrapper_source = before + """    fun getFormatInfo(videoId: String?, clickTrackingParams: String?): MediaItemFormatInfo? =
        getFormatInfo(videoId, clickTrackingParams, null, null, null)

    @JvmStatic
    fun getFormatInfo(videoId: String?, clickTrackingParams: String?, onMonitorAcquired: Runnable?,
                      onLookupPrepared: Runnable?, onLookupReturned: Runnable?): MediaItemFormatInfo? {
""" + lookup + next_method + after
    format_wrapper.write_text(wrapper_source)
service_source = format_service.read_text()
if "STAGE FORMAT_MONITOR_ACQUIRED" not in service_source:
    anchor = "            onWorkerEnter.run();\n            try {\n                return getFormatInfo(videoId);\n"
    if service_source.count(anchor) != 1:
        raise SystemExit("Unexpected diagnostic format worker call")
    service_source = service_source.replace(anchor, """            onWorkerEnter.run();
            try {
                return FormatInfoWrapper.getFormatInfo(videoId, null,
                        () -> android.util.Log.i("MobTubePlaybackQa", "STAGE FORMAT_MONITOR_ACQUIRED"),
                        () -> android.util.Log.i("MobTubePlaybackQa", "STAGE FORMAT_LOOKUP_PREPARED"),
                        () -> android.util.Log.i("MobTubePlaybackQa", "STAGE FORMAT_LOOKUP_RETURNED"));
""", 1)
    format_service.write_text(service_source)

# Phone-only waiting feedback. No timeout is sent to playback/network logic.
playback_view = target / "common/src/main/java/com/liskovsoft/smartyoutubetv2/common/app/views/PlaybackView.java"
def add_stall_hook(path, marker, edits):
    src = path.read_text()
    if marker in src:
        return
    for anchor, replacement in edits:
        if src.count(anchor) != 1:
            raise SystemExit("Unexpected slow-format layout in " + path.name + ": " + anchor.strip())
        src = src.replace(anchor, replacement, 1)
    path.write_text(src)

progress = "    void showProgressBar(boolean show);"
add_stall_hook(playback_view, "beginMobTubeFormatNotice", [(progress, progress + """
    default Runnable beginMobTubeFormatNotice() { return null; }
""")])
frag_class = "public class PlaybackFragment extends SeekModePlaybackFragment implements PlaybackView {"
add_stall_hook(fragment, "beginMobTubeFormatNotice", [(frag_class, frag_class + """
    @Override
    public Runnable beginMobTubeFormatNotice() {
        if (!"stmobile".equals(com.liskovsoft.smartyoutubetv2.tv.BuildConfig.FLAVOR)) return null;
        android.app.Activity activity = getActivity();
        return activity instanceof PlaybackActivity
                ? ((PlaybackActivity) activity).beginMobTubeFormatNotice() : null;
    }
""")])
format_source_marker = "        mFormatInfoAction = formatSource\n"
format_value = "                .subscribe(this::processFormatInfo,\n"
add_stall_hook(loader, "beginMobTubeFormatNotice", [
    (format_source_marker, """        PlaybackView noticeOwner = getPlayer();
        Runnable finishNotice = noticeOwner == null ? null : noticeOwner.beginMobTubeFormatNotice();
""" + format_source_marker + """                .doOnTerminate(() -> { if (finishNotice != null) finishNotice.run(); })
                .doOnDispose(() -> { if (finishNotice != null) finishNotice.run(); })
"""),
    (format_value, """                .subscribe(value -> {
                               if (finishNotice != null) finishNotice.run();
                               processFormatInfo(value);
                           },
"""),
])
overlay_add = "        overlay.addView(button, params);\n"
pause_start = "    protected void onPause() {\n"
pip_start = "        super.onPictureInPictureModeChanged(isInPictureInPictureMode);\n"
close_start = "    public void finishReally() {\n"
activity_field = "    private android.widget.Button mMobTubeClosePlayer;\n"
add_stall_hook(playback_activity, "beginMobTubeFormatNotice", [
    (activity_field, activity_field + """
    private android.widget.TextView mMobTubeFormatNotice;
    private Object mMobTubeFormatNoticeToken;
    private Runnable mMobTubeShowFormatNotice;
    private boolean mMobTubeFormatNoticePaused;

    Runnable beginMobTubeFormatNotice() {
        if (mMobTubeFormatNotice == null || mMobTubeFormatNoticePaused
                || isInPictureInPictureMode() || isFinishing() || isDestroyed()) return null;
        clearMobTubeFormatNotice();
        final Object token = new Object();
        mMobTubeFormatNoticeToken = token;
        mMobTubeShowFormatNotice = () -> {
            if (mMobTubeFormatNoticeToken == token && !mMobTubeFormatNoticePaused
                    && !isInPictureInPictureMode() && !isFinishing() && !isDestroyed()) {
                mMobTubeFormatNotice.setVisibility(android.view.View.VISIBLE);
            }
        };
        mMobTubeFormatNotice.postDelayed(mMobTubeShowFormatNotice, 18_000);
        java.lang.ref.WeakReference<PlaybackActivity> owner = new java.lang.ref.WeakReference<>(this);
        return () -> {
            PlaybackActivity activity = owner.get();
            if (activity != null) activity.runOnUiThread(() -> {
                if (activity.mMobTubeFormatNoticeToken == token) activity.clearMobTubeFormatNotice();
            });
        };
    }

    private void clearMobTubeFormatNotice() {
        mMobTubeFormatNoticeToken = null;
        if (mMobTubeFormatNotice != null) {
            if (mMobTubeShowFormatNotice != null) mMobTubeFormatNotice.removeCallbacks(mMobTubeShowFormatNotice);
            mMobTubeFormatNotice.setVisibility(android.view.View.GONE);
        }
        mMobTubeShowFormatNotice = null;
    }
"""),
    (overlay_add, overlay_add + """
        android.widget.TextView notice = new android.widget.TextView(this);
        notice.setText("Video is taking longer than usual");
        notice.setTextColor(android.graphics.Color.WHITE);
        notice.setTextSize(14);
        notice.setGravity(android.view.Gravity.CENTER);
        notice.setPadding(gap * 2, gap, gap * 2, gap);
        notice.setAccessibilityLiveRegion(android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE);
        notice.setVisibility(android.view.View.GONE);
        android.graphics.drawable.GradientDrawable noticeFill = new android.graphics.drawable.GradientDrawable();
        noticeFill.setColor(0xED18202A);
        noticeFill.setCornerRadius(Math.round(10 * density));
        notice.setBackground(noticeFill);
        android.widget.FrameLayout.LayoutParams noticeParams = new android.widget.FrameLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.WRAP_CONTENT, android.view.ViewGroup.LayoutParams.WRAP_CONTENT,
                android.view.Gravity.CENTER);
        // Keep the existing center spinner visible and give long text side gutters.
        noticeParams.topMargin = Math.round(54 * density);
        noticeParams.leftMargin = noticeParams.rightMargin = gap * 2;
        overlay.addView(notice, noticeParams);
        notice.addOnAttachStateChangeListener(new android.view.View.OnAttachStateChangeListener() {
            @Override public void onViewAttachedToWindow(android.view.View view) {}
            @Override public void onViewDetachedFromWindow(android.view.View view) {
                clearMobTubeFormatNotice();
            }
        });
        mMobTubeFormatNotice = notice;
"""),
    ("    @Override\n" + pause_start, """    @Override
    protected void onResume() {
        mMobTubeFormatNoticePaused = false;
        super.onResume();
    }

    @Override
""" + pause_start + """        mMobTubeFormatNoticePaused = true;
        clearMobTubeFormatNotice();
"""),
    (pip_start, pip_start + "        if (isInPictureInPictureMode) clearMobTubeFormatNotice();\n"),
    (close_start, close_start + "        clearMobTubeFormatNotice();\n"),
    ("    public void finish() {\n", "    public void finish() {\n        clearMobTubeFormatNotice();\n"),
])
