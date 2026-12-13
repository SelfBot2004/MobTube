package com.liskovsoft.smartyoutubetv2.tv.mobile;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertTrue;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.net.ConnectivityManager;
import android.os.SystemClock;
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
        Context target = test.getTargetContext();
        ConnectivityManager connection = (ConnectivityManager) target.getSystemService(Context.CONNECTIVITY_SERVICE);
        assertNotNull("Cannot verify that this emulator is offline", connection);
        assertNull("Test requires a disconnected emulator", connection.getActiveNetwork());

        MobileActivity mobile = (MobileActivity) test.startActivitySync(
                new Intent(target, MobileActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        assertSame("Expected original phone Activity resumed", mobile, awaitResumed(MobileActivity.class));
        AtomicReference<EditText> field = new AtomicReference<>();
        test.runOnMainSync(() -> field.set(findSearch(mobile.getWindow().getDecorView())));
        assertNotNull("Phone search field missing", field.get());
        test.runOnMainSync(() -> {
            field.get().setText(DRAFT); // No Submit, media ID, media URL or player source.
            mobile.startActivity(new Intent(mobile, PlaybackActivity.class));
        });
        PlaybackActivity player = awaitResumed(PlaybackActivity.class);
        assertNull("Network appeared before explicit Close", connection.getActiveNetwork());
        test.runOnMainSync(player::finishReally); // Exactly one explicit, existing Close path.
        assertSame("Close must return to original phone Activity", mobile, awaitResumed(MobileActivity.class));

        AtomicReference<String> draft = new AtomicReference<>();
        test.runOnMainSync(() -> {
            EditText search = findSearch(mobile.getWindow().getDecorView());
            if (search != null) draft.set(search.getText().toString());
        });
        assertEquals("Phone draft missing after Close", DRAFT, draft.get());

        long deadline = SystemClock.elapsedRealtime() + 5000;
        AtomicBoolean destroyed = new AtomicBoolean();
        while (SystemClock.elapsedRealtime() < deadline) {
            test.runOnMainSync(() -> destroyed.set(player.isDestroyed()));
            if (destroyed.get()) break;
            Thread.sleep(100);
        }
        assertTrue("Empty player still exists after Close", destroyed.get());
        assertNull("Network appeared during explicit Close test", connection.getActiveNetwork());
        // Shell runner force-stops the test app before restoring network.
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
