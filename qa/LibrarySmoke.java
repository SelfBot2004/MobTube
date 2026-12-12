package com.liskovsoft.smartyoutubetv2.tv.mobile;

import java.util.List;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONObject;

public final class LibrarySmoke {
    private static final String ID = "aqz-KE-bpKQ";

    public static void main(String[] args) throws Exception {
        check(MobileLibraryRecords.decode(null).isEmpty(), "null data");
        check(MobileLibraryRecords.decode("").isEmpty(), "empty data");
        check(MobileLibraryRecords.decode("[{").isEmpty(), "malformed data");
        check(MobileLibraryRecords.decode("[null,1,{\"id\":\"wrong\"},{\"id\":12345678901}]").isEmpty(), "bad rows and nonstring ID");
        check(MobileLibraryRecords.decode(" ".repeat(300_000)).isEmpty(), "oversize preference");
        JSONArray fixture = new JSONArray();
        fixture.put(new JSONObject().put("id", ID).put("title", "Original").put("meta", "Creator")
             .put("image", "https://not-youtube.invalid/token"));
        fixture.put(new JSONObject().put("id", ID).put("title", "duplicate"));
        for (int i = 0; i < 90; i++) fixture.put(new JSONObject().put("id", String.format(Locale.ROOT, "a%010d", i)).put("title", "Other"));
        List<MobileLibraryRecords.Entry> items = MobileLibraryRecords.decode(fixture.toString());
        check(items.size() == 80, "capacity");
        check("Original".equals(items.get(0).title) && "a0000000078".equals(items.get(79).id), "stable unique ordering");
        MobileLibraryRecords.remember(items, new MobileLibraryRecords.Entry(ID, "", null), false);
        check(items.size() == 80 && "Original".equals(items.get(0).title) && "Creator".equals(items.get(0).meta), "preserve previous metadata");
        MobileLibraryRecords.remember(items, new MobileLibraryRecords.Entry(ID, "New", ""), false);
        check("New".equals(items.get(0).title) && "Creator".equals(items.get(0).meta), "new title replaces old");
        String encoded = MobileLibraryRecords.encode(items);
        check(!encoded.contains("image") && !encoded.contains("not-youtube"), "legacy URL is removed");
        check(MobileLibraryRecords.decode(encoded).size() == 80, "roundtrip");
        check(MobileLibraryRecords.thumbnail(ID).equals("https://i.ytimg.com/vi/" + ID + "/mqdefault.jpg"), "fixed thumbnail host");
        check(MobileLibraryRecords.thumbnail("not-valid") == null, "reject invalid thumbnail ID");
        MobileLibraryRecords.remember(items, new MobileLibraryRecords.Entry(ID, null, null), true);
        check(items.size() == 79 && items.stream().noneMatch(e -> ID.equals(e.id)), "remove");
        check(MobileLibraryRecords.decode(MobileLibraryRecords.encode(items)).size() == 79, "removal roundtrip");
        String emoji = "x".repeat(255) + "😀";
        check(new MobileLibraryRecords.Entry(ID, emoji, null).title.length() == 255, "UTF-16 truncation");
        System.out.println("Saved/Recent Java smoke passed: 16 checks");
    }
    private static void check(boolean condition, String label) {
        if (!condition) throw new AssertionError(label);
    }
}
