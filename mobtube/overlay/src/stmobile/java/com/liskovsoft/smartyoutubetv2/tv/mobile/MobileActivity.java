package com.liskovsoft.smartyoutubetv2.tv.mobile;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.InputType;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import com.bumptech.glide.Glide;
import com.liskovsoft.mediaserviceinterfaces.ContentService;
import com.liskovsoft.mediaserviceinterfaces.data.MediaGroup;
import com.liskovsoft.mediaserviceinterfaces.data.MediaItem;
import com.liskovsoft.smartyoutubetv2.common.app.models.data.Video;
import com.liskovsoft.smartyoutubetv2.common.app.presenters.PlaybackPresenter;
import com.liskovsoft.youtubeapi.service.YouTubeServiceManager;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.concurrent.TimeUnit;
import io.reactivex.Observable;
import io.reactivex.android.schedulers.AndroidSchedulers;
import io.reactivex.disposables.Disposable;

public final class MobileActivity extends Activity {
    private static final int BG = 0xFF101119, SURFACE = 0xFF1B1E2B, SUBTLE = 0xFFADB4C6;
    private static final int INK = 0xFFF4F2F6, ACCENT = 0xFFFF827C, ACTIVE = 0xFF39272F;
    private enum Page { HOME, SEARCH, SAVED, RECENT }
    private Page page = Page.HOME;
    private String query = "";
    private EditText search;
    private LinearLayout shell, nav, feed;
    private TextView title, caption;
    private ScrollView scroll;
    private ProgressBar busy;
    private Disposable request;
    private SharedPreferences library;
    private int restoreY;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        // Android's default decor fitting keeps content out of status bars, cutouts and bottom nav.
        getWindow().getDecorView().setSystemUiVisibility(0);
        library = getSharedPreferences("mobtube_library_v1", MODE_PRIVATE);
        if (state != null) {
            page = Page.valueOf(state.getString("page", "HOME"));
            query = state.getString("query", "");
            restoreY = state.getInt("scroll");
        }
        buildUi();
        load(false);
        if (state == null) acceptShare(getIntent());
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        acceptShare(intent);
    }

    private void acceptShare(Intent intent) {
        if (intent == null || !Intent.ACTION_SEND.equals(intent.getAction())) return;
        String id = WatchLink.findId(intent.getStringExtra(Intent.EXTRA_TEXT));
        if (id != null) play(Video.from(id));
        else Toast.makeText(this, "Share a YouTube video link.", Toast.LENGTH_SHORT).show();
    }

    private void buildUi() {
        boolean wide = getResources().getConfiguration().orientation == Configuration.ORIENTATION_LANDSCAPE;
        shell = col();
        shell.setBackgroundColor(BG);
        shell.setFocusableInTouchMode(true);
        setContentView(shell);
        LinearLayout header = row();
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setPadding(dp(16), dp(6), dp(16), dp(6));
        ImageView brand = new ImageView(this);
        brand.setImageResource(com.liskovsoft.smartyoutubetv2.tv.R.drawable.mobtube_mark);
        header.addView(brand, new LinearLayout.LayoutParams(dp(30), dp(30)));
        TextView wordmark = label("MobTube", 24, INK, true);
        wordmark.setPadding(dp(8), 0, dp(12), 0);
        header.addView(wordmark);
        if (wide) header.addView(searchBox(), new LinearLayout.LayoutParams(0, dp(54), 1f));
        else {
            TextView spacer = label("  MOBILE", 11, SUBTLE, true);
            spacer.setLetterSpacing(.18f); header.addView(spacer);
        }
        shell.addView(header, new LinearLayout.LayoutParams(-1, dp(64)));
        if (!wide) {
            LinearLayout box = searchBox();
            LinearLayout.LayoutParams searchLp = new LinearLayout.LayoutParams(-1, dp(56));
            searchLp.setMargins(dp(16), 0, dp(16), dp(8));
            shell.addView(box, searchLp);
        }

        LinearLayout content = wide ? row() : col();
        shell.addView(content, new LinearLayout.LayoutParams(-1, 0, 1f));
        nav = wide ? col() : row();
        nav.setBackgroundColor(BG);
        nav.setPadding(dp(8), dp(4), dp(8), dp(4));
        if (wide) content.addView(nav, new LinearLayout.LayoutParams(dp(132), -1));

        scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setClipToPadding(false);
        LinearLayout surface = col();
        surface.setPadding(dp(16), dp(10), dp(16), dp(14));
        scroll.addView(surface, new ScrollView.LayoutParams(-1, -2));
        title = label("", 24, INK, true); surface.addView(title);
        caption = label("", 13, SUBTLE, false);
        caption.setPadding(0, dp(3), 0, dp(12)); surface.addView(caption);
        busy = new ProgressBar(this);
        LinearLayout.LayoutParams progressLp = new LinearLayout.LayoutParams(dp(32), dp(32));
        progressLp.gravity = Gravity.CENTER_HORIZONTAL;
        surface.addView(busy, progressLp);
        feed = col(); surface.addView(feed);
        if (wide) content.addView(scroll, new LinearLayout.LayoutParams(0, -1, 1f));
        else {
            content.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1f));
            shell.addView(nav, new LinearLayout.LayoutParams(-1, dp(60)));
        }
        shell.requestFocus();
    }

    private LinearLayout searchBox() {
        LinearLayout line = row();
        line.setGravity(Gravity.CENTER_VERTICAL);
        line.setPadding(dp(10), 0, dp(4), 0);
        line.setBackground(round(SURFACE, 16));
        search = new EditText(this);
        search.setSingleLine(true);
        search.setTextColor(INK);
        search.setHintTextColor(SUBTLE);
        search.setTextSize(16);
        search.setPadding(dp(2), 0, dp(6), 0);
        search.setBackgroundColor(Color.TRANSPARENT);
        search.setHint("Search or paste a video link");
        search.setContentDescription("Search videos");
        search.setInputType(InputType.TYPE_CLASS_TEXT);
        search.setImeOptions(EditorInfo.IME_ACTION_SEARCH);
        search.setText(query);
        search.setOnEditorActionListener((v, action, e) -> {
            if (action != EditorInfo.IME_ACTION_SEARCH && (e == null || e.getKeyCode() != android.view.KeyEvent.KEYCODE_ENTER)) return false;
            if (e == null || e.getAction() == android.view.KeyEvent.ACTION_DOWN) go();
            return true;
        });
        line.addView(search, new LinearLayout.LayoutParams(0, -1, 1f));
        TextView send = button("Go", ACTIVE, ACCENT);
        send.setContentDescription("Submit search");
        send.setOnClickListener(v -> go());
        line.addView(send, new LinearLayout.LayoutParams(dp(56), dp(48)));
        return line;
    }

    private void go() {
        String text = search.getText().toString().trim();
        if (text.isEmpty()) { search.requestFocus(); return; }
        hideKeyboard();
        String id = WatchLink.findId(text);
        if (id != null) { play(Video.from(id)); return; }
        query = text;
        switchTo(Page.SEARCH);
    }

    private void hideKeyboard() {
        InputMethodManager ime = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (ime != null) ime.hideSoftInputFromWindow(search.getWindowToken(), 0);
        search.clearFocus();
    }

    private void switchTo(Page destination) {
        page = destination;
        restoreY = 0;
        scroll.scrollTo(0, 0);
        load(false);
    }

    private void navButtons() {
        nav.removeAllViews();
        boolean wide = nav.getOrientation() == LinearLayout.VERTICAL;
        for (Page item : new Page[]{Page.HOME, Page.SAVED, Page.RECENT}) {
            String name = item == Page.HOME ? "Home" : item == Page.SAVED ? "Saved" : "Recent";
            boolean selected = page == item;
            TextView button = button(name, selected ? ACTIVE : BG, selected ? ACCENT : SUBTLE);
            button.setSelected(selected);
            button.setOnClickListener(v -> { hideKeyboard(); if (page != item) switchTo(item); });
            LinearLayout.LayoutParams lp = wide ? new LinearLayout.LayoutParams(-1, dp(52))
                    : new LinearLayout.LayoutParams(0, -1, 1f);
            lp.setMargins(dp(3), dp(2), dp(3), dp(2));
            nav.addView(button, lp);
        }
    }

    private void load(boolean retry) {
        if (request != null) request.dispose();
        navButtons();
        feed.removeAllViews();
        busy.setVisibility(View.GONE);
        if (page == Page.SAVED || page == Page.RECENT) {
            boolean saved = page == Page.SAVED;
            title.setText(saved ? "Saved" : "Recently opened");
            caption.setText(saved ? "Long-press a video to save or remove it." : "Private to this install. Most recent first.");
            List<Video> list = local(saved ? "saved" : "recent");
            if (list.isEmpty()) showMessage(saved ? "Nothing saved yet" : "No videos opened yet", "Find something to watch from Home or Search.", false);
            else render(list);
            return;
        }
        boolean searching = page == Page.SEARCH;
        title.setText(searching ? "Search results" : "For you");
        caption.setText(searching ? query : "Discover something worth watching");
        busy.setVisibility(View.VISIBLE);
        Observable<List<MediaGroup>> jobs = Observable.defer(() -> {
            ContentService svc = YouTubeServiceManager.instance().getContentService();
            return searching ? svc.getSearchObserve(query) : svc.getHomeObserve();
        });
        if (!searching) jobs = jobs.onErrorResumeNext((Throwable ex) -> YouTubeServiceManager.instance().getContentService().getTrendingObserve());
        request = jobs.timeout(22, TimeUnit.SECONDS).observeOn(AndroidSchedulers.mainThread()).subscribe(groups -> {
            LinkedHashMap<String, Video> unique = new LinkedHashMap<>();
            for (MediaGroup group : groups) {
                if (group == null || group.getMediaItems() == null) continue;
                for (MediaItem item : group.getMediaItems()) {
                    if (item == null) continue;
                    Video video = Video.from(item);
                    if (WatchLink.validId(video.videoId)) unique.putIfAbsent(video.videoId, video);
                    if (unique.size() >= 70) break;
                }
                if (unique.size() >= 70) break;
            }
            busy.setVisibility(View.GONE);
            feed.removeAllViews();
            if (unique.isEmpty()) showMessage(searching ? "No matching videos" : "No recommendations loaded", searching ? "Try a different title or creator." : "Search for a video or try refreshing.", !searching);
            else render(new ArrayList<>(unique.values()));
        }, ex -> {
            busy.setVisibility(View.GONE);
            feed.removeAllViews();
            showMessage(searching ? "Search couldn’t load" : "Home couldn’t load", "Check your connection and try again.", true);
        }, () -> {
            if (busy.getVisibility() == View.VISIBLE) {
                busy.setVisibility(View.GONE);
                showMessage("No videos returned", "Try refreshing or searching for a video.", true);
            }
        });
    }

    private void showMessage(String heading, String detail, boolean retry) {
        LinearLayout panel = col();
        panel.setBackground(round(SURFACE, 16));
        panel.setPadding(dp(16), dp(16), dp(16), dp(16));
        panel.addView(label(heading, 18, INK, true));
        TextView body = label(detail, 14, SUBTLE, false);
        body.setPadding(0, dp(7), 0, dp(10)); panel.addView(body);
        if (retry) {
            TextView again = button("Try again", ACTIVE, ACCENT);
            again.setOnClickListener(v -> load(true));
            panel.addView(again, new LinearLayout.LayoutParams(dp(100), dp(48)));
        }
        feed.addView(panel, new LinearLayout.LayoutParams(-1, -2));
    }

    private void render(List<Video> videos) {
        boolean wide = nav.getOrientation() == LinearLayout.VERTICAL;
        if (wide) {
            for (int i = 0; i < videos.size(); i += 2) {
                LinearLayout pair = row();
                addCard(pair, videos.get(i), true);
                if (i + 1 < videos.size()) addCard(pair, videos.get(i + 1), true);
                else pair.addView(new View(this), new LinearLayout.LayoutParams(0, 1, 1f));
                feed.addView(pair, new LinearLayout.LayoutParams(-1, -2));
            }
        } else for (Video item : videos) addCard(feed, item, false);
        if (restoreY > 0) { final int y = restoreY; restoreY = 0; scroll.post(() -> scroll.scrollTo(0, y)); }
    }

    private void addCard(LinearLayout parent, Video video, boolean wide) {
        LinearLayout card = col();
        card.setBackground(round(SURFACE, 16));
        card.setClipToOutline(true);
        card.setFocusable(true);
        card.setClickable(true);
        card.setForeground(getDrawable(android.R.drawable.list_selector_background));
        LinearLayout.LayoutParams cardLp = new LinearLayout.LayoutParams(wide ? 0 : -1, -2, wide ? 1f : 0f);
        cardLp.setMargins(0, 0, wide ? dp(9) : 0, dp(12));
        parent.addView(card, cardLp);
        ImageView thumbnail = new ImageView(this) {
            @Override protected void onMeasure(int w, int h) {
                int width = MeasureSpec.getSize(w);
                super.onMeasure(w, MeasureSpec.makeMeasureSpec(width * 9 / 16, MeasureSpec.EXACTLY));
            }
        };
        thumbnail.setBackgroundColor(0xFF292C39);
        thumbnail.setScaleType(ImageView.ScaleType.CENTER_CROP);
        card.addView(thumbnail, new LinearLayout.LayoutParams(-1, -2));
        String url = video.getCardImageUrl();
        if (url != null && url.startsWith("https://")) Glide.with(this).load(url).centerCrop().into(thumbnail);
        String name = TextUtils.isEmpty(video.title) ? "YouTube video" : video.title;
        TextView text = label(name, 16, INK, true);
        text.setMaxLines(2); text.setEllipsize(TextUtils.TruncateAt.END);
        text.setPadding(dp(12), dp(9), dp(12), dp(5));
        card.addView(text);
        String meta = video.secondTitle == null ? "" : video.secondTitle.toString();
        if (!meta.isEmpty()) {
            TextView by = label(meta, 12, SUBTLE, false);
            by.setMaxLines(1); by.setEllipsize(TextUtils.TruncateAt.END);
            by.setPadding(dp(12), 0, dp(12), dp(10));
            card.addView(by);
        }
        card.setContentDescription(name);
        card.setOnClickListener(v -> play(video));
        card.setOnLongClickListener(v -> {
            boolean saved = local("saved").stream().anyMatch(i -> video.videoId.equals(i.videoId));
            new AlertDialog.Builder(this).setTitle(name)
                .setItems(new String[]{saved ? "Remove from Saved" : "Save video"}, (dialog, item) -> {
                    remember("saved", video, saved);
                    if (page == Page.SAVED) load(false);
                    Toast.makeText(this, saved ? "Removed" : "Saved", Toast.LENGTH_SHORT).show();
                }).show();
            return true;
        });
    }

    private void play(Video video) {
        if (!WatchLink.validId(video.videoId)) return;
        remember("recent", video, false);
        PlaybackPresenter.instance(this).openVideo(video);
    }

    @Override protected void onResume() {
        super.onResume();
        if (page == Page.RECENT && feed != null) load(false);
    }

    private List<Video> local(String key) {
        List<Video> list = new ArrayList<>();
        try {
            JSONArray data = new JSONArray(library.getString(key, "[]"));
            for (int i = 0; i < data.length(); i++) {
                JSONObject obj = data.optJSONObject(i);
                if (obj == null || !WatchLink.validId(obj.optString("id"))) continue;
                Video video = Video.from(obj.optString("id"));
                video.title = obj.optString("title");
                video.secondTitle = obj.optString("meta");
                video.cardImageUrl = obj.optString("image");
                list.add(video);
            }
        } catch (JSONException ignored) {}
        return list;
    }

    private void remember(String key, Video video, boolean remove) {
        List<Video> items = local(key);
        items.removeIf(i -> video.videoId.equals(i.videoId));
        if (!remove) items.add(0, video);
        JSONArray data = new JSONArray();
        for (int i = 0; i < Math.min(items.size(), 80); i++) {
            Video item = items.get(i);
            try {
                JSONObject json = new JSONObject().put("id", item.videoId)
                    .put("title", item.title).put("meta", item.secondTitle == null ? "" : item.secondTitle.toString())
                    .put("image", item.getCardImageUrl());
                data.put(json);
            } catch (JSONException ignored) {}
        }
        library.edit().putString(key, data.toString()).apply();
    }

    @Override public void onBackPressed() {
        if (page != Page.HOME) { hideKeyboard(); query = ""; search.setText(""); switchTo(Page.HOME); }
        else super.onBackPressed();
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        state.putString("page", page.name());
        state.putString("query", query);
        state.putInt("scroll", scroll.getScrollY());
    }

    @Override protected void onDestroy() {
        if (request != null) request.dispose();
        super.onDestroy();
    }

    private int dp(int n) { return Math.round(getResources().getDisplayMetrics().density * n); }
    private LinearLayout col() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); return l; }
    private LinearLayout row() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.HORIZONTAL); return l; }
    private GradientDrawable round(int colour, int corner) {
        GradientDrawable bg = new GradientDrawable(); bg.setColor(colour); bg.setCornerRadius(dp(corner)); return bg;
    }
    private TextView label(String value, int size, int color, boolean bold) {
        TextView v = new TextView(this); v.setText(value); v.setTextSize(size); v.setTextColor(color);
        if (bold) v.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return v;
    }
    private TextView button(String value, int bg, int fg) {
        TextView v = label(value, 14, fg, true);
        v.setGravity(Gravity.CENTER);
        v.setBackground(round(bg, 13));
        v.setForeground(getDrawable(android.R.drawable.list_selector_background));
        v.setFocusable(true);
        return v;
    }
}
