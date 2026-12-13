package com.liskovsoft.smartyoutubetv2.tv.mobile;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Rect;
import android.net.ConnectivityManager;
import android.net.Uri;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.SurfaceView;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.google.android.exoplayer2.ExoPlaybackException;
import com.google.android.exoplayer2.Player;
import com.google.android.exoplayer2.SimpleExoPlayer;
import com.google.android.exoplayer2.source.ProgressiveMediaSource;
import com.google.android.exoplayer2.trackselection.AdaptiveTrackSelection;
import com.google.android.exoplayer2.upstream.FileDataSource;
import com.google.android.exoplayer2.video.VideoListener;
import com.liskovsoft.smartyoutubetv2.common.exoplayer.other.ExoPlayerInitializer;
import com.liskovsoft.smartyoutubetv2.common.exoplayer.versions.renderer.CustomOverridesRenderersFactory;
import com.liskovsoft.smartyoutubetv2.common.exoplayer.versions.selector.RestoreTrackSelector;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.security.MessageDigest;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;

/** Isolated test overlay, not the shipped player screen and never live release evidence. */
@RunWith(AndroidJUnit4.class)
public final class VisibleOfflineAvcTest {
    private static final String FIXTURE_SHA =
            "21e9429cfa52ce34f8bf121aa6151bbdb2bd4f8e5ccd42a46c92aa9be8301e69";

    @Test public void pinnedLocalAvcAppearsOnScreenAndAdvances() throws Exception {
        Instrumentation test = InstrumentationRegistry.getInstrumentation();
        Context target = test.getTargetContext();
        ConnectivityManager network = (ConnectivityManager) target.getSystemService(Context.CONNECTIVITY_SERVICE);
        assertNotNull("Unable to verify offline emulator", network);
        assertNull("Visible fixture requires offline emulator", network.getActiveNetwork());

        File fixture = File.createTempFile("visible-local-avc-", ".mp4", target.getCacheDir());
        MobileActivity[] host = new MobileActivity[1];
        FrameLayout[] overlay = new FrameLayout[1];
        SurfaceView[] surface = new SurfaceView[1];
        SimpleExoPlayer[] player = new SimpleExoPlayer[1];
        CountDownLatch firstFrame = new CountDownLatch(1);
        AtomicReference<String> errorType = new AtomicReference<>();
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            try (InputStream in = test.getContext().getAssets().open("mobtube_offline_avc.mp4");
                 FileOutputStream out = new FileOutputStream(fixture)) {
                byte[] bytes = new byte[8192];
                for (int n; (n = in.read(bytes)) != -1;) {
                    out.write(bytes, 0, n);
                    digest.update(bytes, 0, n);
                }
            }
            StringBuilder hex = new StringBuilder(64);
            for (byte value : digest.digest()) {
                hex.append(Character.forDigit((value & 0xf0) >>> 4, 16));
                hex.append(Character.forDigit(value & 0x0f, 16));
            }
            assertEquals("Wrong local AVC fixture bytes", FIXTURE_SHA, hex.toString());

            // Host is the existing target-process Activity. Only instrumentation attaches this
            // isolated test surface. No extra manifest Activity, media ID, URL or production route.
            host[0] = (MobileActivity) test.startActivitySync(new Intent(target, MobileActivity.class)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            test.runOnMainSync(() -> {
                overlay[0] = new FrameLayout(host[0]);
                overlay[0].setBackgroundColor(Color.BLACK);
                surface[0] = new SurfaceView(host[0]);
                surface[0].setZOrderOnTop(true);
                float density = host[0].getResources().getDisplayMetrics().density;
                int width = Math.round(224 * density);
                overlay[0].addView(surface[0], new FrameLayout.LayoutParams(
                        width, width * 9 / 16, Gravity.CENTER));
                host[0].addContentView(overlay[0], new ViewGroup.LayoutParams(-1, -1));
            });
            assertNotNull("Test SurfaceView did not become visible", awaitBounds(test, host[0], surface[0]));

            test.runOnMainSync(() -> {
                player[0] = new ExoPlayerInitializer(target).createPlayer(
                        target, new CustomOverridesRenderersFactory(target),
                        new RestoreTrackSelector(new AdaptiveTrackSelection.Factory()));
                player[0].addVideoListener(new VideoListener() {
                    @Override public void onRenderedFirstFrame() { firstFrame.countDown(); }
                });
                player[0].addListener(new Player.EventListener() {
                    @Override public void onPlayerError(ExoPlaybackException error) {
                        errorType.set("ExoPlayer error type " + error.type);
                        firstFrame.countDown();
                    }
                });
                player[0].setVideoSurfaceView(surface[0]);
                player[0].setPlayWhenReady(true);
                player[0].prepare(new ProgressiveMediaSource.Factory(FileDataSource::new)
                        .createMediaSource(Uri.fromFile(fixture)));
            });
            assertTrue("No visible-surface first frame or error within 15s", firstFrame.await(15, TimeUnit.SECONDS));
            assertNull("Visible fixture playback error", errorType.get());
            long start = position(test, player[0]);
            long deadline = SystemClock.elapsedRealtime() + 4500;
            long end;
            do {
                Thread.sleep(100);
                assertNull("Visible fixture playback errored", errorType.get());
                end = position(test, player[0]);
            } while (end - start < 500 && SystemClock.elapsedRealtime() < deadline);
            assertTrue("Visible local playback failed to advance", end - start >= 500);

            // Verify the compositor, not just a callback, pixel copy of an offscreen surface,
            // or a nonblack pixel from a control. The original fixture has a navy field with
            // a white rectangle in its exact centre. No screenshot is persisted or uploaded.
            Rect area = awaitBounds(test, host[0], surface[0]);
            assertNotNull("Test surface no longer visible after advancing", area);
            Bitmap screen = test.getUiAutomation().takeScreenshot();
            assertNotNull("Unable to capture the disposable emulator composition", screen);
            try {
                assertTrue("Surface outside emulator screenshot",
                        area.left >= 0 && area.top >= 0 && area.right <= screen.getWidth()
                                && area.bottom <= screen.getHeight());
                assertFixturePattern(screen, area);
            } finally {
                screen.recycle();
            }
            assertNull("Network appeared during visible fixture test", network.getActiveNetwork());
        } finally {
            try {
                test.runOnMainSync(() -> {
                    try {
                        if (player[0] != null) player[0].release();
                    } finally {
                        if (overlay[0] != null && overlay[0].getParent() instanceof ViewGroup)
                            ((ViewGroup) overlay[0].getParent()).removeView(overlay[0]);
                        if (host[0] != null) host[0].finish();
                    }
                });
            } finally {
                fixture.delete();
            }
        }
    }

