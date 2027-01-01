<h1 align="center">🦉 OCloud</h1>

<p align="center"><b>Cloud Evidence Collector</b><br/>
Google Takeout · iCloud backups · photo EXIF · timeline · WhatsApp · KML</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Category-OForensics-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Python%203.8%2B-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Deps-stdlib%20(optional%20Pillow%2C%20exifread)-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/OwlSec-Toolkit-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Version-2.0.0-0a0a0a?style=flat-square&labelColor=b30000"/>
</p>

<p align="center">
  <a href="https://github.com/owlsecx/OCloud/releases/tag/v2.0.0"><b>⬇️ Download v2.0.0</b></a> ·
  <a href="https://owlsec.org"><b>owlsec.org</b></a>
</p>

---

> ⚠️ **AUTHORISED USE ONLY** — Analyse only exports and backups you own or are explicitly authorised to examine. Unauthorised use is illegal.

---

## 📌 Overview

> 🔓 **OCloud is fully open source.** The complete source code is published in this
> repository under the GNU GPL-3.0. Nothing is hidden: read it, build it, audit it.

OCloud is a forensic collector for the data people get back when they export their
digital lives — Google Takeout archives, iCloud backups, photo libraries, WhatsApp
chat exports. It auto-detects the export type, pulls out locations, timelines, device
profiles and EXIF, and writes a structured report. The core is **standard library
only**; `Pillow` / `exifread` are used for richer image metadata when installed.

---

## 💭 Why I built this

Cloud exports are a goldmine in an investigation and a nightmare to go through by hand:
a Takeout archive is a maze of nested JSON, an iCloud backup is opaque, and a WhatsApp
export is just a wall of text until someone parses it. I kept writing throwaway scripts
for each format and never keeping them, so OCloud is me finally sitting down and building
the collector I wish I'd had — point it at whatever someone handed me, let it figure out
what the export actually is, and get back locations, a timeline and a device picture I
can put in a report. The zip-slip / zip-bomb guards are there because you do *not* unpack
an untrusted archive naively, and the stdlib-only core means I can run it on an evidence
workstation that isn't allowed to touch the internet.

---

## ✨ Features

- **Google Takeout analyser** — location history, activity, services.
- **iCloud backup analyser** — backup contents and artefacts.
- **Photo EXIF analyser** — camera, timestamps, GPS from images.
- **Timeline builder** — unify events into a single chronology, all times in one form (UTC where the export knows it).
- **Device profiler** — reconstruct device details from the export.
- **WhatsApp chat export parser** — participants, messages, media references.
- **KML / GPS export** — turn recovered locations into a KML track.
- **Cloud-export auto-detect** — classify an unknown export path.
- **Safe ZIP handling** — nothing is unpacked to disk, a member is read up to 300 MB; what is left out is named.
- **Report export** (JSON, text, CSV, self-contained HTML page) and an interactive TUI.

---

## ⚙️ Requirements

- **Linux**
- Prebuilt binary: no Python needed
- From source: Python 3.8+ (standard library only)
- Optional: `pip install Pillow exifread` for richer photo EXIF (or `pip install ".[exif]"`)

---

## 📥 Install / Download

**Prebuilt Linux x86-64 binary** — download `OCloud` from the
[v2.0.0 release](https://github.com/owlsecx/OCloud/releases/tag/v2.0.0):

```bash
chmod +x OCloud
./OCloud --help
```

**From source:**

```bash
git clone https://github.com/owlsecx/OCloud.git
cd OCloud
python3 -m ocloud --help        # run in place
pip install .                  # or install the `ocloud` command
```

---

## 🚀 Usage

```bash
OCloud                                      # interactive menu
OCloud --google   takeout.zip -o report.json    # Google Takeout
OCloud --icloud   /path/to/backup               # iCloud backup
OCloud --photos   /path/to/images               # photo EXIF
OCloud --whatsapp chat.txt                      # WhatsApp export
OCloud --devices  /path/to/export               # IMEI, MAC, phone numbers, accounts
OCloud --google   takeout.zip --html report.html    # one self-contained page
OCloud --detect   /path/to/export               # auto-detect export type
OCloud --version
```

`--help` lists every option.

---

## 🗂️ Project layout

A Python package (`ocloud/`), standard library only:

```
LICENSE
README.md
pyproject.toml
.gitignore
OCloud.desktop
ocloud/
ocloud/__init__.py
ocloud/__main__.py
ocloud/banner.py
ocloud/cloud_export_auto_detect.py
ocloud/colors.py
ocloud/device_profiler.py
ocloud/entry_point.py
ocloud/google_takeout_analyser.py
ocloud/help.py
ocloud/helpers.py
ocloud/htmlkit.py
ocloud/icloud_backup_analyser.py
ocloud/identity.py
ocloud/interrupt.py
ocloud/kml_gps_export.py
ocloud/main_menu.py
ocloud/module_device_profiler.py
ocloud/module_google_takeout.py
ocloud/module_icloud.py
ocloud/module_photo_evidence.py
ocloud/module_timeline.py
ocloud/module_whatsapp_kml_autodetect.py
ocloud/page.py
ocloud/photo_exif_analyser.py
ocloud/report_export.py
ocloud/safe_zip.py
ocloud/timeline_builder.py
ocloud/whatsapp_chat_export_parser.py
ocloud/when.py
```

---

## 🔍 Transparency

OCloud is fully open source: the complete code is in this repository, so you can read
exactly what it does. **No telemetry, no analytics, no licence check-in.** It uses only the Python standard library.
Verify it yourself — read the source.

Release signing, GPL compliance and vulnerability reporting:
[**TRUST.md**](https://github.com/owlsecx/owl-os/blob/main/TRUST.md)

---

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/OCloud/issues). Pull requests are welcome.

---

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

🔗 [owlsec.org](https://owlsec.org)

---

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC

Released under the [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
