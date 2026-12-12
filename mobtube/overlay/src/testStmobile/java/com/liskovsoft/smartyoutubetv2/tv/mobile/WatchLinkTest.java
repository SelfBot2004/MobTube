package com.liskovsoft.smartyoutubetv2.tv.mobile;

import org.junit.Test;
import static org.junit.Assert.*;

public final class WatchLinkTest {
    private static final String ID = "aqz-KE-bpKQ";

    @Test public void parsesWatchShortsLiveAndSharedLinks() {
        assertEquals(ID, WatchLink.findId("https://www.youtube.com/watch?feature=share&v=" + ID));
        assertEquals(ID, WatchLink.findId("Watch https://youtu.be/" + ID + "?si=abc\nThanks"));
        assertEquals(ID, WatchLink.findId("https://m.youtube.com/shorts/" + ID));
        assertEquals(ID, WatchLink.findId("https://youtube.com/live/" + ID));
    }

    @Test public void requiresAPermittedHostnameAndExactVideoId() {
        assertNull(WatchLink.findId("https://youtube.com.evil.test/watch?v=" + ID));
        assertNull(WatchLink.findId("https://evil.test/?v=" + ID));
        assertNull(WatchLink.findId("https://someone@youtube.com/watch?v=" + ID));
        assertNull(WatchLink.findId("https://youtu.be/too-short"));
        assertNull(WatchLink.findId("https://youtu.be/" + ID + "/unexpected"));
        assertNull(WatchLink.findId(null));
    }

    @Test public void keepsSearchingAfterUnrelatedOrBrokenUrl() {
        assertEquals(ID, WatchLink.findId("https://example.test/invalid% " + "https://youtu.be/" + ID));
    }
}