    private static Rect awaitBounds(Instrumentation test, MobileActivity host, SurfaceView view)
            throws InterruptedException {
        long deadline = SystemClock.elapsedRealtime() + 4000;
        AtomicReference<Rect> screenArea = new AtomicReference<>();
        do {
            test.runOnMainSync(() -> {
                if (!host.hasWindowFocus() || !view.isShown() || !view.getHolder().getSurface().isValid()) return;
                Rect local = new Rect();
                if (!view.getLocalVisibleRect(local) || local.left != 0 || local.top != 0
                        || local.width() != view.getWidth() || local.height() != view.getHeight()) return;
                int[] location = new int[2];
                view.getLocationOnScreen(location);
                screenArea.set(new Rect(location[0], location[1],
                        location[0] + view.getWidth(), location[1] + view.getHeight()));
            });
            if (screenArea.get() != null) return screenArea.get();
            Thread.sleep(100);
        } while (SystemClock.elapsedRealtime() < deadline);
        return null;
    }

    private static long position(Instrumentation test, SimpleExoPlayer player) {
        AtomicLong value = new AtomicLong();
        test.runOnMainSync(() -> value.set(player.getCurrentPosition()));
        return value.get();
    }

    private static void assertFixturePattern(Bitmap image, Rect area) {
        for (int x : new int[] {30, 50, 70}) {
            for (int y : new int[] {33, 50, 66}) {
                int pixel = image.getPixel(area.left + area.width() * x / 100,
                        area.top + area.height() * y / 100);
                assertTrue("Missing white centre pixels of the local fixture",
                        Color.red(pixel) > 180 && Color.green(pixel) > 180 && Color.blue(pixel) > 180);
            }
            for (int y : new int[] {12, 88}) {
                int pixel = image.getPixel(area.left + area.width() * x / 100,
                        area.top + area.height() * y / 100);
                assertTrue("Missing navy border pixels of the local fixture",
                        Color.red(pixel) < 65 && Color.green(pixel) < 65 && Color.blue(pixel) > 75);
            }
        }
    }
}
