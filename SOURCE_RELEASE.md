# Sources, release identity and reproducibility

This document separates **Samsung's open-source release listing and official
links**, **user-reported sources**, and **this project's measurements**. It adds
no new live or network work. See [FINDINGS.md](FINDINGS.md) for evidence grading
and [README.md](README.md) for the hub.

## 1. Samsung open-source release listing

**Primary source:** <https://opensource.samsung.com/uploadList?menuItem=tv_n_video> — search `VL350` / `18_AV_HawkA_Tizen4.0`.

- Samsung responded to the maintainer's request about this listing.
- The maintainer observed the same listing grouping **VL350, HW-N950, HW-Q90R,
  HW-Q80R and HW-Q70R** together.
- **VL550 is not listed there.** No VL550 firmware package has been analysed in
  this repository; VL550 mentions come from owner reports only. Do not assume
  the VL550 shares the VL350 build, package or integration.

| Listed in the VL350 open-source group | Not listed |
|---|---|
| VL350, HW-N950, HW-Q90R, HW-Q80R, HW-Q70R | VL550 |

### Folder label vs confirmed image

The source folder is labelled `18_AV_HawkA_Tizen4.0`, but the confirmed image
string in the official firmware package is
**`TIZEN-3.0-HawkA-2017-VL-MP-HawkA-RELEASE_20180420.1`** — **Tizen 3.0**, not
Tizen 4.0. The device also reports platform `tizen30`. Do not infer Tizen 4.0
from the folder name.

## 2. Official Samsung support page and release measurements

| Item | Value |
|---|---|
| Device under test | Samsung VL350 / `WAH-VL350` |
| Firmware reported by device | `VL350WWB-1005.1` |
| Platform / protocol reported | `tizen30` / `2.3` |
| Samsung UK VL350 support page | <https://www.samsung.com/uk/support/model/VL350/XE/> |
| Firmware listed there | `WAM-HKA17WWC.zip`, `Upgrade File (USB type)`, version `1005.1`, listed modification date 12 May 2018, listed size approximately 405.31 MB |

The support page is a VL350 page and also links VL350 manuals. Firmware package
measurements of the local copy:

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `WAM-HKA17WWC.zip` | 424,995,147 | `e084891951a9deee44490282108d5f147ecc55a73dae57a0dc43c13a8ec93436` |
| Extracted `image/upgrade.msd` | 424,926,033 | `5a84740be407f8de1e7d49346547234378083df946e019c02802d21013f56340` |

Package metadata (`image/info.txt`) records upgrade type USB, version 1005.1,
model string `WAM-HKA17WWC`, image
`TIZEN-3.0-HawkA-2017-VL-MP-HawkA-RELEASE_20180420.1`, gendate `20180420`, and
release name `SWU-OU_WAM-HKA17WWC-01005-180420-Release`. Offline firmware
analysis remains blocked; details and limits are in
[spotify_investigation.md](spotify_investigation.md) §§5–7. These are
measurements of the local package, not proof of the speaker's runtime state.

### Manual reference

