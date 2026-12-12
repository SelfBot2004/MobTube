package com.liskovsoft.smartyoutubetv2.tv.mobile;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.function.Function;

/** Pure ordered, bounded accumulator for one discovery request. */
final class DiscoveryBatch<T> {
    private final int capacity;
    private final Function<T, String> id;
    private final LinkedHashMap<String, T> items = new LinkedHashMap<>();

    DiscoveryBatch(int capacity, Function<T, String> id) {
        if (capacity < 1) throw new IllegalArgumentException("Capacity must be positive");
        this.capacity = capacity;
        this.id = id;
    }

    void add(T entry) {
        if (entry == null || isFull()) return;
        String key = id.apply(entry);
        if (WatchLink.validId(key)) items.putIfAbsent(key, entry);
    }

    int size() { return items.size(); }
    boolean isFull() { return size() >= capacity; }
    List<T> snapshot() { return new ArrayList<>(items.values()); }
}
