#!/bin/sh
# No SDK, network, or connected TV required. Run at repo root.
set -eu
[ "$#" -le 2 ] || { echo "Usage: $0 [tv/dads] [signed.wgt]" >&2; exit 2; }
python3 - "${1:-tv/dads}" "${2:-}" <<'PY'
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
import re
import struct
import stat
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

project, wgt = Path(sys.argv[1]), sys.argv[2]
runtime = {"config.xml", "index.html", "icon.png", "styles.css", "app.js", "modtube-video.js"}
signatures = {"author-signature.xml", "signature1.xml"}
widget = "{http://www.w3.org/ns/widgets}"
tizen = "{http://tizen.org/ns/widgets}"

def require(condition, message):
    if not condition:
        raise ValueError(message)

def manifest(payload):
    root = ET.fromstring(payload)
    require(root.tag == widget + "widget", "wrong root namespace")
    require(re.fullmatch(r"\d+\.\d+\.\d+", root.get("version", "")), "invalid widget version")
    app = root.find(tizen + "application")
    require(app is not None, "no Tizen application entry")
    package = app.get("package", "")
    require(re.fullmatch(r"[A-Za-z0-9]{10}", package), "invalid 10-character package identifier")
    appid = app.get("id", "")
    require(re.fullmatch(re.escape(package) + r"\.[A-Za-z0-9_-]+", appid), "invalid application ID")
    require(app.get("required_version") == "5.5", "target 5.5 for this 2020 TV family")
    profile = root.find(tizen + "profile")
    require(profile is not None and profile.get("name") == "tv-samsung", "not Samsung TV profile")
    def src(tag):
        element = root.find(widget + tag)
        require(element is not None, "missing widget " + tag)
        return pathcheck(element.get("src", ""))
    return appid, root.get("version"), src("content"), src("icon")

def pathcheck(path):
    require(path and not path.startswith("/") and "\\" not in path
            and ":" not in path and all(part not in ("", ".", "..")
                for part in path.split("/")), "invalid local asset path")
    return path

class Assets(HTMLParser):
    refs = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        track = "src" if tag == "script" else "href" if tag == "link" and attrs.get("rel") == "stylesheet" else None
        if track and track in attrs:
            raw = attrs[track]
            parsed = urlsplit(raw)
            require(not parsed.scheme and not parsed.netloc and not parsed.query and not parsed.fragment,
                    "startup JS/CSS must be bundled locally")
            self.refs.append(pathcheck(parsed.path))

def confirm_assets(m, read):
    _, _, entry, icon = m
    png = read(icon)
    require(png[:8] == b"\x89PNG\r\n\x1a\n" and png[12:16] == b"IHDR"
            and len(png) >= 24 and struct.unpack(">II", png[16:24]) == (117, 117),
            "use a 117×117 PNG launcher icon")
    parser = Assets()
    parser.refs = []
    parser.feed(read(entry).decode("utf-8"))
    require(parser.refs, "entry page contains no bundled assets")
    directory = PurePosixPath(entry).parent
    for reference in parser.refs:
        read((directory / reference).as_posix())

def source_read(path):
    src = project / path
    require(src.resolve().is_relative_to(project.resolve()) if sys.version_info >= (3, 9)
            else project.resolve() in src.resolve().parents, "asset escapes project")
    return src.read_bytes()

try:
    for name in sorted(runtime):
        require(not (project / name).is_symlink(), "runtime asset must not be a symlink: " + name)
        source_read(name)
    source = manifest(source_read("config.xml"))
    confirm_assets(source, source_read)
    print("Source layout checked:", source[0], source[1])
    if wgt:
        require(Path(wgt).suffix == ".wgt", "expected explicit .wgt, not preview/source zip or APK")
        with ZipFile(wgt) as z:
            names = z.namelist()
            require(len(names) == len(set(names)), "duplicate archive entry")
            require(set(names) == runtime | signatures, "WGT must contain only the six runtime files and two signatures")
            require(sum(x.file_size for x in z.infolist()) <= 4 * 1024 * 1024, "candidate package is unexpectedly large")
            for entry in z.infolist():
                pathcheck(entry.filename)
                require(not stat.S_ISLNK(entry.external_attr >> 16), "archive symlinks are not allowed")
            require(z.testzip() is None, "archive CRC failure")
            for name in sorted(runtime):
                require(z.read(name) == source_read(name), "WGT file differs from tested source: " + name)
            require(manifest(z.read("config.xml")) == source, "package app ID, version or asset paths differ")
            confirm_assets(source, z.read)
            for filename in ("author-signature.xml", "signature1.xml"):
                require(ET.fromstring(z.read(filename)).tag == "{http://www.w3.org/2000/09/xmldsig#}Signature",
                        "missing or malformed " + filename)
        print("WGT layout and signature files present; trust, device eligibility and runtime NOT verified.")
    else:
        print("No WGT supplied; source check only. This does not sign or install anything.")
except (OSError, ValueError, KeyError, ET.ParseError) as error:
    sys.exit("ModTube package check failed: " + str(error))
PY
