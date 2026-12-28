# Findings — VL350 / VL550 native Spotify Connect

This is the evidence synthesis for the repository. It separates what was
observed from what is inferred from source code and what remains a hypothesis.
It adds no new live or network work. See [SOURCE_RELEASE.md](SOURCE_RELEASE.md)
for release identity and [spotify_investigation.md](spotify_investigation.md)
for the primary report.

## Confidence labels

- **Observed** — directly recorded in captures, device responses, file
  measurements or source files. Scope is stated; observations are point-in-time
  and do not by themselves prove a cause.
- **Supported (conditional)** — follows from cited source or documentation, but
  depends on an unverified assumption such as the shipped build matching a
  packaging spec.
- **Hypothesis** — plausible explanation not yet demonstrated.
- **Not supported / excluded as sole explanation** — evidence argues against it
  as a complete explanation.

## Bottom line

VL350 and VL550 owners report native Spotify Connect disappearing around March
2026; those reports document symptoms and timing only. The tested VL350
(`WAH-VL350`, firmware `VL350WWB-1005.1`, platform `tizen30`) did not advertise
`_spotify-connect._tcp` in any observed session, while positive controls on the
same LAN did. It retained network access, Samsung cloud/time/IoT exchanges and a
content-provider catalogue that included Spotify, yet SmartThings Services
showed only TuneIn when checked. Blocking `gpm.samsungqbe.com` did not restore
discovery; a verified full WAN block did not either, but also blocked time sync.
Offline firmware analysis is blocked. **The root
cause remains open**; server-side retirement, a missing/disabled/failing
receiver, and cloud/config or account gating are all consistent with the
evidence so far.

## Observed (high confidence within the stated scope)

| Finding | Scope and caveats | Source |
|---|---|---|
| No `_spotify-connect._tcp` advertisement from the tested VL350 during normal boots, a verified WAN-blocked boot, SmartThings re-provisioning, a `gpm`-blocked boot, or an extended online baseline. | Tested unit, firmware `VL350WWB-1005.1`, LAN and sessions only. In the discovery capture the speaker sent no mDNS; seeing queries and control responses does not prove the queries reached the speaker. | [spotify_investigation.md](spotify_investigation.md) §§2.2, 9 |
| Positive controls worked: a third-party speaker advertised `_spotify-connect._tcp`; Music Assistant also announced a Connect service on the LAN. | Confirms the capture/browse setup could see advertisers; does not identify the VL350 fault. | [spotify_investigation.md](spotify_investigation.md) §§2.2, 9 |
| Spotify (provider ID 1) appeared in the speaker's content-provider catalogue alongside Deezer, BugsMusic, MelOn and TuneIn; `signinstatus=0` was reported for all five. | The response body was readable in frame 207 despite an `Encoding: aes128` header. `signinstatus` semantics are unestablished; catalogue presence is not proof the Connect receiver exists, is enabled, signed in, functional or supported. | [spotify_investigation.md](spotify_investigation.md) §2.1 |
| SmartThings Services showed only TuneIn when checked successfully. | Separate observation from the older catalogue capture; app display is not a full capability list. | [spotify_investigation.md](spotify_investigation.md) §§2.1, 9 |
| The speaker exchanged data with Samsung services (including time sync, CDN, IoT and `gpm`) and worked on the LAN. A `gpm.samsungqbe.com` DNS override to `NXDOMAIN` did not restore discovery while Samsung time sync and IoT still worked. | Encrypted exchanges reveal reachability/ordering, not server decisions. A successful live `gpm` response on each boot is unnecessary for silence. | [spotify_investigation.md](spotify_investigation.md) §9 |
| A verified full WAN block did not restore discovery. | The block also stopped time sync and public NTP replies, so it conflates time and cloud gating. The earlier failed zone-rule attempt was excluded as a WAN test. | [spotify_investigation.md](spotify_investigation.md) §9 |
| In the extended online baseline, phone Spotify queries began at +4:18 and discovery was already absent; `lcstg1`/`lcprd1` exchanges followed at +5:03 and firmware-update traffic after. `lc` timing varied in other captures. | No `lc` block has been run. The capture does not establish what triggered the update check. | [spotify_investigation.md](spotify_investigation.md) §9 |
| Local API observations: UIC `MainInfo` identified the device; SSDP/UPnP M-SEARCH got no VL350 response; guessed paths returned 404/empty; OCF `/oic/res` was readable but Samsung audio resources returned `4.01 Unauthorized`; TCP/26101 was closed in one scan and no local `sdb` was present. | Negative API results are not evidence of absence. No writes were made to OCF security/ACL resources and no state-changing AVTransport command was issued. | [spotify_investigation.md](spotify_investigation.md) §§2.3–2.4, 3–4 |
| Official firmware package `WAM-HKA17WWC.zip` is version `1005.1`, listed 12 May 2018 at about 405.31 MB. Local measurements: ZIP 424,995,147 bytes, SHA-256 `e0848919…93436`; extracted `upgrade.msd` 424,926,033 bytes, SHA-256 `5a84740b…56340`. Package metadata confirms image `TIZEN-3.0-HawkA-2017-VL-MP-HawkA-RELEASE_20180420.1`. | Tizen 3.0 image despite the `18_AV_HawkA_Tizen4.0` folder label. Offline firmware analysis remains blocked; see [SOURCE_RELEASE.md](SOURCE_RELEASE.md) for full hashes and metadata. | [spotify_investigation.md](spotify_investigation.md) §5 |
| The 105 source archives in `18_AV_HawkA_Tizen4.0/` scanned with 103 ok and 2 partial (intentionally corrupt nested test fixtures). No `spotify`, `_spotify-connect`, `vl350`, `vl550`, `wah-vl` or `wam-hka17` hits; only generic catalogue/context terms. | Capped, byte-wise ASCII scan of source archives; absence here does not prove absence from device firmware or the uninspected application layer. | [review/archive_scan_summary.md](review/archive_scan_summary.md) |
| Both systemd-219 specs compile out `resolved`, `timesyncd`, `networkd` and `timedated` and remove preset enablement. systemd-219-resolved has no mDNS/DNS-SD responder. ConnMan 1.29_07.52+tv has no mDNS; dnsmasq 2.74 as packaged installs no unit/config. No Samsung-named mDNS daemon or Spotify string appears in those trees. | Source-only and conditional on the shipped build matching a spec; no built rootfs or binaries. | [review/discovery.md](review/discovery.md) §§2–7 |
| The Hawk-A kernel tree identifies SDP1412 (dual Cortex-A7), a `ttyS0,115200N8` bootarg and SDP UART driver, but documents no WAM audio board, codec/pinout, SERVICE/Ex-Link connector, or UART mapping for it. | Reference source tree; not proof of the shipped kernel or board wiring. | [review/hardware.md](review/hardware.md) |
| The wireless archive configurations show no active station-mode mDNS-specific RX filter or responder as packaged, and no `WAM`/`HAWKA` build-profile branch exists in the archive set; `NetSpeaker` has zero hits. | Two different driver builds are present and neither is tied to `VL350WWB-1005.1`; device INI/runtime overrides and firmware internals are unknown. | [review/multicast.md](review/multicast.md), [review/product-profiles.md](review/product-profiles.md) |

