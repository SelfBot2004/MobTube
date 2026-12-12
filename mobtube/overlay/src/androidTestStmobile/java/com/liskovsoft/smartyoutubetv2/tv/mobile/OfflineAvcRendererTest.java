package com.liskovsoft.smartyoutubetv2.tv.mobile;

import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import android.app.Instrumentation;
import android.content.Context;
import android.net.Uri;
import android.os.SystemClock;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.google.android.exoplayer2.ExoPlaybackException;
import com.google.android.exoplayer2.Player;
import com.google.android.exoplayer2.SimpleExoPlayer;
import com.google.android.exoplayer2.source.ProgressiveMediaSource;
import com.google.android.exoplayer2.trackselection.AdaptiveTrackSelection;
import com.google.android.exoplayer2.upstream.FileDataSource;
import com.google.android.exoplayer2.video.DummySurface;
import com.google.android.exoplayer2.video.VideoListener;
import com.liskovsoft.smartyoutubetv2.common.exoplayer.other.ExoPlayerInitializer;
import com.liskovsoft.smartyoutubetv2.common.exoplayer.versions.renderer.CustomOverridesRenderersFactory;
import com.liskovsoft.smartyoutubetv2.common.exoplayer.versions.selector.RestoreTrackSelector;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;

@RunWith(AndroidJUnit4.class)
public class OfflineAvcRendererTest {
    @Test public void localAvcProducesFirstFrameAndAdvances() throws Exception {
        Instrumentation test = InstrumentationRegistry.getInstrumentation();
        Context target = test.getTargetContext();
        File fixture = File.createTempFile("local-avc-", ".mp4", target.getCacheDir());
        SimpleExoPlayer[] player = new SimpleExoPlayer[1];
        DummySurface[] surface = new DummySurface[1];
        CountDownLatch frameOrError = new CountDownLatch(1);
        AtomicReference<String> errorType = new AtomicReference<>();
        try {
            try (InputStream in = test.getContext().getAssets().open("mobtube_offline_avc.mp4");
                 FileOutputStream out = new FileOutputStream(fixture)) {
                byte[] bytes = new byte[8192];
                int n;
                while ((n = in.read(bytes)) > 0) out.write(bytes, 0, n);
            }
            test.runOnMainSync(() -> {
                surface[0] = DummySurface.newInstanceV17(target, false);
                player[0] = new ExoPlayerInitializer(target).createPlayer(
                    target, new CustomOverridesRenderersFactory(target),
                    new RestoreTrackSelector(new AdaptiveTrackSelection.Factory()));
                player[0].addVideoListener(new VideoListener() {
                    @Override public void onRenderedFirstFrame() { frameOrError.countDown(); }
                });
                player[0].addListener(new Player.EventListener() {
                    @Override public void onPlayerError(ExoPlaybackException error) {
                        errorType.set("ExoPlayer error type " + error.type);
                        frameOrError.countDown();
                    }
                });
                player[0].setVideoSurface(surface[0]);
                player[0].setPlayWhenReady(true);
                player[0].prepare(new ProgressiveMediaSource.Factory(FileDataSource::new)
                    .createMediaSource(Uri.fromFile(fixture)));
            });
            assertTrue("No local AVC frame or error within 15s", frameOrError.await(15, TimeUnit.SECONDS));
            assertNull("Local AVC failed before the first frame", errorType.get());
            long initial = position(test, player[0]), deadline = SystemClock.elapsedRealtime() + 4000;
            do {
                Thread.sleep(100);
                assertNull("Local AVC failed after the first frame", errorType.get());
                if (position(test, player[0]) >= initial + 500) return;
            } while (SystemClock.elapsedRealtime() < deadline);
            throw new AssertionError("Local AVC position failed to advance 500 ms");
        } finally {
            test.runOnMainSync(() -> {
                try { if (player[0] != null) player[0].release(); }
                finally { if (surface[0] != null) surface[0].release(); }
            });
            fixture.delete();
        }
    }

    private static long position(Instrumentation test, SimpleExoPlayer player) {
        AtomicLong value = new AtomicLong();
        test.runOnMainSync(() -> value.set(player.getCurrentPosition()));
        return value.get();
    }
}
