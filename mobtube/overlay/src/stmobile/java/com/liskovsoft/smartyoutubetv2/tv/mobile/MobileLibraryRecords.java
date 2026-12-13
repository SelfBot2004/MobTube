package com.liskovsoft.smartyoutubetv2.tv.mobile;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Local record normalization; no Activity or player dependencies. */
final class MobileLibraryRecords {
    static final int MAX_ITEMS = 80;
    private static final int MAX_RAW_CHARS = 256 * 1024;
    private static final int MAX_FIELD_CHARS = 256;

    static final class Entry {
        final String id;
        final String title;
        final String meta;

        Entry(String id, String title, String meta) {
            this.id = id;
            this.title = tidy(title);
            this.meta = tidy(meta);
        }
    }

    static List<Entry> decode(String raw) {
        if (raw == null || raw.length() > MAX_RAW_CHARS) return new ArrayList<>();
        try {
            return decodeItems(new JSONArray(raw));
        } catch (JSONException ignored) {
            // A malformed list does not prevent the screen or the other list from opening.
            return new ArrayList<>();
        }
    }

    private static List<Entry> decodeItems(JSONArray source) {
        List<Entry> result = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (int i = 0; i < source.length() && result.size() < MAX_ITEMS; i++) {
            JSONObject item = source.optJSONObject(i);
            if (item == null) continue;
            String id = stringField(item, "id");
            if (!WatchLink.validId(id) || !seen.add(id)) continue;
            result.add(new Entry(id, stringField(item, "title"), stringField(item, "meta")));
        }
        return result;
    }

    /** Null means leave the previous value untouched, never replace it with an empty list. */
    static String mutate(String raw, Entry incoming, boolean remove) {
        if (raw == null || raw.length() > MAX_RAW_CHARS || raw.indexOf('\0') >= 0
                || !WatchLink.validId(incoming.id)) return null;
        try {
            String trimmed = raw.trim();
            if (trimmed.isEmpty() || trimmed.charAt(0) != '[') return null;
            JSONTokener parser = new JSONTokener(trimmed);
            Object value = parser.nextValue();
            if (!(value instanceof JSONArray) || parser.more()) return null;
            JSONArray source = (JSONArray) value;
            if (source.length() > MAX_ITEMS) return null;
            Set<String> ids = new HashSet<>();
            for (int i = 0; i < source.length(); i++) {
                JSONObject item = source.optJSONObject(i);
                if (item == null) return null;
                String id = stringField(item, "id");
                if (!WatchLink.validId(id) || !ids.add(id)
                        || (item.has("title") && !(item.opt("title") instanceof String))
                        || (item.has("meta") && !(item.opt("meta") instanceof String))
                        || (item.has("image") && !(item.opt("image") instanceof String))
                        || stringField(item, "title").length() > MAX_FIELD_CHARS
                        || stringField(item, "meta").length() > MAX_FIELD_CHARS) return null;
                for (java.util.Iterator<String> keys = item.keys(); keys.hasNext();) {
                    String key = keys.next();
                    // Older MobTube builds saved thumbnail URLs under "image". Recognize the
                    // legacy field so those lists remain editable, but never copy it to the new list.
                    if (!"id".equals(key) && !"title".equals(key) && !"meta".equals(key)
                            && !"image".equals(key)) return null;
                }
            }
            List<Entry> entries = decodeItems(source);
            remember(entries, incoming, remove);
            return encode(entries);
        } catch (JSONException ignored) {
            return null;
        }
    }

    static void remember(List<Entry> entries, Entry incoming, boolean remove) {
        if (!WatchLink.validId(incoming.id)) return;
        Entry previous = null;
        for (Entry entry : entries) {
            if (incoming.id.equals(entry.id)) { previous = entry; break; }
        }
        entries.removeIf(entry -> incoming.id.equals(entry.id));
        if (!remove) {
            entries.add(0, new Entry(incoming.id,
                !incoming.title.isEmpty() || previous == null ? incoming.title : previous.title,
                !incoming.meta.isEmpty() || previous == null ? incoming.meta : previous.meta));
        }
        if (entries.size() > MAX_ITEMS) entries.subList(MAX_ITEMS, entries.size()).clear();
    }

    static String encode(List<Entry> entries) {
        JSONArray data = new JSONArray();
        for (int i = 0; i < Math.min(MAX_ITEMS, entries.size()); i++) {
            Entry entry = entries.get(i);
            try {
                // Source thumbnail URLs are intentionally not persisted.
                data.put(new JSONObject().put("id", entry.id).put("title", entry.title).put("meta", entry.meta));
            } catch (JSONException impossible) {
                throw new IllegalStateException(impossible);
            }
        }
        return data.toString();
    }

    static String thumbnail(String id) {
        return WatchLink.validId(id) ? "https://i.ytimg.com/vi/" + id + "/mqdefault.jpg" : null;
    }

    private static String stringField(JSONObject item, String key) {
        Object field = item.opt(key);
        return field instanceof String ? (String) field : "";
    }

    private static String tidy(String value) {
        if (value == null) return "";
        String trimmed = value.trim();
        if (trimmed.length() <= MAX_FIELD_CHARS) return trimmed;
        int end = MAX_FIELD_CHARS;
        if (Character.isHighSurrogate(trimmed.charAt(end - 1))) end--;
        return trimmed.substring(0, end);
    }

    private MobileLibraryRecords() {}
}
