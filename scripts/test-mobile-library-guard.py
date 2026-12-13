"""Test the production MobTube library parser/guard with a local org.json jar."""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MOBILE = ROOT / "mobtube/overlay/src/stmobile/java/com/liskovsoft/smartyoutubetv2/tv/mobile"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("json_jar", type=Path, help="locally available org.json implementation jar")
args = parser.parse_args()
sources = [(MOBILE / filename).read_text() for filename in ("MobileLibraryRecords.java", "WatchLink.java")]
imports = sorted({line for source in sources for line in source.splitlines() if line.startswith("import ")})
methods = "\n".join("\n".join(line for line in source.splitlines() if not line.startswith(("import ", "package ")))
                    for source in sources)
activity = (MOBILE / "MobileActivity.java").read_text()
write_path = activity.split("private boolean remember(", 1)[1].split("@Override", 1)[0]
assert "catch (ClassCastException unreadable)" in write_path
assert write_path.count("library.edit()") == 1
assert write_path.index("if (updated == null) return false;") < write_path.index("library.edit()")
assert 'if (!remember("saved", video, saved))' in activity
assert 'remember("recent", video, false);' in activity
fixture = r'''class LibraryGuardHost {
    static final String A = "aqz-KE-bpKQ", B = "abcdefghijk";
    static final MobileLibraryRecords.Entry NEW = new MobileLibraryRecords.Entry(B, "New", "Second");
    static void check(boolean result, String message) {
        if (!result) throw new AssertionError(message);
    }
    static void blocked(String old) {
        for (boolean remove : new boolean[]{false, true}) {
            String after = old;
            String update = MobileLibraryRecords.mutate(old, NEW, remove);
            if (update != null) after = update;
            check(update == null && java.util.Objects.equals(after, old), "unreadable state was modified");
        }
    }
    public static void main(String[] args) {
        String entry = "{\"id\":\"" + A + "\",\"title\":\"First\",\"meta\":\"Original\"}";
        String original = "[" + entry + "]";
        blocked(null);
        blocked("[" + entry);
        blocked(original + "[]");
        blocked("/* leading other data */" + original);
        blocked(original + " /* trailing other data */");
        blocked("{}");
        blocked("null");
        blocked(original + (char) 0);
        blocked("[" + entry + "," + entry + "]");
        blocked("[{\"id\":\"" + A + "\",\"futureField\":\"retain me\"}]");
        blocked("[{\"id\":\"" + A + "\",\"title\":\"" + "x".repeat(257) + "\"}]");
        blocked(" ".repeat(256 * 1024) + original);
        blocked("[" + String.join(",", java.util.Collections.nCopies(81, entry)) + "]");
        blocked("[" + entry + ",null]");
        blocked("[{\"id\":\"invalid\"}]");
        blocked("[{\"id\":\"" + A + "\",\"title\":1}]");
        blocked("[{\"id\":\"" + A + "\",\"meta\":false}]");
        check(MobileLibraryRecords.decode("[" + entry + ",null]").size() == 1, "read-only salvage regressed");
        check(MobileLibraryRecords.decode("[" + entry).isEmpty(), "unreadable display must not crash");
        String saved = MobileLibraryRecords.mutate(" " + original + "\n", NEW, false);
        check(saved != null && MobileLibraryRecords.decode(saved).size() == 2
              && MobileLibraryRecords.decode(saved).get(0).id.equals(B)
              && MobileLibraryRecords.decode(saved).get(1).title.equals("First"), "normal save failed");
        String removed = MobileLibraryRecords.mutate(saved, NEW, true);
        check(removed != null && MobileLibraryRecords.decode(removed).size() == 1
              && MobileLibraryRecords.decode(removed).get(0).id.equals(A), "normal remove failed");
        check(MobileLibraryRecords.decode(MobileLibraryRecords.mutate("[]", NEW, false)).size() == 1,
              "fresh Saved should work");
        MobileLibraryRecords.Entry blank = new MobileLibraryRecords.Entry(A, "", "");
        String merged = MobileLibraryRecords.mutate(original, blank, false);
        check(MobileLibraryRecords.decode(merged).get(0).title.equals("First"), "title retention broke");
        System.out.println("PASS: unreadable save/remove fail closed; valid save/remove, read-only salvage, and metadata retained");
    }
}
'''
with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "LibraryGuardHost.java"
    source.write_text("\n".join(imports) + "\n" + fixture + "\n" + methods)
    subprocess.run(["java", "--class-path", str(args.json_jar.resolve()), str(source)],
                   timeout=25, check=True)