The [manual mirror](https://manualsdump.com/en/manuals/samsung-vl350-xe-vl550-xe-vl351-xe-vl551-xe/369169/10)
is a third-party copy of the family manual. It describes the rear `SERVICE` jack
as for firmware updates by a service engineer, but is not an official Samsung
URL and does not establish that `SERVICE` is a standard USB device port. Its
connector type, pinout, voltage and enumeration behaviour remain unverified; do
not connect equipment to it before identifying the interface physically and
from documentation.

## 3. User-reported and community sources

| Source | What it contributes | What it does **not** establish |
|---|---|---|
| [Samsung Community thread](https://eu.community.samsung.com/t5/audio-video/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/m-p/14765711/highlight/true) | VL350 and VL550 owners report native Spotify Connect disappearing around March 2026; documents symptoms and approximate timing. | A confirmed Samsung or Spotify service change, root cause or fix. Individual posts are unverified. |
| [SmartThings Community post 21](https://community.smartthings.com/t/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/308656/21) and [post 22](https://community.smartthings.com/t/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/308656/22) | Owner-reported non-native fallbacks: a **WiiM Mini** and a **Raspberry Pi running Soloist**, both feeding the speaker via **AUX**. | A native Spotify Connect repair. DLNA or UPnP alone is not a Spotify workaround. |
| [Spotify technical requirements](https://developer.spotify.com/business/documentation/commercial-hardware/implementation/requirements/technical) | Current partner benchmark: ZeroConf discovery must always be active while the target device is running. | What the legacy VL350 integration was required or able to do, or why it is silent now. |

Keep these categories separate: owner fallbacks replace the streaming source;
they do not restore the embedded receiver.

## 4. Reproducibility requirements

Use [CONTRIBUTING.md](CONTRIBUTING.md) and the issue forms:
[device report](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=device-report.yml),
[technical investigation](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=technical-investigation.yml),
[vendor response](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=vendor-response.yml).

### Device and discovery reports

- Exact model (VL350, VL550, or one of HW-N950/HW-Q90R/HW-Q80R/HW-Q70R),
  firmware build, platform/protocol if known, region/build `ZF` if known, and
  whether the unit is stock.
- Date/time in UTC, boot-relative timing, one awake unit at a time, high-level
  LAN setup (single router, mesh, VLAN/IoT subnet), and whether a positive-control
  Spotify Connect device worked in the same window.
- Method, commands, tool versions and observed outcome (HTTP status, timeout or
  error class). **Redacted summaries only:** no LAN addresses, MACs, serials,
  UDNs, account/device IDs, certificates, tokens, raw logs, raw captures or raw
  payload dumps. Use unit pseudonyms and `<SPEAKER_IP>`/`<redacted>` placeholders.
- State limits: a query seen in a capture does not prove delivery to the
  speaker; absence of a DNS query or log line is not proof of no attempt.
- Never guess at or connect to an unidentified `SERVICE` connector; never
  modify, repack or flash firmware.

### Archive and source scans

Run from the project root with Python 3 and `7z` available:

```sh
python3 tools/scan_archives.py --root 18_AV_HawkA_Tizen4.0 --out review
```

The script opens originals read-only, does not execute vendor code, and bounds
work with default caps: per-member content 256 MiB, nested archives 64 MiB and
depth 2, RPM decompressed payload 512 MiB, 300 s per 7z batch, 20,000
by-member rows. It writes `archive_inventory.tsv` (including each archive's
SHA-256 and coverage) and `archive_scan_summary.md`, plus the local-only,
git-ignored `pattern_hits_by_member.tsv` (which contains source snippets and must
not be published). Cite the archive SHA-256 and note that results are
byte-wise/capped evidence of presence, not proof that a binary or service is
installed on a device. Inspect `git status` before staging any regenerated
public aggregate.

### Firmware and source claims

Record the source URL/file, date accessed, file size and SHA-256; state whether
a claim is an official Samsung statement, a package measurement, a user report
or this project's inference. Do not redistribute vendor firmware, manuals or
raw captures.

## 5. Attribution and licensing

- **Project documentation and original analysis:** CC0 1.0 Universal
  ([LICENSE](LICENSE)), provided “as is”, without warranty. Citing the report and
  evidence hash is encouraged so others can verify a claim.
- **Third-party source archives** in `18_AV_HawkA_Tizen4.0/` retain their own
  licences (for example GPL and other upstream licences); CC0 does not apply.
  Keep notices intact and do not redistribute vendor/proprietary archives
  without permission.
- **Vendor firmware, manuals and raw captures** remain the property of their
  respective owners; they are local evidence, not CC0 material, and should not
  be uploaded to issues or redistributed. External references keep their own
  terms.
- **Trademarks:** Samsung, AKG and Spotify names are used descriptively only;
  this project is not affiliated with or endorsed by them.

## 6. Limitations

- The local archive set is partial and TV-platform-flavoured, with no built
  rootfs, binaries, generated units or undefined build macros; it cannot prove
  what `VL350WWB-1005.1` shipped. The folder label `Tizen4.0` is not evidence of
  a Tizen 4.0 image; the confirmed image string is Tizen 3.0.
- Scans are byte-wise ASCII and capped; encrypted, obfuscated, UTF-16LE or
  over-cap content may be missed. Negative hits are scoped to the archives
  scanned.
- Live observations are point-in-time and scoped to the tested VL350; raw
  captures are private and cloud payloads are encrypted.
- Owner reports (including VL550 and soundbar reports) are unverified
  symptoms/timing and do not establish a service change or fix. VL550 is not
  listed in the Samsung open-source group and no VL550 firmware was analysed.
