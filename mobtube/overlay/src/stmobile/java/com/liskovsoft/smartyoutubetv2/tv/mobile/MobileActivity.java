package com.liskovsoft.smartyoutubetv2.tv.mobile;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.net.Uri;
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

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.TimeUnit;
import io.reactivex.Observable;
import io.reactivex.android.schedulers.AndroidSchedulers;
import io.reactivex.disposables.SerialDisposable;

public final class MobileActivity extends Activity {
    private static final int BG = 0xFF101119, SURFACE = 0xFF1B1E2B, SUBTLE = 0xFFADB4C6;
    private static final int INK = 0xFFF4F2F6, ACCENT = 0xFFFF827C, ACTIVE = 0xFF39272F;
    private static final int EDGE = 0xFF34394A, TOUCH = 0x26FFFFFF;
    private enum Page { HOME, SEARCH, SAVED, RECENT }
    private Page page = Page.HOME;
    private String query = "";
    private String draft = "";
    private int draftSelection = -1;
    private EditText search;
    private LinearLayout shell, nav, feed;
    private TextView title, caption;
    private ScrollView scroll;
    private ProgressBar busy;
    private static final int HOME_LIMIT = 24;
    private static final int SEARCH_LIMIT = 70;
    private FeedRequest discovery;

    private static final class FeedRequest {
        final boolean search;
        final String query;
        final DiscoveryBatch<Video> batch;
        final SerialDisposable phase = new SerialDisposable();

        FeedRequest(boolean search, String query) {
            this.search = search;
            this.query = query;
            batch = new DiscoveryBatch<>(search ? SEARCH_LIMIT : HOME_LIMIT, video -> video.videoId);
        }
    }

    private void cancelDiscovery() {
        FeedRequest previous = discovery;
        discovery = null;
        if (previous != null) previous.phase.dispose();
    }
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
            draft = state.getString("draft", query);
            draftSelection = state.getInt("draftSelection", -1);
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
        // Use available window width: a landscape split-screen pane can still be narrow.
        boolean wide = getResources().getConfiguration().screenWidthDp >= 600;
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
        // Leave room for the full search outline on the landscape header.
        shell.addView(header, new LinearLayout.LayoutParams(-1, dp(wide ? 68 : 54)));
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
        if (wide) {
            // The keyboard can leave a very short landscape viewport; keep all tabs reachable.
            ScrollView rail = new ScrollView(this);
            rail.setFillViewport(true);
            rail.addView(nav, new ScrollView.LayoutParams(-1, -2));
            content.addView(rail, new LinearLayout.LayoutParams(dp(132), -1));
        }

        scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setClipToPadding(false);
        LinearLayout surface = col();
        surface.setPadding(dp(16), dp(14), dp(16), dp(16));
        scroll.addView(surface, new ScrollView.LayoutParams(-1, -2));
        title = label("", 26, INK, true);
        if (android.os.Build.VERSION.SDK_INT >= 28) title.setAccessibilityHeading(true);
        surface.addView(title);
        caption = label("", 13, SUBTLE, false);
        caption.setPadding(0, dp(4), 0, dp(16)); surface.addView(caption);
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
        line.setBackground(outline(SURFACE, 16));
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
        search.setText(draft);
        search.setSelection(draftSelection < 0 ? draft.length() : Math.min(draftSelection, draft.length()));
        search.setOnEditorActionListener((v, action, e) -> {
            if (action != EditorInfo.IME_ACTION_SEARCH && (e == null || e.getKeyCode() != android.view.KeyEvent.KEYCODE_ENTER)) return false;
            if (e == null || e.getAction() == android.view.KeyEvent.ACTION_DOWN) go();
            return true;
        });
        line.addView(search, new LinearLayout.LayoutParams(0, -1, 1f));
        TextView send = button("Search", ACTIVE, ACCENT);
        send.setContentDescription("Submit search");
        send.setOnClickListener(v -> go());
        line.addView(send, new LinearLayout.LayoutParams(dp(68), dp(48)));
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
        cancelDiscovery();
        navButtons();
        feed.removeAllViews();
        busy.setVisibility(View.GONE);
        if (page == Page.SAVED || page == Page.RECENT) {
            boolean saved = page == Page.SAVED;
            title.setText(saved ? "Saved" : "Recently opened");
            caption.setText(saved ? "Save a video from its More menu." : "Videos you opened, most recent first.");
            List<Video> list = local(saved ? "saved" : "recent");
            if (list.isEmpty()) showMessage(saved ? "Nothing saved yet" : "No videos opened yet", "Find something to watch from Home or Search.", false);
            else render(list);
            return;
        }
        boolean searching = page == Page.SEARCH;
        FeedRequest active = new FeedRequest(searching, query);
        discovery = active;
        title.setText(searching ? "Search results" : "Home");
        caption.setText(searching ? active.query : "Loading videos…");
        busy.setVisibility(View.VISIBLE);
        startDiscovery(active, false);
    }

    private void startDiscovery(FeedRequest active, boolean trending) {
        // Replace the phase before subscribing: an empty or failed source may switch synchronously.
        SerialDisposable call = new SerialDisposable();
        if (!active.phase.set(call)) return;
        if (trending) {
            caption.setText("Looking for trending videos…");
        }
        Observable<List<MediaGroup>> source = Observable.defer(() -> {
            ContentService svc = YouTubeServiceManager.instance().getContentService();
            if (active.search) return svc.getSearchObserve(active.query);
            return trending ? svc.getTrendingObserve() : svc.getHomeObserve();
        });
        int timeout = active.search ? 22 : trending ? 8 : 13;
        call.set(source.timeout(timeout, TimeUnit.SECONDS).observeOn(AndroidSchedulers.mainThread())
            .subscribe(groups -> {
                if (discovery != active || call.isDisposed()) return;
                int before = active.batch.size();
                for (MediaGroup group : groups) {
                    if (group == null || group.getMediaItems() == null) continue;
                    for (MediaItem item : group.getMediaItems()) {
                        if (item != null) active.batch.add(Video.from(item));
                        if (active.batch.isFull()) break;
                    }
                    if (active.batch.isFull()) break;
                }
                if (active.batch.size() != before) {
                    if (before == 0 && !active.search) {
                        title.setText(trending ? "Trending" : "Home");
                        caption.setText(trending ? "Popular videos right now" : "");
                    }
                    busy.setVisibility(View.GONE);
                    appendDiscoveryCards(active, before);
                }
                if (active.batch.isFull()) call.dispose();
            }, ex -> finishDiscovery(active, call, trending, true),
               () -> finishDiscovery(active, call, trending, false)));
    }

    private void finishDiscovery(FeedRequest active, SerialDisposable call, boolean trending, boolean failed) {
        if (discovery != active || call.isDisposed()) return;
        if (active.batch.size() > 0) {
            if (failed) caption.setText(active.search ? active.query : trending
                    ? "Showing the trending videos we could load." : "Showing the Home videos we could load.");
            return;
        }
        if (!active.search && !trending) {
            startDiscovery(active, true);
            return;
        }
        busy.setVisibility(View.GONE);
        if (!active.search) {
            // Home remains the selected destination when neither feed has videos to show.
            caption.setText("");
            boolean hasSaved = !localEntries("saved").isEmpty();
            showMessage("Home feed isn’t available",
                    hasSaved ? "You can still open your saved list." : "Search for a video or try again.",
                    true, hasSaved);
        } else if (failed) {
            showMessage("Search couldn’t load", "Check your connection and try again.", true);
        } else {
            showMessage("No matching videos", "Try a different title or creator.", false);
        }
    }

    private void appendDiscoveryCards(FeedRequest active, int from) {
        List<Video> videos = active.batch.snapshot();
        boolean wide = nav.getOrientation() == LinearLayout.VERTICAL;
        for (int i = from; i < videos.size(); i++) {
            if (!wide) {
                addCard(feed, videos.get(i), false);
            } else if (i % 2 == 0) {
                LinearLayout pair = row();
                addCard(pair, videos.get(i), true);
                pair.addView(new View(this), new LinearLayout.LayoutParams(0, 1, 1f));
                feed.addView(pair, new LinearLayout.LayoutParams(-1, -2));
            } else {
                LinearLayout pair = (LinearLayout) feed.getChildAt(feed.getChildCount() - 1);
                pair.removeViewAt(1); // Fill the spacer without recreating the earlier card.
                addCard(pair, videos.get(i), true);
            }
        }
        if (restoreY > 0) {
            final int y = restoreY;
            scroll.post(() -> {
                if (discovery == active && !active.phase.isDisposed() && restoreY == y) {
                    scroll.scrollTo(0, y);
                    if (scroll.getScrollY() >= y) restoreY = 0;
                }
            });
        }
    }

    private void showMessage(String heading, String detail, boolean retry) {
        showMessage(heading, detail, retry, false);
    }

    private void showMessage(String heading, String detail, boolean retry, boolean savedShortcut) {
        LinearLayout panel = col();
        panel.setBackground(outline(SURFACE, 16));
        panel.setPadding(dp(16), dp(16), dp(16), dp(16));
        panel.addView(label(heading, 18, INK, true));
        TextView body = label(detail, 14, SUBTLE, false);
        body.setPadding(0, dp(7), 0, dp(10)); panel.addView(body);
        if (savedShortcut) {
            TextView saved = button("View saved", ACTIVE, ACCENT);
            saved.setOnClickListener(v -> switchTo(Page.SAVED));
            panel.addView(saved, new LinearLayout.LayoutParams(-1, -2));
            saved.setMinHeight(dp(48));
        }
        if (retry) {
            TextView again = button("Try again", savedShortcut ? SURFACE : ACTIVE, savedShortcut ? SUBTLE : ACCENT);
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
        card.setBackground(outline(SURFACE, 16));
        card.setClipToOutline(true);
        card.setFocusable(true);
        card.setClickable(true);
        card.setForeground(touchFeedback(16));
        LinearLayout.LayoutParams cardLp = new LinearLayout.LayoutParams(wide ? 0 : -1, -2, wide ? 1f : 0f);
        cardLp.setMargins(0, 0, wide ? dp(10) : 0, dp(14));
        parent.addView(card, cardLp);
        // Keep the first row's title and actions in view on short landscape phones.
        final boolean compactWide = wide && getResources().getConfiguration().screenHeightDp < 420;
        ImageView thumbnail = new ImageView(this) {
            @Override protected void onMeasure(int w, int h) {
                int width = MeasureSpec.getSize(w);
                int height = width * 9 / 16;
                if (compactWide) height = Math.min(height, dp(80));
                super.onMeasure(w, MeasureSpec.makeMeasureSpec(height, MeasureSpec.EXACTLY));
            }
        };
        thumbnail.setBackgroundResource(com.liskovsoft.smartyoutubetv2.tv.R.drawable.mobtube_thumbnail_placeholder);
        thumbnail.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        thumbnail.setScaleType(ImageView.ScaleType.CENTER_CROP);
        card.addView(thumbnail, new LinearLayout.LayoutParams(-1, -2));
        String url = video.getCardImageUrl();
        if (url != null && url.startsWith("https://")) Glide.with(this).load(url).centerCrop().into(thumbnail);
        String name = TextUtils.isEmpty(video.title) ? "YouTube video" : video.title;
        TextView text = label(name, 16, INK, true);
        text.setMaxLines(2); text.setEllipsize(TextUtils.TruncateAt.END);
        text.setPadding(dp(12), dp(11), dp(12), dp(7));
        text.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        card.addView(text);
        String meta = video.secondTitle == null ? "" : video.secondTitle.toString();
        LinearLayout details = row();
        details.setGravity(Gravity.CENTER_VERTICAL);
        TextView by = label(meta, 12, SUBTLE, false);
        by.setMaxLines(2);
        by.setEllipsize(TextUtils.TruncateAt.END);
        by.setPadding(dp(12), 0, dp(4), 0);
        by.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        details.addView(by, new LinearLayout.LayoutParams(0, -2, 1f));
        card.setContentDescription(meta.isEmpty() ? name : name + ", " + meta);
        card.setOnClickListener(v -> play(video));
        card.setOnLongClickListener(v -> {
            showVideoOptions(video, name);
            return true;
        });
        TextView more = button("More", SURFACE, SUBTLE);
        more.setContentDescription("More options for " + name);
        more.setOnClickListener(v -> showVideoOptions(video, name));
        // Give the visible touch target a small margin above the 48dp minimum.
        LinearLayout.LayoutParams moreLp = new LinearLayout.LayoutParams(dp(72), dp(52));
        moreLp.setMargins(0, 0, dp(8), dp(4));
        details.addView(more, moreLp);
        card.addView(details);
    }

    private void showVideoOptions(Video video, String name) {
        boolean saved = local("saved").stream().anyMatch(i -> video.videoId.equals(i.videoId));
        AlertDialog options = new AlertDialog.Builder(this).setTitle(name)
            .setItems(new String[]{saved ? "Remove from Saved" : "Save video", "Watch on YouTube"}, (dialog, item) -> {
                if (item == 1) {
                    openOfficialWatch(video.videoId);
                    return;
                }
                if (!remember("saved", video, saved)) {
                    Toast.makeText(this, "Saved couldn’t be read. Your list was left unchanged.", Toast.LENGTH_SHORT).show();
                    return;
                }
                if (page == Page.SAVED) load(false);
                Toast.makeText(this, saved ? "Removed" : "Saved", Toast.LENGTH_SHORT).show();
            }).create();
        options.show();
        android.view.Window window = options.getWindow();
        if (window != null) {
            // Match the card palette without replacing the native list, item focus or dismiss behavior.
            android.graphics.drawable.Drawable stock = window.getDecorView().getBackground();
            android.graphics.Rect padding = new android.graphics.Rect();
            if (stock != null) stock.getPadding(padding);
            window.setBackgroundDrawable(new android.graphics.drawable.InsetDrawable(
                    outline(SURFACE, 18), padding.left, padding.top, padding.right, padding.bottom));
        }
    }

    private void openOfficialWatch(String id) {
        String url = WatchLink.officialWatchUrl(id);
        if (url == null) return;
        Intent watch = new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE);
        try {
            startActivity(new Intent(watch).setPackage("com.google.android.youtube"));
            return;
        } catch (ActivityNotFoundException | SecurityException unavailable) {
            // No callable official app; ask Android to use an external web handler.
        }
        try {
            ComponentName handler = watch.resolveActivity(getPackageManager());
            if (handler == null || !getPackageName().equals(handler.getPackageName())) {
                // A visibility-filtered query can be null even when Android can open the URL.
                startActivity(watch);
                return;
            }
        } catch (ActivityNotFoundException | SecurityException unavailable) {
            // No callable external handler.
        }
        Toast.makeText(this, "No app can open this YouTube link.", Toast.LENGTH_SHORT).show();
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

    private List<MobileLibraryRecords.Entry> localEntries(String key) {
        try {
            return MobileLibraryRecords.decode(library.getString(key, "[]"));
        } catch (ClassCastException ignored) {
            // A preference saved with the wrong type affects only this list.
            return new ArrayList<>();
        }
    }

    private List<Video> local(String key) {
        List<Video> list = new ArrayList<>();
        for (MobileLibraryRecords.Entry entry : localEntries(key)) {
            Video video = Video.from(entry.id);
            video.title = entry.title;
            video.secondTitle = entry.meta;
            video.cardImageUrl = MobileLibraryRecords.thumbnail(entry.id);
            list.add(video);
        }
        return list;
    }

    private boolean remember(String key, Video video, boolean remove) {
        if (!WatchLink.validId(video.videoId)) return false;
        String raw;
        try {
            raw = library.getString(key, "[]");
        } catch (ClassCastException unreadable) {
            return false;
        }
        MobileLibraryRecords.Entry incoming = new MobileLibraryRecords.Entry(video.videoId, video.title,
            video.secondTitle == null ? null : video.secondTitle.toString());
        String updated = MobileLibraryRecords.mutate(raw, incoming, remove);
        if (updated == null) return false;
        library.edit().putString(key, updated).apply();
        return true;
    }

    @Override public void onBackPressed() {
        if (page != Page.HOME) { hideKeyboard(); query = ""; search.setText(""); switchTo(Page.HOME); }
        else super.onBackPressed();
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        state.putString("page", page.name());
        state.putString("query", query);
        state.putString("draft", search.getText().toString());
        state.putInt("draftSelection", search.getSelectionEnd());
        state.putInt("scroll", scroll.getScrollY());
    }

    @Override protected void onDestroy() {
        cancelDiscovery();
        super.onDestroy();
    }

    private int dp(int n) { return Math.round(getResources().getDisplayMetrics().density * n); }
    private LinearLayout col() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); return l; }
    private LinearLayout row() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.HORIZONTAL); return l; }
    private GradientDrawable round(int colour, int corner) {
        GradientDrawable bg = new GradientDrawable(); bg.setColor(colour); bg.setCornerRadius(dp(corner)); return bg;
    }
    private GradientDrawable outline(int colour, int corner) {
        GradientDrawable shape = round(colour, corner);
        shape.setStroke(dp(1), EDGE);
        return shape;
    }
    private RippleDrawable touchFeedback(int corner) {
        return new RippleDrawable(ColorStateList.valueOf(TOUCH), null, round(Color.WHITE, corner));
    }
    private TextView label(String value, int size, int color, boolean bold) {
        TextView v = new TextView(this); v.setText(value); v.setTextSize(size); v.setTextColor(color);
        if (bold) v.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return v;
    }
    private TextView button(String value, int bg, int fg) {
        TextView v = new TextView(this) {
            @Override public CharSequence getAccessibilityClassName() {
                return android.widget.Button.class.getName();
            }
        };
        v.setText(value);
        v.setTextSize(14);
        v.setTextColor(fg);
        v.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        v.setGravity(Gravity.CENTER);
        v.setBackground(round(bg, 13));
        v.setForeground(touchFeedback(13));
        v.setFocusable(true);
        return v;
    }
}