## Supported, conditional inferences

- **Samsung's open-source listing groups VL350 with HW-N950, HW-Q90R, HW-Q80R
  and HW-Q70R; VL550 is not listed there.** The shared listing does not by
  itself prove identical firmware, hardware or Spotify integration for the
  soundbars or VL550. ([SOURCE_RELEASE.md](SOURCE_RELEASE.md) §1)
- **The Spotify Connect advertiser is outside the reviewed systemd/ConnMan/
  dnsmasq packages.** Those components cannot publish `_spotify-connect._tcp`
  as packaged here. Silence should not be attributed to “resolved mDNS being
  disabled”. If the speaker ever advertised, the advertiser is an application,
  embedded mDNS/Avahi stack or Samsung audio/IoT component not covered by those
  four archives. ([review/discovery.md](review/discovery.md) §§3, 7–8)
- **Samsung time sync is not systemd-timesyncd in these specs.** The observed
  HTTP `/openapi/timesync` path is Samsung-specific; ConnMan NTP is LFD-gated
  unless an external feature macro enables it, and systemd time daemons are
  built out under the specs. The shipped path is unresolved.
  ([review/discovery.md](review/discovery.md) §§4, 5.3)
- **dnsmasq is not a LAN mDNS explanation.** As packaged it installs only a
  binary and a D-Bus policy, with no unit/config and no DNS-SD advertisement
  capability. ([review/discovery.md](review/discovery.md) §6)
- **The archive collection is a partial, TV-flavoured source drop, not a VL350
  package manifest.** No `WAM`/`HAWKA` profile branch exists; several TV flags
  are forced on ARM or hardcoded. Proprietary dependencies and referenced
  services (`net-config`, alarm-manager, wpa_supplicant, BlueZ, D-Bus peers,
  media stack) are absent from the archives, so their device state cannot be
  inferred from source presence or absence.
  ([review/product-profiles.md](review/product-profiles.md))
- **`IP_MROUTE` being off in the reference defconfig does not explain mDNS
  silence.** Local-link multicast does not require multicast routing, and the
  reference config is not proof of the shipped kernel. Likewise, the unset
  `RTC_HCTOSYS` reference config does not prove there is no RTC or a bad clock.
  ([review/deferred-investigations.md](review/deferred-investigations.md) D-03, D-04)

## Open hypotheses

