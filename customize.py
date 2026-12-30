#!/usr/bin/env python3
"""Turn a RustDesk source tree into this app. Usage: customize.py RUSTDESK_FOLDER

Every edit checks that it matched the expected number of times, so if RustDesk's code
changes the build stops with a clear message instead of producing a half-changed app.
"""
import base64, json, re, shutil, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]).resolve()
cfg = json.loads((KIT / "settings.json").read_text(encoding="utf-8"))
NAME, ACCENT = cfg["app_name"], cfg["accent_color"].upper()
SERVER, KEY = cfg["server"].strip(), cfg["server_key"].strip()

if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{1,30}", NAME) or "rustdesk" in NAME.lower():
    sys.exit("app_name: use 2-31 letters, numbers or hyphens, and not 'RustDesk'")
if not re.fullmatch(r"[0-9A-F]{6}", ACCENT):
    sys.exit("accent_color: use 6 hex digits, for example 0F8A6A")
if bool(SERVER) != bool(KEY):
    sys.exit("Fill in both server and server_key, or leave both empty")
if SERVER:
    if not re.fullmatch(r"[A-Za-z0-9.-]+", SERVER):
        sys.exit("server: use only a host name or IP address, for example remote.example.com")
    try:
        ok = len(base64.b64decode(KEY, validate=True)) == 32
    except ValueError:
        ok = False
    if not ok:
        sys.exit("server_key: paste the text of id_ed25519.pub from your server")

# Defaults for a new install. Each one can still be changed in the app's Settings.
SETTINGS = {
    "temporary-password-length": "10",  # RustDesk uses 6
    "allow-remove-wallpaper": "Y",      # less to send, so slow links feel faster
}
DISPLAY = {
    "view_style": "adaptive",           # fit the other screen to the window
    "image_quality": "custom",
    "custom_image_quality": "70",
    "custom-fps": "60",                 # RustDesk uses 30
}
BUILTIN = {"hide-powered-by-me": "Y"}     # no "Powered by RustDesk" link on the home screen


def edit(path, *changes):
    f = SRC / path
    text = f.read_bytes().decode("utf-8")
    crlf = "\r\n" in text               # Git on Windows checks files out with CRLF
    text = text.replace("\r\n", "\n")
    for old, new, times in changes:
        found = text.count(old)
        if found != times:
            sys.exit(f"{path}: expected {times} of {old!r}, found {found}. RustDesk changed; update customize.py")
        text = text.replace(old, new)
    f.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    print("edited", path)


def rust_map(values):
    pairs = ", ".join(f'("{k}".to_owned(), "{v}".to_owned())' for k, v in values.items())
    return f"RwLock::new(HashMap::from([{pairs}]))"


TYPE = "RwLock<HashMap<String, String>> = "
changes = [
    ('RwLock::new("RustDesk".to_owned())', f'RwLock::new("{NAME}".to_owned())', 1),
    (f"DEFAULT_SETTINGS: {TYPE}Default::default()", f"DEFAULT_SETTINGS: {TYPE}{rust_map(SETTINGS)}", 1),
    (f"DEFAULT_DISPLAY_SETTINGS: {TYPE}Default::default()",
     f"DEFAULT_DISPLAY_SETTINGS: {TYPE}{rust_map(DISPLAY)}", 1),
    (f"BUILTIN_SETTINGS: {TYPE}Default::default()", f"BUILTIN_SETTINGS: {TYPE}{rust_map(BUILTIN)}", 1),
]
if SERVER:
    changes += [
        ('RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"]', f'RENDEZVOUS_SERVERS: &[&str] = &["{SERVER}"]', 1),
        ('"OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw="', f'"{KEY}"', 1),
    ]
edit("libs/hbb_common/src/config.rs", *changes)

edit("flutter/lib/common.dart",
     ("accent = Color(0xFF0071FF)", f"accent = Color(0xFF{ACCENT})", 1),
     ("accent50 = Color(0x770071FF)", f"accent50 = Color(0x77{ACCENT})", 1),
     ("accent80 = Color(0xAA0071FF)", f"accent80 = Color(0xAA{ACCENT})", 1),
     ("button = Color(0xFF2C8CFF)", f"button = Color(0xFF{ACCENT})", 1),
     ("idColor = Color(0xFF00B6F0)", f"idColor = Color(0xFF{ACCENT})", 1))

# Remove RustDesk's branding and promotion from the screens.
edit("flutter/lib/desktop/widgets/tabbar_widget.dart",
     ('                              "RustDesk",', f'                              "{NAME}",', 1))
edit("flutter/lib/desktop/pages/connection_page.dart",   # "set up your own server" -> price page
     ("""offstage: !(!_svcStopped.value &&
                stateGlobal.svcStatus.value == SvcStatus.ready &&
                _svcIsUsingPublicServer.value),""", "offstage: true,", 1),
     ('"https://rustdesk.com/pricing"', '"https://www.gnu.org/licenses/agpl-3.0.html"', 1))
edit("flutter/lib/desktop/pages/install_page.dart",      # link to the licence that really applies
     ("'https://rustdesk.com/privacy.html'", "'https://www.gnu.org/licenses/agpl-3.0.html'", 2))
# About page: website link becomes the licence, slogan goes. The copyright line must stay (AGPL-3.0).
edit("flutter/lib/desktop/pages/desktop_setting_page.dart",
     ("launchUrlString('https://rustdesk.com');", "launchUrlString('https://www.gnu.org/licenses/agpl-3.0.html');", 1),
     ("translate('Website'),", "'License: AGPL-3.0',", 1),
     ("translate('Slogan_tip'),", f"'{NAME} is a modified version of RustDesk (2026), free software under AGPL-3.0.',", 1),
     ("color: Color(0xFF2c8cff)", f"color: Color(0xFF{ACCENT})", 1))

# What Windows shows under file Properties. RustDesk's copyright line stays, as its licence requires.
edit("flutter/windows/runner/Runner.rc",
     ('"CompanyName", "Purslane Tech Pte. Ltd."', f'"CompanyName", "{NAME} (unofficial, based on RustDesk)"', 1),
     ('"RustDesk Remote Desktop"', f'"{NAME} Remote Desktop"', 1),
     ('"ProductName", "RustDesk"', f'"ProductName", "{NAME}"', 1),
     ('"rustdesk.exe"', f'"{NAME}.exe"', 1))
for toml in ("Cargo.toml", "libs/portable/Cargo.toml"):
    edit(toml,
         ('ProductName = "RustDesk"', f'ProductName = "{NAME}"', 1),
         ('FileDescription = "RustDesk Remote Desktop"', f'FileDescription = "{NAME} Remote Desktop"', 1),
         ('OriginalFilename = "rustdesk.exe"', f'OriginalFilename = "{NAME}.exe"', 1))

for icon, targets in {
    "icon.ico": ["res/icon.ico", "flutter/windows/runner/resources/app_icon.ico", "flutter/assets/icon.ico"],
    "tray-icon.ico": ["res/tray-icon.ico"],
    "icon.png": ["res/icon.png", "flutter/assets/icon.png"],
}.items():
    for t in targets:
        shutil.copyfile(KIT / "icons" / icon, SRC / t)
print(f"{NAME} is ready to build. Server: {SERVER or 'RustDesk public server'}")
