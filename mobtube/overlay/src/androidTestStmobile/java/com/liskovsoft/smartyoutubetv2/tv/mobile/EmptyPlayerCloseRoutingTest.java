package com.liskovsoft.smartyoutubetv2.tv.mobile;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertTrue;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.res.Configuration;
import android.content.Context;
import android.content.Intent;
import android.net.ConnectivityManager;
import android.os.SystemClock;
import android.graphics.Rect;
import android.view.Display;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.WindowInsets;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;

import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import androidx.test.runner.lifecycle.ActivityLifecycleMonitorRegistry;
import androidx.test.runner.lifecycle.Stage;

import com.liskovsoft.smartyoutubetv2.tv.ui.playback.PlaybackActivity;

import org.junit.Test;
import org.junit.runner.RunWith;

import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

@RunWith(AndroidJUnit4.class)
public final class EmptyPlayerCloseRoutingTest {
    private static final String DRAFT = "Offline close routing probe";
    private final Instrumentation test = InstrumentationRegistry.getInstrumentation();

    @Test public void closeReturnsToSameMobileActivity() throws Exception {
        closeCase(false);
    }

    @Test public void tappingVisibleCloseReturnsToSameMobileActivity() throws Exception {
        closeCase(true);
    }

    private void closeCase(boolean tap) throws Exception {
        Context target = test.getTargetContext();
        ConnectivityManager connection = (ConnectivityManager) target.getSystemService(Context.CONNECTIVITY_SERVICE);
        assertNotNull("Cannot verify that this emulator is offline", connection);
        assertNull("Test requires a disconnected emulator", connection.getActiveNetwork());

        boolean landscape = tap && "landscape".equals(
                InstrumentationRegistry.getArguments().getString("mobtube_close_orientation"));
        int orientation = landscape ? Configuration.ORIENTATION_LANDSCAPE : Configuration.ORIENTATION_PORTRAIT;
        MobileActivity mobile = (MobileActivity) test.startActivitySync(
                new Intent(target, MobileActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        if (landscape) {
            awaitResumed(MobileActivity.class);
            // Match the launcher smoke probe: apply the rotation after the phone UI resumes.
            // The host saved the rotation before starting this final offline emulator case.
            try (java.io.InputStream output = new android.os.ParcelFileDescriptor.AutoCloseInputStream(
                    test.getUiAutomation().executeShellCommand("wm user-rotation lock 1"))) {
                while (output.read() != -1) {
                    // Drain the command output before checking actual rotation.
                }
            }
        }
        if (tap) {
            // MobileActivity does not consume orientation changes, so it can be recreated
            // while the rotation settles. Hold onto the settled instance before writing DRAFT.
            mobile = awaitOrientation(MobileActivity.class, orientation);
        } else {
            assertSame("Expected original phone Activity resumed", mobile, awaitResumed(MobileActivity.class));
        }
        final MobileActivity originalPhone = mobile;
        AtomicReference<EditText> field = new AtomicReference<>();
        test.runOnMainSync(() -> field.set(findSearch(originalPhone.getWindow().getDecorView())));
        assertNotNull("Phone search field missing", field.get());
        test.runOnMainSync(() -> {
            field.get().setText(DRAFT); // No Submit, media ID, media URL or player source.
            originalPhone.startActivity(new Intent(originalPhone, PlaybackActivity.class));
        });
        PlaybackActivity player = awaitResumed(PlaybackActivity.class);
        assertNull("Network appeared before explicit Close", connection.getActiveNetwork());
        if (tap) {
            player = awaitOrientation(PlaybackActivity.class, orientation);
            awaitVisibleSystemBars(player);
            tapVisibleClose(player);
        }
        final PlaybackActivity openedPlayer = player;
        if (!tap) test.runOnMainSync(openedPlayer::finishReally); // Preserve the distinct internal route proof.
        assertSame("Close must return to original phone Activity", originalPhone, awaitResumed(MobileActivity.class));

        AtomicReference<String> draft = new AtomicReference<>();
        test.runOnMainSync(() -> {
            EditText search = findSearch(originalPhone.getWindow().getDecorView());
            if (search != null) draft.set(search.getText().toString());
        });
        assertEquals("Phone draft missing after Close", DRAFT, draft.get());

        long deadline = SystemClock.elapsedRealtime() + 5000;
        AtomicBoolean destroyed = new AtomicBoolean();
        while (SystemClock.elapsedRealtime() < deadline) {
            test.runOnMainSync(() -> destroyed.set(openedPlayer.isDestroyed()));
            if (destroyed.get()) break;
            Thread.sleep(100);
        }
        assertTrue("Empty player still exists after Close", destroyed.get());
        assertNull("Network appeared during explicit Close test", connection.getActiveNetwork());
        // Shell runner force-stops the test app before restoring network.
    }

    private <T extends Activity> T awaitOrientation(Class<T> type, int required) throws InterruptedException {
        long deadline = SystemClock.elapsedRealtime() + 5000;
        AtomicReference<T> settled = new AtomicReference<>();
        while (SystemClock.elapsedRealtime() < deadline) {
            test.runOnMainSync(() -> {
                for (Activity activity : ActivityLifecycleMonitorRegistry.getInstance().getActivitiesInStage(Stage.RESUMED)) {
                    if (!type.isInstance(activity) || activity.isDestroyed()) continue;
                    View decor = activity.getWindow().getDecorView();
                    int width = decor.getWidth(), height = decor.getHeight();
                    boolean boundsMatch = width > 0 && height > 0 && (required == Configuration.ORIENTATION_LANDSCAPE
                            ? width > height : height > width);
                    Display display = decor.getDisplay();
                    boolean displayMatches = required != Configuration.ORIENTATION_LANDSCAPE
                            || (display != null && display.getRotation() == android.view.Surface.ROTATION_90);
                    if (boundsMatch && displayMatches
                            && activity.getResources().getConfiguration().orientation == required) {
                        settled.set(type.cast(activity));
                    }
                }
            });
            if (settled.get() != null) return settled.get();
            Thread.sleep(100);
        }
        AtomicReference<String> snapshot = new AtomicReference<>("unavailable");
        test.runOnMainSync(() -> {
            for (Activity activity : ActivityLifecycleMonitorRegistry.getInstance().getActivitiesInStage(Stage.RESUMED)) {
                if (!type.isInstance(activity) || activity.isDestroyed()) continue;
                View decor = activity.getWindow().getDecorView();
                Display display = decor.getDisplay();
                snapshot.set("configuration=" + activity.getResources().getConfiguration().orientation
                        + ", width=" + decor.getWidth() + ", height=" + decor.getHeight()
                        + ", rotation=" + (display == null ? -1 : display.getRotation())
                        + ", requested=" + activity.getRequestedOrientation());
            }
        });
        throw new AssertionError("Orientation timeout: " + type.getSimpleName() + ", required="
                + required + ", " + snapshot.get());
    }

    private void awaitVisibleSystemBars(PlaybackActivity player) throws InterruptedException {
        // This emulator probe runs on Android 11+; assert visibility, not just the dimensions
        // of the insets (immersive mode can retain their dimensions while hiding the bars).
        assertTrue("System bar visibility probe requires API 30", android.os.Build.VERSION.SDK_INT >= 30);
        long deadline = SystemClock.elapsedRealtime() + 3500;
        AtomicBoolean visible = new AtomicBoolean();
        while (SystemClock.elapsedRealtime() < deadline) {
            test.runOnMainSync(() -> {
                WindowInsets insets = player.getWindow().getDecorView().getRootWindowInsets();
                visible.set(insets != null && insets.isVisible(WindowInsets.Type.statusBars())
                        && insets.isVisible(WindowInsets.Type.navigationBars()));
            });
            if (visible.get()) return;
            Thread.sleep(100);
        }
        throw new AssertionError("Player status or navigation bar not visible");
    }

    private void tapVisibleClose(PlaybackActivity player) throws Exception {
        long deadline = SystemClock.elapsedRealtime() + 5000;
        Rect touchTarget = null;
        while (SystemClock.elapsedRealtime() < deadline) {
            AccessibilityNodeInfo root = test.getUiAutomation().getRootInActiveWindow();
            if (root != null) {
                int matches = 0;
                for (AccessibilityNodeInfo node : root.findAccessibilityNodeInfosByText("Close player")) {
                    if (player.getPackageName().contentEquals(node.getPackageName())
                            && "android.widget.Button".contentEquals(node.getClassName())
                            && "Close player".contentEquals(node.getText()) && node.isVisibleToUser()
                            && node.isEnabled() && node.isClickable()) {
                        touchTarget = new Rect();
                        node.getBoundsInScreen(touchTarget);
                        matches++;
                    }
                }
                if (matches == 1) break;
                touchTarget = null;
            }
            Thread.sleep(100);
        }
        assertNotNull("No unique enabled Close player button in the focused app", touchTarget);
        int min = (int) Math.ceil(48 * player.getResources().getDisplayMetrics().density);
        assertTrue("Close player target smaller than 48dp", touchTarget.width() >= min && touchTarget.height() >= min);
        Rect safe = new Rect();
        test.runOnMainSync(() -> {
            View decor = player.getWindow().getDecorView();
            int[] origin = new int[2];
            decor.getLocationOnScreen(origin);
            safe.set(origin[0], origin[1], origin[0] + decor.getWidth(), origin[1] + decor.getHeight());
            WindowInsets insets = decor.getRootWindowInsets();
            if (insets != null) {
                int l = insets.getSystemWindowInsetLeft(), t = insets.getSystemWindowInsetTop();
                int r = insets.getSystemWindowInsetRight(), b = insets.getSystemWindowInsetBottom();
                if (android.os.Build.VERSION.SDK_INT >= 28 && insets.getDisplayCutout() != null) {
                    android.view.DisplayCutout cutout = insets.getDisplayCutout();
                    l = Math.max(l, cutout.getSafeInsetLeft());
                    t = Math.max(t, cutout.getSafeInsetTop());
                    r = Math.max(r, cutout.getSafeInsetRight());
                    b = Math.max(b, cutout.getSafeInsetBottom());
                }
                safe.set(safe.left + l, safe.top + t, safe.right - r, safe.bottom - b);
            }
        });
        assertTrue("Close player target overlaps system bars or the cutout", safe.contains(touchTarget));
        long stamp = SystemClock.uptimeMillis();
        for (int action : new int[] {MotionEvent.ACTION_DOWN, MotionEvent.ACTION_UP}) {
            MotionEvent event = MotionEvent.obtain(stamp, SystemClock.uptimeMillis(), action,
                    touchTarget.centerX(), touchTarget.centerY(), 0);
            try {
                event.setSource(InputDevice.SOURCE_TOUCHSCREEN);
                assertTrue("Close player touch could not be injected", test.getUiAutomation().injectInputEvent(event, true));
            } finally {
                event.recycle();
            }
        }
    }

    private <T extends Activity> T awaitResumed(Class<T> type) throws InterruptedException {
        AtomicReference<T> resumed = new AtomicReference<>();
        long deadline = SystemClock.elapsedRealtime() + 8000;
        while (SystemClock.elapsedRealtime() < deadline) {
            test.runOnMainSync(() -> {
                for (Activity activity : ActivityLifecycleMonitorRegistry.getInstance().getActivitiesInStage(Stage.RESUMED)) {
                    if (type.isInstance(activity)) resumed.set(type.cast(activity));
                }
            });
            if (resumed.get() != null) return resumed.get();
            Thread.sleep(100);
        }
        throw new AssertionError("Expected resumed " + type.getSimpleName());
    }

    private static EditText findSearch(View view) {
        CharSequence description = view.getContentDescription();
        if (view instanceof EditText && description != null && "Search videos".contentEquals(description)) {
            return (EditText) view;
        }
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                EditText search = findSearch(group.getChildAt(i));
                if (search != null) return search;
            }
        }
        return null;
    }
}
