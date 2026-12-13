package com.liskovsoft.smartyoutubetv2.tv.mobile;

import java.util.List;
import org.junit.Test;

public final class MobileLibraryLegacyTest {
    private static final String ID = "aqz-KE-bpKQ";
    private static final String SECOND = "abcdefghijk";

    @Test public void legacyStoresStayEditableWithoutKeepingImageUrls() { main(new String[0]); }

    public static void main(String[] args) {
        String legacy = "[{\"id\":\"" + ID + "\",\"title\":\"Existing title\",\"meta\":\"Creator\",\"image\":\"https://example.invalid/frame?token=old-secret\"}]";
        MobileLibraryRecords.Entry incoming = new MobileLibraryRecords.Entry(SECOND, "New title", null);
        String added = MobileLibraryRecords.mutate(legacy, incoming, false);
        check(added != null, "adding a new item to a real old-schema store");
        List<MobileLibraryRecords.Entry> both = MobileLibraryRecords.decode(added);
        check(both.size() == 2 && SECOND.equals(both.get(0).id) && ID.equals(both.get(1).id), "legacy and new records preserved in expected order");
        check("Existing title".equals(both.get(1).title) && "Creator".equals(both.get(1).meta), "legacy title and creator preserved");
        check(!added.contains("\"image\"") && !added.contains("old-secret"), "legacy URL stripped from successful write");
        String removed = MobileLibraryRecords.mutate(legacy, new MobileLibraryRecords.Entry(ID, null, null), true);
        check("[]".equals(removed), "remove directly from a legacy Saved store");
        String reopened = MobileLibraryRecords.mutate(legacy, new MobileLibraryRecords.Entry(ID, null, null), false);
        check("Existing title".equals(MobileLibraryRecords.decode(reopened).get(0).title), "id-only reopen preserves legacy Recent title");
        check(MobileLibraryRecords.mutate(legacy.replace("\"image\"", "\"unknown\""), incoming, false) == null, "unknown fields still fail closed");
        check(MobileLibraryRecords.mutate("[{\"id\":\"" + ID + "\",\"image\":{}}]", incoming, false) == null, "unexpected image types still fail closed");
        System.out.println("Legacy upgrade Java smoke passed: 8 checks");
    }

    private static void check(boolean result, String label) {
        if (!result) throw new AssertionError(label);
    }
}
