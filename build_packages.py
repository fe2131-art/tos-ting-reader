#!/usr/bin/env python3
"""Rebuild the ting-reader TOS packages deterministically into dist/."""
import gzip, hashlib, io, json, re, tarfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent
KEY = 'ting-reader'; APP_ID = 'ting-reader-fe2131art'; VERSION = '2.0.8'
HOST_PORT = 19531; PUBLISHER = 'fe2131-art'
HELP_URL = 'https://github.com/dqsq2e2/ting-reader'; OFFICIAL_URL = 'https://github.com/dqsq2e2/ting-reader'
CATEGORY = 'Utilities'
PLATFORMS = ("x86_64", "aarch64")
DISCLOSURE = " Privacy policy: this package stores all application data only in its TOS data folder on this NAS. The packager collects no personal data. Retention period: data is retained only until the user deletes it in the application or uninstalls with data deletion; nothing is retained by the packager. User rights: users can access, correct and delete all of their data at any time through the application and the NAS file manager. Deletion channel: delete the data in the application, remove the app data folder in the NAS file manager, or uninstall with data deletion. Third-party sharing: no data is shared with third parties except as stated in the third-party API disclosure below, and the data actually sent at runtime is limited to what that disclosure states. Security measures: keep the NAS and this application updated, protect the NAS account with a strong password, and use the application on a trusted network as described above. Privacy policy URL: https://github.com/fe2131-art/tos-ting-reader#privacy-policy Licence: packaged unmodified from the official upstream Docker image under the AGPL-3.0 licence; the full licence text and attribution are in the public source repository https://github.com/fe2131-art/tos-ting-reader (upstream-LICENSE.txt) and all trademarks belong to their owners. Third-party API disclosure: (1) Plugin store catalogue: when the administrator opens the plugin store, the server sends GET https://www.tingreader.cn/api/plugins (China, the upstream project's site) with no data attached, and receives the list of installable plugins as JSON. The bundled plugin-store package itself is root-only readable in the image (mode 600), so under the non-root user (1000:1000) this package runs with, the store plugin does not install and the catalogue is not reachable until the owner installs the store plugin manually; the core audiobook features are unaffected. (2) Update check: only when the administrator runs the update check in the system settings, the server sends GET https://www.tingreader.cn/api/fpk/docker?fresh=1 with no data attached. (3) Plugin downloads: a plugin's download URL comes from the store catalogue, so the download host is not fixed; downloads are plain GETs with no data sent. (4) Metadata scraping: only when the administrator installs and configures a metadata plugin and selects scraping sources in the library settings, and only when a library is scanned; the request sends only the search terms (book title, author, narrator and similar) to the scraping source the administrator selected, and the reply is public book metadata (title, author, narrator, synopsis, tags). No scraping source is configured in this package, so no scraping request is sent until the owner sets one up, and the specific source sites depend on the plugins installed, so they cannot be listed here. A plugin store file (.tr) is bundled into the image at build time. (5) WebDAV remote storage: only if the owner adds a WebDAV library (for example Alist or PikPak); the server then reads audio files from the owner's own WebDAV server. No WebDAV library is configured in this package. (6) Stream (.strm) files: the server answers with a redirect and the listener's own browser or player connects directly to the HTTP(S) source written in the file; the server does not fetch that audio itself. (7) Multi-device playback sync, OPDS serving and server-side transcoding (ffmpeg/ffprobe, bundled in the image) all run locally on the NAS. The connection to the server itself is plain HTTP on the trusted LAN. No analytics or telemetry calls were found in the upstream source. This package is not affiliated with or endorsed by the Ting Reader project."
def config_ini(platform):
    cfg = {"id": APP_ID, "icon": f"/images/icons/{APP_ID}.svg",
        "publisher": PUBLISHER, "path": "http://${ip}:%d" % HOST_PORT,
        "exec": True, "open_path": True, "resize": True, "maxmin": True,
        "width": 0, "height": 0, "help": HELP_URL, "version": VERSION,
        "beta": False, "low_version": "TOS7.0", "category": [CATEGORY],
        "depend": ["DockerEngine"], "relation": ["docker", "DockerEngine"],
        "platform": platform, "official": OFFICIAL_URL,
        "application_type": "docker", "system_id": "", "package": "",
        "compose_project": APP_ID, "user": APP_ID,
        "allow_open_in_mobile": False}
    return json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"
def inject(lang):
    block = DISCLOSURE.replace('"', "'")
    out = []
    for line in lang.splitlines():
        m = re.match(r'^(\s*descript\s*=\s*")(.*)("\s*)$', line)
        if m and "Privacy policy:" not in m.group(2):
            line = m.group(1) + m.group(2) + block + m.group(3)
        else:
            m2 = re.match(r"^(\s*descript\s*=\s*)(\S.*)$", line)
            if m2 and "Privacy policy:" not in m2.group(2):
                line = m2.group(1) + m2.group(2) + block
        out.append(line)
    return "\n".join(out) + ("\n" if lang.endswith("\n") else "")
def render_files(platform):
    src = ROOT / "src" / KEY
    lang = (src / f"{KEY}.lang").read_text(encoding="utf-8")
    assert "__PUBLISHER__" in lang
    lang = inject(lang).replace("__PUBLISHER__", PUBLISHER)
    compose = (src / "docker-compose.yml").read_text(encoding="utf-8")
    assert "__APP_ID__" in compose
    compose = compose.replace("__APP_ID__", APP_ID)
    icon = (src / f"{KEY}.svg").read_bytes()
    return {"config.ini": config_ini(platform), f"{APP_ID}.lang": lang,
            f"{APP_ID}.svg": icon, "docker-compose.yml": compose}
def write_tar(tar_path, files):
    with open(tar_path, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w") as tar:
                for name in sorted(files):
                    data = files[name]
                    if isinstance(data, str):
                        data = data.encode("utf-8")
                    info = tarfile.TarInfo(name)
                    info.size = len(data); info.mtime = 0
                    info.uid = info.gid = 0
                    info.uname = info.gname = ""; info.mode = 0o644
                    tar.addfile(info, io.BytesIO(data))
def main():
    for platform in PLATFORMS:
        out = ROOT / "dist" / platform
        out.mkdir(parents=True, exist_ok=True)
        tar_path = out / f"{KEY}_{platform}.tar.gz"
        write_tar(tar_path, render_files(platform))
        print(tar_path, hashlib.sha256(tar_path.read_bytes()).hexdigest())
if __name__ == "__main__":
    main()
