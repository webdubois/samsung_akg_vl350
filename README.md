# Samsung AKG VL350 / VL550 — native Spotify Connect research

Community-maintained, evidence-first notes on the loss of native Spotify Connect on the Samsung AKG VL350 and VL550. **No native fix has been demonstrated.** Not affiliated with or endorsed by Samsung, AKG or Spotify.

## Status at a glance (December 2026)

- **March 2026 issue:** VL350 and VL550 owners report native Spotify Connect disappeared around March 2026 ([Samsung Community thread](https://eu.community.samsung.com/t5/audio-video/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/m-p/14765711/highlight/true)). Reports document symptoms and timing, not a confirmed service change.
- **Tested VL350:** `WAH-VL350`, firmware `VL350WWB-1005.1`, Tizen 3.0. Never observed advertising `_spotify-connect._tcp` across normal boots, a verified WAN block, re-provisioning, a `gpm` block or an extended online baseline; positive controls advertised. Spotify appeared in the content-provider catalogue, but SmartThings Services showed only TuneIn.
- **Root cause open:** vendor retirement, a missing/failing receiver, cloud/config or account gating, clock/TLS and interface/mDNS state remain hypotheses. Firmware analysis is blocked; no firmware was modified or flashed.
- **Release grouping:** Samsung's [open-source listing](https://opensource.samsung.com/uploadList?menuItem=tv_n_video) groups VL350 with **HW-N950, HW-Q90R, HW-Q80R and HW-Q70R**; **VL550 is not listed there**. The confirmed image is `TIZEN-3.0-HawkA-2017-VL-MP-HawkA-RELEASE_20180420.1` (Tizen 3.0) despite the `18_AV_HawkA_Tizen4.0` folder label.

## Start here

- **[FINDINGS.md](FINDINGS.md)** — observations vs conditional inferences, hypotheses and what would discriminate between them.
- **[SOURCE_RELEASE.md](SOURCE_RELEASE.md)** — Samsung open-source listing and firmware release identity, owner reports, reproducibility and licensing.
- **[spotify_investigation.md](spotify_investigation.md)** — primary report: device observations, network experiments, firmware analysis and scope.

### Report index

- [review/archive_scan_summary.md](review/archive_scan_summary.md) · [review/archive_inventory.tsv](review/archive_inventory.tsv) — archive scan summary and coverage.
- [review/discovery.md](review/discovery.md) — systemd/ConnMan/dnsmasq source review.
- [review/multicast.md](review/multicast.md) — wireless multicast, mDNS and suspend review.
- [review/hardware.md](review/hardware.md) — Hawk-A/SDP1412 kernel review.
- [review/product-profiles.md](review/product-profiles.md) — product profiles and missing dependencies.
- [review/next-test.md](review/next-test.md) — read-only WAM comparison and vendor ask.
- [review/deferred-investigations.md](review/deferred-investigations.md) — gated backlog D-01 to D-10.
- [tools/scan_archives.py](tools/scan_archives.py) — read-only archive inventory/pattern scanner.

## Open requests

- **Soundbar owners (HW-N950, HW-Q90R, HW-Q80R, HW-Q70R):** these share the Samsung open-source listing group with the VL350. Please report whether native Spotify Connect still works, previously worked, or is also missing, with model, firmware, region and timing. [Open a device report](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=device-report.yml).
- **VL350 and VL550 owners (especially working VL350 units):** redacted reports from silent units and, especially, from VL350s where native Spotify Connect still works would help distinguish model, firmware, region and account state. The VL550 is not listed in that open-source group and no VL550 firmware was analysed here. [Open a device report](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=device-report.yml).
- **Technical findings:** redacted, reproducible, read-only results only. [Open a technical investigation](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=technical-investigation.yml).
- **Vendor responses:** public-safe summaries of Samsung/Spotify statements. [Open a vendor response](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=vendor-response.yml).

## Known external workarounds

These workarounds use an external Spotify Connect receiver. The speaker’s built-in Connect functionality remains unresolved.

- **Music Assistant over DLNA:** Add the Samsung speaker as a DLNA player in [Music Assistant](https://www.music-assistant.io/) and enable the Spotify Connect plugin for that player. Select the resulting device in Spotify. Music Assistant receives the stream and forwards the audio to the speaker over DLNA, without an AUX cable.
- **External receiver over AUX:** Owners report success with a [WiiM Mini](https://community.smartthings.com/t/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/308656/21) or a [Raspberry Pi running Spotify Soloist](https://community.smartthings.com/t/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/308656/22) connected to the speaker’s AUX input.

## Ground rules, limitations and licensing

Redacted summaries only: no LAN addresses, MACs, serials, UDNs, account/device IDs, tokens, credentials, raw logs or raw captures. Read-only by default; no firmware modification/flashing; do not connect to the unidentified `SERVICE` connector; one awake unit at a time. See [CONTRIBUTING.md](CONTRIBUTING.md) and [review/deferred-investigations.md](review/deferred-investigations.md).

Findings are point-in-time and scoped to the tested unit, firmware, LAN and sessions; source reviews are source-only and archive scans are capped. Owner reports are unverified. See [FINDINGS.md](FINDINGS.md#limitations).

Original documentation is **CC0 1.0** ([LICENSE](LICENSE)); third-party source archives, vendor firmware, manuals and external references retain their own licences and rights. See [SOURCE_RELEASE.md](SOURCE_RELEASE.md#5-attribution-and-licensing).
