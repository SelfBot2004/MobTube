package com.liskovsoft.smartyoutubetv2.tv.mobile;

import java.net.URI;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

final class WatchLink {
    private static final Pattern VIDEO_ID = Pattern.compile("[A-Za-z0-9_-]{11}");
    private static final Pattern URL = Pattern.compile("https?://[^\\s<>\"']+", Pattern.CASE_INSENSITIVE);

    static String findId(String text) {
        if (text == null) return null;
        Matcher links = URL.matcher(text);
        while (links.find()) {
            try {
                URI u = URI.create(links.group());
                if (u.getHost() == null || u.getUserInfo() != null) continue;
                String host = u.getHost().toLowerCase(Locale.ROOT);
                String path = u.getPath();
                if (path == null) continue;
                if ("youtu.be".equals(host)) {
                    String id = path.startsWith("/") ? path.substring(1) : "";
                    if (VIDEO_ID.matcher(id).matches()) return id;
                } else if ("youtube.com".equals(host) || "www.youtube.com".equals(host) || "m.youtube.com".equals(host)) {
                    for (String prefix : new String[]{"/shorts/", "/live/", "/embed/"}) {
                        if (path.startsWith(prefix)) {
                            String id = path.substring(prefix.length());
                            if (VIDEO_ID.matcher(id).matches()) return id;
                        }
                    }
                    if ("/watch".equals(path) && u.getRawQuery() != null) {
                        for (String p : u.getRawQuery().split("&")) {
                            if (p.startsWith("v=") && VIDEO_ID.matcher(p.substring(2)).matches()) return p.substring(2);
                        }
                    }
                }
            } catch (IllegalArgumentException ignored) {
                // Shared text may contain more than one URL.
            }
        }
        return null;
    }

    static String officialWatchUrl(String id) {
        return validId(id) ? "https://www.youtube.com/watch?v=" + id : null;
    }

    static boolean validId(String id) {
        return id != null && VIDEO_ID.matcher(id).matches();
    }
}
