package com.liskovsoft.smartyoutubetv2.tv.mobile;

import org.junit.Test;

import java.util.Arrays;
import java.util.List;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class DiscoveryBatchTest {
    @Test public void chunksAppendUniquePlayableIdsInSourceOrder() {
        DiscoveryBatch<String> batch = new DiscoveryBatch<>(3, s -> s.split(":", 2)[0]);
        batch.add("invalid");
        batch.add(null);
        batch.add("abcdefghijk:first");
        batch.add("bbcdefghijk");
        List<String> firstFrame = batch.snapshot();
        assertEquals(Arrays.asList("abcdefghijk:first", "bbcdefghijk"), firstFrame);
        assertFalse(batch.isFull());
        batch.add("abcdefghijk:duplicate");
        batch.add("Abcdefghijk");
        batch.add("zbcdefghijk");
        assertTrue(batch.isFull());
        assertEquals(Arrays.asList("abcdefghijk:first", "bbcdefghijk", "Abcdefghijk"), batch.snapshot());
        assertEquals(2, firstFrame.size());
    }

    @Test public void independentRequestsDoNotShareResults() {
        DiscoveryBatch<String> first = new DiscoveryBatch<>(24, s -> s);
        DiscoveryBatch<String> second = new DiscoveryBatch<>(24, s -> s);
        first.add("lateQueryAA");
        second.add("newQueryBBB");
        assertEquals(Arrays.asList("newQueryBBB"), second.snapshot());
        assertEquals(Arrays.asList("lateQueryAA"), first.snapshot());
    }
}