| Hypothesis | Status | What would discriminate |
|---|---|---|
| Vendor-side retirement or server-side disablement of the embedded integration | Open; consistent with March 2026 owner timing reports, not proven by them | Vendor confirmation; a working comparison unit; a server-side flag or config visible only through documented diagnostics. |
| Receiver component missing, disabled, failing to start or exiting early | Open | Documented read-only diagnostics (D-05) and service/process state (D-07); compare receiver startup with clock events. |
| Cloud/config gating by a Samsung endpoint (`lc` pair or another dependency) | Open; `lc` timing is after discovery was already absent in the baseline | Verified `lc`-only block against a fresh extended baseline (D-09); vendor answer. |
| Account, provisioning or region/build state | Open; re-provisioning did not restore discovery in the observed windows | Working-unit diff and region/firmware comparison (D-10); transient announcements between captures remain unobserved. |
| Clock/TLS sensitivity in the receiver | Open; Samsung time sync worked on online boots, but a receiver validating certificates could still fail before/around time sync | Earliest HTTP `Date` headers bracketing the Samsung time exchange, kernel `do_settimeofday` diagnostics if available, documented receiver diagnostics (D-04/D-07). |
| Wireless multicast filtering or power/suspend state | Open; no active mDNS-specific filter is shown in the packaged driver configurations, but shipped driver/INI/runtime state is unknown | Driver identity and device INI diff from documented diagnostics (D-03, D-06); awake-vs-idle comparison with a working control. |

## Not supported, or excluded as a sole explanation

- **“Spotify is absent from the speaker's catalogue”** — Spotify was present in
  the observed catalogue. Catalogue presence still does not prove a Connect
  receiver.
- **“Re-provisioning or blocking `gpm` fixes it”** — tested; discovery remained
  absent in the observed windows.
- **“The verified full WAN block proves a cloud dependency”** — it also blocked
  time sync and public NTP replies, so it cannot isolate one dependency.
- **“systemd-resolved's mDNS is disabled”** — systemd-219-resolved has no mDNS
  responder in this tree, and the specs compile it out.
- **“dnsmasq is advertising/filtering mDNS”** — no such capability or unit
  install is present as packaged.
- **“VL350 and VL550 are the same build”** — not established. The VL550 is not
  listed in Samsung's open-source group and no VL550 firmware was analysed.

## Soundbar comparison request

No soundbar observations are currently in this repository; `hw-q90r` was a
search term in the archive scan and returned no hits. Samsung's open-source
listing groups the VL350 with **HW-N950, HW-Q90R, HW-Q80R and HW-Q70R**.
Reports from owners of these four soundbar models — native Spotify Connect
working, previously working, or also missing — would provide a useful
comparison for discovery behaviour, firmware/region state and timing. Submit a
redacted [device report](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=device-report.yml);
do not assume the soundbars share the VL350 platform or integration.

## Known external workarounds

No native workaround has been verified. Owner-reported non-native fallbacks are
a **WiiM Mini** and a **Raspberry Pi running Soloist**, both feeding the speaker
via **AUX** ([SmartThings Community post 21](https://community.smartthings.com/t/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/308656/21),
[post 22](https://community.smartthings.com/t/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/308656/22)).
They replace the streaming source rather than repairing native Connect. DLNA or
UPnP alone is not a Spotify workaround.

## Limitations

- Observations are point-in-time for one VL350 on one LAN; raw captures are not
  published. Cloud payloads are encrypted, so server decisions are not visible.
- Offline firmware analysis remains blocked; no firmware was modified, repacked
  or flashed, and the SERVICE connector was never connected to a host.
- Source reviews are source-only (no built binaries, generated units or build
  macros); archive scans are capped and byte-wise, so negative hits are scoped.
  The `18_AV_HawkA_Tizen4.0` folder label does not make the confirmed Tizen 3.0
  image a Tizen 4.0 image.
- Owner reports (including VL550 and soundbar reports) document symptoms and
  approximate timing only and do not establish a Samsung or Spotify service
  change. VL550 is not listed in the Samsung open-source group and no VL550
  firmware was analysed.

## Next evidence

The prioritised, gated backlog is
[review/deferred-investigations.md](review/deferred-investigations.md)
(D-01 to D-10). In short: identify the SERVICE connector safely (D-01); obtain
documented read-only diagnostics (D-05); inspect receiver state (D-07);
discriminate clock/time paths (D-04); test `lc` only against a fresh baseline
(D-09); and seek vendor confirmation or a working comparison unit (D-10).
Contribution rules: [CONTRIBUTING.md](CONTRIBUTING.md). Submit via
[device report](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=device-report.yml),
[technical investigation](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=technical-investigation.yml)
or [vendor response](https://github.com/webdubois/samsung_akg_vl350/issues/new?template=vendor-response.yml).
