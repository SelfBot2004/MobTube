package com.selfbot2004.modtube.home;

import android.app.Activity;
import android.content.SharedPreferences;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public final class HomeActivity extends Activity {
    private static final int BG = Color.rgb(19, 18, 24);
    private static final int SURFACE = Color.rgb(43, 41, 53);
    private static final int TEXT = Color.rgb(253, 248, 249);
    private static final int MUTED = Color.rgb(200, 191, 203);
    private static final int ACCENT = Color.rgb(255, 145, 127);
    private static final String PIN = "demo_saved";
    private enum Screen { HOME, SAVED, DEMO, CONFIRM_REMOVE }
    private SharedPreferences prefs;
    private Screen screen = Screen.HOME;
    private Screen demoOrigin = Screen.HOME;
    private boolean saved;
    private boolean savedFromDemo;
    private int lastFocus;
    private LinearLayout body;
    private Button initial;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("home_preview", MODE_PRIVATE);
        try { saved = prefs.getBoolean(PIN, false); }
        catch (ClassCastException badData) { saved = false; }
        if (state != null) {
            screen = Screen.values()[state.getInt("screen")];
            demoOrigin = Screen.values()[state.getInt("demoOrigin")];
            lastFocus = state.getInt("focus");
            savedFromDemo = state.getBoolean("savedFromDemo");
        }
        if (screen == Screen.CONFIRM_REMOVE && !saved) screen = Screen.DEMO;
        show(lastFocus);
    }

    @Override public void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        state.putInt("screen", screen.ordinal());
        state.putInt("demoOrigin", demoOrigin.ordinal());
        state.putBoolean("savedFromDemo", savedFromDemo);
        state.putInt("focus", getCurrentFocus() == null ? 0 : getCurrentFocus().getId());
    }

    private void show(int focusId) {
        ScrollView viewport = new ScrollView(this);
        viewport.setFillViewport(true);
        viewport.setBackgroundColor(BG);
        viewport.setClipToPadding(false);
        body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        float width = getResources().getDisplayMetrics().widthPixels;
        float height = getResources().getDisplayMetrics().heightPixels;
        int side = Math.max(dp(24), Math.round(width * .05f));
        int edge = Math.max(dp(20), Math.round(height * .05f));
        body.setPadding(side, edge, side, edge);
        viewport.addView(body);
        setContentView(viewport);
        initial = null;

        text("ModTube Home TV", 18, ACCENT, true);
        switch (screen) {
            case HOME:
                text("Home", 32, TEXT, true);
                text("Offline preview • no live videos", 19, MUTED, false);
                control(101, "Open demo item", () -> openDemo(Screen.HOME));
                control(102, "Saved", () -> openSaved(false));
                break;
            case SAVED:
                text("Saved library", 32, TEXT, true);
                if (saved) {
                    text("Saved on this TV preview only.", 19, MUTED, false);
                    control(201, "Open saved demo item", () -> openDemo(Screen.SAVED));
                } else {
                    text("Nothing saved yet. Open the offline demo to try saving it.", 19, MUTED, false);
                    control(203, "Open demo to save", () -> openDemo(Screen.SAVED));
                }
                control(202, savedFromDemo ? "Back to demo" : "Return to Home", this::returnFromSaved);
                break;
            case DEMO:
                text("Offline demo item", 32, TEXT, true);
                text("This sample checks remote navigation and the local library. It does not play video.", 19, MUTED, false);
                control(301, saved ? "Remove demo from Saved" : "Save demo", this::editSaved);
                if (saved && demoOrigin == Screen.HOME) {
                    control(303, "View Saved library", () -> openSaved(true));
                }
                control(302, "Back", this::returnFromDemo);
                break;
            case CONFIRM_REMOVE:
                text("Remove saved demo?", 32, TEXT, true);
                text("This removes the demo from Saved on this TV. It can be added again from Home.", 19, MUTED, false);
                control(401, "Keep saved", this::keepSaved);
                control(402, "Remove demo", () -> persistSaved(false));
                break;
        }
        View requested = focusId == 0 ? null : body.findViewById(focusId);
        (requested == null ? initial : requested).requestFocus();
    }

    private void openSaved(boolean fromDemo) {
        savedFromDemo = fromDemo;
        screen = Screen.SAVED;
        show(0);
    }

    private void returnFromSaved() {
        if (savedFromDemo) {
            savedFromDemo = false;
            demoOrigin = Screen.HOME;
            screen = Screen.DEMO;
            show(saved ? 303 : 301);
        } else {
            screen = Screen.HOME;
            show(102);
        }
    }

    private void openDemo(Screen origin) {
        demoOrigin = origin;
        screen = Screen.DEMO;
        show(0);
    }

    private void editSaved() {
        if (!saved) {
            persistSaved(true);
        } else {
            screen = Screen.CONFIRM_REMOVE;
            show(401);
        }
    }

    private void keepSaved() {
        screen = Screen.DEMO;
        show(301);
    }

    private void persistSaved(boolean desired) {
        if (!prefs.edit().putBoolean(PIN, desired).commit()) {
            android.widget.Toast.makeText(this, "Could not save the change on this device.",
                    android.widget.Toast.LENGTH_LONG).show();
            return;
        }
        saved = desired;
        if (desired && demoOrigin == Screen.SAVED) {
            // The empty-library shortcut was opened to save; return to the updated list.
            openSaved(false);
            return;
        }
        screen = Screen.DEMO;
        // A second OK after saving should open the library, not start removing the item.
        show(desired ? 303 : 301);
    }

    private void returnFromDemo() {
        screen = demoOrigin;
        show(demoOrigin == Screen.HOME ? 101 : saved ? 201 : 203);
    }

    @Override public void onBackPressed() {
        if (screen == Screen.CONFIRM_REMOVE) keepSaved();
        else if (screen == Screen.DEMO) returnFromDemo();
        else if (screen == Screen.SAVED) returnFromSaved();
        else super.onBackPressed();
    }

    private void text(String value, int sp, int color, boolean bold) {
        TextView label = new TextView(this);
        label.setText(value);
        label.setTextColor(color);
        label.setTextSize(sp);
        if (bold) label.setTypeface(null, Typeface.BOLD);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = dp(10);
        body.addView(label, lp);
    }

    private void control(int id, String value, Runnable action) {
        Button button = new Button(this);
        button.setId(id);
        button.setAllCaps(false);
        button.setText(value);
        button.setTextSize(21);
        button.setFocusable(true);
        button.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        button.setMinHeight(dp(56));
        button.setPadding(dp(18), dp(7), dp(18), dp(7));
        button.setOnClickListener(v -> action.run());
        StateListDrawable bg = new StateListDrawable();
        int[] focused = {android.R.attr.state_focused};
        bg.addState(focused, outline(ACCENT, ACCENT));
        bg.addState(new int[0], outline(SURFACE, SURFACE));
        button.setBackground(bg);
        button.setTextColor(new ColorStateList(new int[][] {focused, new int[0]}, new int[] {BG, TEXT}));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = dp(10);
        body.addView(button, lp);
        if (initial == null) initial = button;
    }

    private GradientDrawable outline(int fill, int edge) {
        GradientDrawable background = new GradientDrawable();
        background.setColor(fill);
        background.setCornerRadius(dp(10));
        background.setStroke(dp(2), edge);
        return background;
    }

    private int dp(float n) { return Math.round(n * getResources().getDisplayMetrics().density); }
}
