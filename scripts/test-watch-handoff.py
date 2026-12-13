"""Host checks of the optional watch handoff; Android OS routing still needs smoke."""
from pathlib import Path
import re
import subprocess
import tempfile
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "mobtube" / "overlay" / "src" / "stmobile"
MOBILE = OVERLAY / "java" / "com" / "liskovsoft" / "smartyoutubetv2" / "tv" / "mobile"
activity = (MOBILE / "MobileActivity.java").read_text()
watch_link = (MOBILE / "WatchLink.java").read_text()
start = activity.index("    private void openOfficialWatch(String id)")
end = activity.index("    private void play(Video video)", start)
menu = activity[activity.index("    private void showVideoOptions("):start]
card = activity[activity.index("    private void addCard("):activity.index("    private void showVideoOptions(")]

# Check that the one production call stays in the explicit menu selection, and
# that the main playback and pre-existing Saved behavior remain independent.
assert activity.count("openOfficialWatch(") == 2
assert 'if (item == 1)' in menu and '"Watch on YouTube"' in menu
assert menu.index("openOfficialWatch(video.videoId)") < menu.index('remember("saved", video, saved)')
assert 'card.setOnClickListener(v -> play(video));' in card
assert 'more.setOnClickListener(v -> showVideoOptions(video, name));' in card
assert 'more.setContentDescription("More options for " + name)' in card
# This source check is only a starting size guard. CI separately measures the visible bounds.
more_size = re.search(r"LinearLayout\.LayoutParams moreLp = new LinearLayout\.LayoutParams\(dp\((\d+)\), dp\((\d+)\)\);", card)
assert more_size is not None and min(map(int, more_size.groups())) >= 48, "More must request at least 48dp on both axes"

# The old SmartTube VIEW receiver is replaced, not merely hidden from launch.
android = "{http://schemas.android.com/apk/res/android}"
tools = "{http://schemas.android.com/tools}"
manifest = ElementTree.parse(OVERLAY / "AndroidManifest.xml")
splash = next(a for a in manifest.findall(".//activity") if a.get(android+"name").endswith(".SplashActivity"))
assert splash.get(android+"exported") == "false" and splash.get(tools+"node") == "replace"
assert not any(a.get(android+"name") == "android.intent.action.VIEW"
               for a in manifest.findall(".//intent-filter/action"))

# Execute the exact production handoff method and validator against minimal
# Android API doubles. No actual install, intent, network or account is used.
stub = r'''
class WatchHandoffHost {
    static class ActivityNotFoundException extends RuntimeException {}
    static class ComponentName {
        final String pkg;
        ComponentName(String pkg) { this.pkg = pkg; }
        String getPackageName() { return pkg; }
    }
    static class Uri {
        final String value;
        Uri(String value) { this.value = value; }
        static Uri parse(String value) { return new Uri(value); }
    }
    static class Intent {
        static final String ACTION_VIEW = "VIEW", CATEGORY_BROWSABLE = "BROWSABLE";
        final String action;
        final Uri uri;
        String category, pkg;
        Intent(String action, Uri uri) { this.action = action; this.uri = uri; }
        Intent(Intent prior) { this(prior.action, prior.uri); category = prior.category; pkg = prior.pkg; }
        Intent addCategory(String input) { category = input; return this; }
        Intent setPackage(String input) { pkg = input; return this; }
        ComponentName resolveActivity(ComponentName result) { return result; }
    }
    static class Toast {
        static final int LENGTH_SHORT = 0;
        final WatchHandoffHost host;
        final String message;
        Toast(WatchHandoffHost host, String message) { this.host = host; this.message = message; }
        static Toast makeText(WatchHandoffHost host, String message, int duration) { return new Toast(host, message); }
        void show() { host.message = message; }
    }
    static final String SELF = "com.selfbot2004.mobtube";
    final java.util.List<Intent> calls = new java.util.ArrayList<>();
    ComponentName resolved;
    boolean official = true, web = true, officialDenied;
    String message;
    ComponentName getPackageManager() { return resolved; }
    String getPackageName() { return SELF; }
    void startActivity(Intent intent) {
        calls.add(intent);
        if (intent.pkg != null && officialDenied) throw new SecurityException();
        if (intent.pkg == null ? !web : !official) throw new ActivityNotFoundException();
    }
__METHOD__
    static void check(boolean outcome, String failure) {
        if (!outcome) throw new AssertionError(failure);
    }
    public static void main(String[] args) {
        String id = "aqz-KE-bpKQ";
        String url = "https://www.youtube.com/watch?v=" + id;
        WatchHandoffHost h = new WatchHandoffHost();
        for (String bad : new String[]{null, "", id + "/", url, "wrong", id + "?v=x", id + "\n"}) {
            check(WatchLink.officialWatchUrl(bad) == null, "invalid id accepted");
            h.openOfficialWatch(bad);
            check(h.calls.isEmpty() && h.message == null, "invalid id was acted on");
        }
        check(url.equals(WatchLink.officialWatchUrl(id)), "wrong canonical URL");
        h.openOfficialWatch(id);
        check(h.calls.size() == 1 && h.message == null, "failed official app path");
        Intent first = h.calls.get(0);
        check("com.google.android.youtube".equals(first.pkg) && url.equals(first.uri.value)
              && Intent.ACTION_VIEW.equals(first.action) && Intent.CATEGORY_BROWSABLE.equals(first.category),
              "wrong official intent");

        h = new WatchHandoffHost();
        h.official = false;
        h.openOfficialWatch(id);
        check(h.calls.size() == 2 && h.calls.get(1).pkg == null && url.equals(h.calls.get(1).uri.value),
              "missing official app did not hand off exact web URL");
        check(h.message == null, "fallback success showed error");

        h = new WatchHandoffHost();
        h.officialDenied = true;
        h.resolved = new ComponentName("example.browser");
        h.openOfficialWatch(id);
        check(h.calls.size() == 2 && h.message == null, "denied official app did not fall back");

        h = new WatchHandoffHost();
        h.official = false;
        h.web = false;
        h.openOfficialWatch(id);
        check(h.calls.size() == 2 && "No app can open this YouTube link.".equals(h.message),
              "no handler did not give a friendly error");

        h = new WatchHandoffHost();
        h.official = false;
        h.resolved = new ComponentName(SELF);
        h.openOfficialWatch(id);
        check(h.calls.size() == 1 && "No app can open this YouTube link.".equals(h.message),
              "default app resolved back to MobTube");
        System.out.println("PASS: exact HTTPS, invalid IDs, official route, fallback, no-handler and self-loop guard");
    }
}
'''
with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "WatchHandoffHost.java"
    imports_at = watch_link.index("import ")
    class_at = watch_link.index("final class WatchLink")
    source.write_text(watch_link[imports_at:class_at] +
                      stub.replace("__METHOD__", activity[start:end]) + watch_link[class_at:])
    subprocess.run(["java", str(source)], check=True, timeout=25)
print("PASS: opt-in wiring, default card action, minimum requested More size, no MobTube VIEW receiver")
