# Deferred investigations — VL350 Spotify Connect backlog

**Status:** LIVING BACKLOG — **every item below is DEFERRED until device
access** (and, where stated, until its safety/documentation gate is met).
**Last updated:** 28 December 2026 \
**Offline status:** no live device access, network contact, or physical
action was performed for this report.

This is the prioritised later-device-access backlog, consolidating
[`spotify_investigation.md` §11](../spotify_investigation.md),
[`next-test.md`](next-test.md), [`discovery.md`](discovery.md),
[`hardware.md`](hardware.md), [`multicast.md`](multicast.md),
[`product-profiles.md`](product-profiles.md), and the offline archive
scan. Exact procedures/commands remain in their source notes; each item
points to its source.

**In this note:** how to read the gates and privacy rules; completed
evidence vs. unknowns; the P0–P5 deferred backlog (D-01–D-10); a
source-to-item map; and the append-only living log.

## How to read this backlog

- `Deferred until` is a hard gate, not a suggestion.
- Priorities order *preparation and safety gates*, not permission to act:
  P0 gates must be satisfied before any physical connection (D-05/D-06);
  P1 is read-only LAN work on an awake unit; P4 is the only network
  intervention and comes after its online baseline exists.
- Each item states **outcomes → decision logic**, so a null, auth, or
  inconclusive result still has a recorded next step.
- Record outcomes redacted and point-in-time: unit pseudonym (Unit A/B,
  never a serial), firmware build, boot-relative timing, method/status or
  error class. Test one awake unit at a time; never generalise one run to
  the other unit, another boot, firmware build, or region without a
  separate sequential run.

## Privacy and safety — applies to every item

- **Never share:** speaker LAN address, MAC, `user_identifier`, UDN,
  serial, device/account IDs, certificates, tokens, credentials, or raw
  capture/payload dumps. Replace with `<SPEAKER_IP>` / `<redacted>` /
  unit pseudonyms before anything leaves the local machine. Raw captures
  from earlier work are retained locally and stay private.
- **Read-only unless an item explicitly says otherwise:** plain `GET`
  only for the WAM comparison (D-02); no `Set*` methods, no playback,
  pairing, provisioning, or configuration changes. No writes to OCF
  ownership/provisioning/security/ACL resources, no state-changing
  AVTransport commands, no firmware modification/repacking/flashing —
  none of which has been done so far (`spotify_investigation.md` §10).
- **Stop conditions:** if a request needs authentication, an
  interactive/negotiated session, credentials, or any workaround, stop,
  record only the redacted outcome, and do not retry with alternate
  protocols/headers (D-02 source rule, applied throughout).
- **Physical safety gate:** do not connect any equipment to the rear
  `SERVICE` connector — or infer it is USB/UART/Ex-Link — before D-01
  establishes its electrical interface from physical identification and
  documentation. Opening a debug/UART path can itself change behaviour
  (see D-06 note on the SDP debug duplicate).
- **Network interventions** (D-09 only): test speaker only, verify the
  intervention in the capture, leave Samsung time sync and Samsung IoT
  reachable, and remove temporary rules afterwards.

## Previously completed work vs. unknowns

### Completed — evidence already in hand (do not re-derive as unknowns)

| Work | Result preserved | Source |
|---|---|---|
| Live observations, Nov 2026 | VL350 (`WAH-VL350`, `tizen30`, protocol 2.3, firmware `VL350WWB-1005.1`) never observed advertising `_spotify-connect._tcp` during normal boots, a verified WAN-blocked boot, SmartThings re-provisioning, a `gpm.samsungqbe.com` blocked boot, or the extended online `lc` baseline; positive controls (third-party speaker, Music Assistant) did advertise on the same LAN. SmartThings Services showed only TuneIn when checked successfully. | [`spotify_investigation.md` §§1–4, 9](../spotify_investigation.md) |
| Content-provider catalogue, 13 Nov 2026 | Spotify (ID 1) present in the five-entry catalogue alongside Deezer, BugsMusic, MelOn, TuneIn; `signinstatus=0` semantics unestablished. Catalogue presence ≠ Connect receiver present/enabled/functional. | [`spotify_investigation.md` §2.1](../spotify_investigation.md) |
| Local-API probes | SSDP/UPnP no VL350 response; UIC `MainInfo` identified the device; guessed paths 404/empty (not evidence of absence); OCF `/oic/res` readable, Samsung audio resources `4.01 Unauthorized` without identity (not evidence of absence, no writes attempted); TCP 26101 `closed` in one scan; no local `sdb`. | [`spotify_investigation.md` §§2–4](../spotify_investigation.md) |
| Network experiments, 22–24 Nov 2026 | Verified full WAN block did not restore discovery (also blocked time sync — confounded); re-provisioning did not restore it; blocking `gpm` alone left time sync + IoT working yet Spotify still absent; extended online baseline: phone began Spotify queries at +4:18, speaker then exchanged with `lcstg1`/`lcprd1`, then Samsung OTN/`OUITHeaders.dat` — i.e. discovery was already absent *before* the `lc` exchanges on that boot, with variable `lc` timing in other captures. No `lc` block has been run. | [`spotify_investigation.md` §9](../spotify_investigation.md) |
| Firmware package analysis (offline) | Official `WAM-HKA17WWC.zip` v1005.1 measured/hashed; MSD11: 161 header/key combinations (21 keys + 2 candidates × 7 headers) yielded **no** Tizen OUITH signature. Package/model-specific key, different SWU/TEE arrangement, or unrecognised derivation remain open — corruption is *not* established. | [`spotify_investigation.md` §§5–7](../spotify_investigation.md) |
| WAM comparison note (prepared, not run there) | Plain-GET-only procedure, stop rules, and interpretation limits prepared without contacting any device. | [`next-test.md`](next-test.md) |
| Archive pattern scan (offline) | 105 archives in `18_AV_HawkA_Tizen4.0/` (103 ok, 2 partial on intentionally corrupt nested fixtures); **no** `spotify`/`_spotify-connect`, `vl350`, `vl550`, `wah-vl`, or `wam-hka17` hits; hits were generic catalogue context terms only. Scan caps/limits in source — absence here does not prove absence on device. | [`archive_scan_summary.md`](archive_scan_summary.md), [`archive_inventory.tsv`](archive_inventory.tsv), [`pattern_hits_by_member.tsv`](pattern_hits_by_member.tsv) |
| systemd/ConnMan/dnsmasq source review (offline) | In both systemd-219 specs, `resolved`/`timesyncd`/`networkd`/`timedated` are build-disabled and preset-enablement removed (**conditional** on the shipped build matching a spec); resolved-219 has no mDNS/DNS-SD responder at all; ConnMan (1.29_07.52+tv) is an early sysinit DNS-proxy/DHCP stack with **no** mDNS; dnsmasq 2.74 as packaged installs **no** unit/config and cannot advertise DNS-SD. Zero `spotify` hits; no Samsung-named mDNS daemon in these trees. The advertiser, if any, is a component **outside** these four archives. | [`discovery.md`](discovery.md) §§2–8 |
| HawkA kernel source review (offline) | Exact: Hawk-A = SDP1412, dual Cortex-A7, `ttyS0,115200N8` bootargs, SDP v1 UART driver. Negative: the tarball documents **no** WAM audio board/codec/pinout and **no** SERVICE/Ex-Link connector, pin, UART, or voltage. Sibling-SoC audio nodes must not be transferred to SDP1412. | [`hardware.md`](hardware.md) |

### Unknowns — each mapped to a deferred item below

Why the receiver is silent (missing/disabled/startup-failed/gated);
the physical `SERVICE` interface and VL350 hardware revision; whether
Hawk-A/SDP1412 material maps to the VL350 board at all; which systemd
logging variant, ConnMan variant/flags, NTP path, and build macros the
shipped firmware actually used; the receiver's unit/process/log identity;
clock correctness vs. Samsung timesync; whether the `lc` pair gates
discovery; whether a package-specific MSD key or TEE/SWU path exists on
the speaker; and whether vendor server-side retirement explains the
loss (owner reports around March 2026 document symptoms/timing only —
[Samsung Community thread](https://eu.community.samsung.com/t5/audio-video/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/m-p/14765711/highlight/true)).

## Source review note (brief)

Offline source reviews underpinning this backlog, read without executing
vendor code, contacting a device, or exploring vulnerabilities:
[archive scan summary](archive_scan_summary.md) (inventory + capped
pattern scan of `18_AV_HawkA_Tizen4.0/`, scripts/outputs linked there);
[`discovery.md`](discovery.md) (systemd/ConnMan/dnsmasq startup, mDNS,
and time handling — decisive negative: resolved-219 cannot publish mDNS
and the specs compile the network/time daemons out, so silence must not
be attributed to their state); [`hardware.md`](hardware.md) (Hawk-A
kernel exact-vs-generic split — no WAM board or SERVICE pinout in the
tarball); [`product-profiles.md`](product-profiles.md) (product-profile
branches AV/AUDIO/WAM/HawkA vs TV, proprietary/Tizen dependencies, and
referenced-but-missing services — no `WAM`/`HAWKA` build-profile branch,
`AV`/`AUDIO` only in specific specs, TV flags forced on ARM, and zero
NetSpeaker hits in the archives); [`next-test.md`](next-test.md) (prepared
read-only WAM comparison, not run in that note); and the live-evidence
report [`spotify_investigation.md`](../spotify_investigation.md). Negative
string searches prove only that these *archives* lack the component —
not that VL350 firmware lacks Spotify code, which would live in the
uninspected application/content-provider layer.

### DNS-timing caution (libsoup source review) — for D-04/D-09 captures

Source-only, from `18_AV_HawkA_Tizen4.0/libsoup.tar.gz` (same
`TIZEN_3.0/[MAIN2017]/…` prefix): the flag is enabled only inside the
TV-profile block at `packaging/libsoup.spec:92,108`, and
`configure.ac:377-386` defaults it off, so a build must opt in.
When enabled, `libsoup/soup-address.c:115-119, 643-652, 688-730,
771-774, 982-999` implements a **process-local** async hostname cache
in the async resolve path: hits are honoured for 30s (multi-IP) or 60s
(single-IP), but re-resolving an existing entry refreshes its timestamp
and rank — so this is **not a hard TTL**. Scope limits, recorded so
later captures are not misread:

- **No proof** this libsoup build, profile, cache, or client is used by
  any VL350 Samsung-cloud component. Do not equate the absence of a DNS
  query in a capture with the absence of a service, an attempt, or a
  decision — correlate actual connection attempts and timestamps first.
- A process-local cache cannot in itself explain behaviour persisting
  across power loss/reboot, and this unicast-resolved hostname path
  does not handle mDNS advertisement or `_spotify-connect._tcp` queries.
- Likewise, `PulseAudio.tar.gz` (same `TIZEN_3.0/[MAIN2017]/…` prefix)
  carries `--disable-avahi` at `packaging/pulseaudio.spec:242`: that
  only disables Avahi support **in PulseAudio's own build**. It is not
  evidence about a Spotify receiver, Avahi on the VL350, or mDNS
  generally.

## Prioritised backlog — all DEFERRED until device access

### P0 — safety/documentation gate

#### D-01 · Identify the SERVICE connector and hardware revision — DEFERRED

- **Deferred until:** physical access to the unit **and** manual/service
  documentation to compare against. Visual identification only at this
  stage. *Sources:* [`spotify_investigation.md` §11.1, §8](../spotify_investigation.md);
  [`hardware.md` §§2–3](hardware.md);
  [Samsung support page](https://www.samsung.com/uk/support/model/VL350/XE/);
  [manual mirror (SERVICE jack)](https://manualsdump.com/en/manuals/samsung-vl350-xe-vl550-xe-vl351-xe-vl551-xe/369169/10).
- **Question:** connector type, electrical interface/levels, and board
  revision of *this* unit — and whether the Hawk-A/SDP1412 tarball maps
  to the VL350 board at all. Unknowns carried from `hardware.md`: WAM
  audio-board/codec identity, I2S/S/PDIF pins, I2C bus/address, connector
  assignment; whether `ttyS0` console has any relation to the rear jack
  (undocumented); UART address inconsistencies in the tree matter only
  if a documented mapping ever emerges.
- **Outcomes → decision:** interface documented → D-05 may *prepare* a
  read-only log route (still no connection until D-05's own gate is met);
  interface is plain USB-device → D-05 host-enumeration branch; interface
  unknown/undocumented → **stop**: no connection, remains deferred, seek
  service documentation (D-10). Never infer Micro-USB/UART from the
  `SERVICE` label or the “USB type” firmware-package wording.
- **Record:** redacted description/photos metadata only (no serials);
  source document + revision identified.

### P1 — read-only LAN work on one awake unit

#### D-02 · Optional read-only WAM comparison, one unit at a time — DEFERRED

- **Deferred until:** an awake unit on the owner's own LAN, other unit
  untouched. Procedure, request sequence, and stop rules are in
  [`next-test.md` §Commands](next-test.md).
- **Question:** does the plain-GET path answer on VL350, and what does
  its content-provider view report for Spotify vs. TuneIn?
  `GetCpInfo`/`GetCpList` are methods 10/11 in
  [bacl/WAM_API_DOC](https://github.com/bacl/WAM_API_DOC/blob/master/API_Methods.md),
  whose examples use a different path/port for other WAM models — **not
  proven on VL350**.
- **Outcomes → decision:** `GetMainInfo` answers → path works *at that
  moment*, nothing about a Connect receiver; catalogue results →
  catalogue view only (`signinstatus` semantics unestablished; presence
  ≠ receiver present/enabled/signed-in/functional/supported); empty,
  error, auth, or interactive reply → **inconclusive for that method**
  (model/path/port/auth — not evidence for or against receiver support),
  stop per source rules, do not escalate protocols. Either way this item
  cannot close the diagnosis; it feeds D-03/D-07 prioritisation only.
- **Record:** redacted method, HTTP status, timeout/error class per
  request; no addresses/IDs (see Privacy).

#### D-03 · Same-LAN mDNS capture with a working control — DEFERRED

- **Deferred until:** tested unit awake on a LAN where a known-working
  Spotify Connect device is present as positive control, phone picker
  checked in the same window. *Sources:*
  [`next-test.md` follow-up 1](next-test.md);
  [`spotify_investigation.md` §§2.2, 9](../spotify_investigation.md).
- **Multicast driver gate** ([`multicast.md` §§8–9](multicast.md)):
  offline cross-link only (no live/network access; remains deferred).
  Before interpreting any qcacld-vs-ath6kl multicast-filter, mDNS-offload,
  or suspend/power defaults for a unit, identify the shipped driver from
  **documented logs only** (D-05 route; §9 discriminators), and compare
  discovery in a known-awake window against a later naturally-idle window
  in the same capture — **no extra physical tests** (no forced
  suspend/power manipulation). Caveat (§8): source-only archives, device
  INI/runtime overrides unknown, and neither archive ties a driver to
  `VL350WWB-1005.1` — so there is no proof of the shipped driver, INI, or
  that any frames were dropped. Driver unidentified → power/filter branch
  stays inconclusive; awake-only discovery with a still-answering control
  → state-dependent branch (D-05/D-06 logs); silent in both states →
  state-independent explanations favoured.
- **Outcomes → decision:** control advertises, VL350 silent, queries
  seen → consistent with all prior runs; advances only to D-04/D-05
  (local silence confirmed again, cause still open). VL350 advertises →
  capture full TXT/timing redacted, then test picker/Services
  visibility and whether the state persists across a reboot before
  claiming recovery. Known limit, recorded with any result: seeing
  queries + control replies in a capture does not prove multicast was
  delivered to/received by the speaker. Reference-config note (D-04):
  `IP_MROUTE` off in the Hawk-A release defconfig is not a barrier to
  local-link discovery and must not be used to explain silence.

#### D-04 · Clock and time-path discrimination on an online boot — DEFERRED

- **Deferred until:** an online boot that can be captured/observed
  (may share D-03's capture if the same boot is used). *Source:*
  [`discovery.md` §§4, 5.3, 8.4](discovery.md);
  [`product-profiles.md`](product-profiles.md).
- **Question:** is the device clock correct on an online boot, and does
  it use UDP/123 (ConnMan NTP — LFD-gated in the source, unresolved for
  VL350) or only Samsung HTTP `/openapi/timesync` (not systemd)?
  Prior online boots had Samsung time sync working yet no advertisement,
  so a wrong clock alone is not a sufficient explanation — but a
  receiver validating TLS/certificates could still be time-sensitive in
  ways a capture cannot show.
- **Reference-config evidence (config only — not proof about the shipped
  kernel):** in `18_AV_HawkA_Tizen4.0/linux-4.1.10.tgz`,
  `arch/arm/configs/Hawk.A-Tizen_release_defconfig:2378-2380` has
  `RTC_LIB`/`RTC_CLASS=y` but `RTC_HCTOSYS` unset, while
  `drivers/rtc/Kconfig:20-26` describes `RTC_HCTOSYS` as the normal
  RTC→system-clock seeding path on startup/resume. Unset therefore only
  removes that automatic seeding in the reference config — it is
  **not** proof of no RTC hardware, no retained time, or a bad clock
  (userspace/Samsung time sync may set the clock later). Same file at
  `:576,582,602`: `IP_MULTICAST=y`, `IPV6=y`, `IP_MROUTE` off —
  multicast *routing* is not required for local-link discovery, so do
  not attribute mDNS silence to `IP_MROUTE` being off (see also D-03).
- **Source-only clock-path evidence ([`product-profiles.md`](product-profiles.md);
  one kernel path only, not proof of shipped kernel/device state):** in
  `18_AV_HawkA_Tizen4.0/linux-4.1.10.tgz`,
  `kernel/time/timekeeping.c:908-949` `do_settimeofday64` allows only
  task comms `net-config`, `vd-net-config`, `ep-boot-manager`
  (`:928-930`), rejects a strictly earlier requested time
  (`timespec64_compare(ts, &cur_ts) < 0`, `:938-944`; equal allowed),
  and logs green `** do_settimeofday called by :[%s] pid:[%d]
  (UTC)timeval:[Current:%lld Pass:%lld]**` (`:946-947`) vs red
  `ERROR : do_settimeofday was called by - %s -` (`:933,941`). These
  strings distinguish an **attempted non-backward setting** (allowed
  task, requested time ≥ current) from **rejection** (unauthorized task
  or strictly earlier time); they are **not** proof the clock was
  applied, and this is not all possible clock-setting paths.
  `net-config.service` is referenced by non-TV ConnMan
  (`packaging/connman.spec:39`, `src/connman.service.in:3`; TV unit
  omits the `After=`) but is absent from the archives. ConnMan NTP is
  LFD-gated (`connman.spec:145-147`) unless external `%connman_features`
  adds it, and `src/main.c:974-986` gates clock/timeserver init — so do
  not assume `net-config`, `net.netvdconfig`, or `org.tizen.alarm.manager`
  is installed, active, or reached on VL350.
- **Earliest-`Date` clock comparison:** compare the
  earliest available speaker HTTP `Date` header with independent
  capture UTC **before and after** the observed Samsung time exchange,
  plus receiver logs where available (D-05/D-07). The existing frame-207
  match (HTTP `Date` = frame timestamp second, 13 Nov 2026) is **not**
  startup proof — per `spotify_investigation.md` §2.1 it proves neither
  boot time nor clock state at capture; only earliest post-boot headers
  bracketing the Samsung exchange can bound an offset/step. Outcomes:
  `Date` already ≈ capture UTC before any Samsung exchange → clock was
  sane by then (retained RTC / other seeding — mechanism still open);
  `Date` steps to correct only after the Samsung exchange → Samsung is
  the setter and the pre-exchange window stays relevant for a
  TLS-validating receiver; `Date` remains off despite the exchange →
  record persistent offset (no fix attempted here; route to D-07).
- **Kernel-log timing vs receiver startup (only if D-05/D-07 logs
  exist):** record whether any `do_settimeofday` log line
  appears and its timestamp relative to receiver startup/registration.
  Green `** do_settimeofday called by ... [Current:... Pass:...]**` →
  allowed task attempted a non-backward setting; red `ERROR :
  do_settimeofday was called by ...` → rejected call (unauthorized task
  or strictly earlier requested time). Neither line proves the clock was
  applied; no line does not exclude clock changes via other paths. Compare
  log timing against receiver startup and the Samsung time exchange rather
  than treating a green line as proof of a corrected clock.
- **Outcomes → decision:** clock correct + silent → deprioritise pure
  time explanations, proceed D-05/D-07; clock wrong/off → fix is *not*
  attempted here — record and route to D-07 (receiver gating on
  time/TLS) before any config contact; UDP/123 present → ConnMan NTP
  compiled in (feeds D-06 build-variant determination); Samsung-only →
  consistent with specs disabling systemd time. Kernel green log line →
  an allowed non-backward call was attempted (compare timing with receiver
  startup; not proof applied); red error line → rejected call (not proof
  of a clock change or of absence of other paths). Per the DNS-timing
  caution above, absence of a hostname DNS query alone is not evidence
  of no attempt or no service — correlate connection attempts and
  timestamps.

### P2 — documented diagnostics only

#### D-05 · Documented read-only diagnostic / startup logs — DEFERRED

- **Deferred until:** D-01 identifies the interface **and** a documented
  read-only diagnostic or vendor log-export route exists for this model.
  *Sources:* [`spotify_investigation.md` §11.2](../spotify_investigation.md);
  [`next-test.md` follow-up 2](next-test.md);
  [`hardware.md` §3](hardware.md) (exact bootargs/UART/logging paths,
  incl. release-vs-debug differences and the unproven `earlyprintk` /
  `QUIET_PARAM` values — none asserted for the shipped build).
- **Question:** does evidence show the native Spotify receiver starting,
  exiting, being skipped, or never existing as a unit? If D-01 found a
  documented USB device interface, host enumeration/driver binding is
  the *first* check — before any session.
- **Outcomes → decision:** receiver-start/exit/skip lines → D-07 targets
  that exact unit/process/flag; logs show receiver healthy but silent →
  favour gating (account/cloud/config, D-09/D-10) over startup failure;
  **no journal evidence** → weak evidence if the shipped systemd variant
  discards logs (`LogTarget=null` variant, D-06) — record variant before
  interpreting absence; no documented route → item stays deferred, do
  not guess connections (D-01 stop rule).

### P3 — read-only system inspection (only if legitimate access exists)

#### D-06 · Shipped-build inventory: systemd, logging, ConnMan, listeners — DEFERRED

- **Deferred until:** legitimate read-only system access (documented
  shell/SDB/log-export from D-05). Checks are listed in
  [`discovery.md` §8.1, §8.5–8.6](discovery.md).
- **Resolves (all currently conditional):** whether
  `resolved`/`timesyncd`/`networkd`/`timedated` binaries exist on the
  device; which `system.conf`/`journald.conf` logging variant shipped;
  which ConnMan variant/flags and settings are live (TV `--nodnsproxy`
  unit vs. non-TV, early sysinit placement, WiFi/settings state), the
  kdbus-vs-D-Bus activation branch, and build macros
  (`VD_PRODUCT_TYPE`/`profile`/`%connman_features`) insofar as binaries
  reveal them; product/profile identity per
  [`product-profiles.md`](product-profiles.md) — distinguish actual
  `VD_PRODUCT_TYPE` AV vs AUDIO and TV flags **independently** (source-only:
  AV tested only in `systemd.tgz`/`gst-openmax`, AUDIO only in `connman`;
  ARM ConnMan forces `TIZEN_TV_PRODUCT`/`TIZEN_TV_EXT`/`TIZEN_ENABLE_SNAP`
  and GStreamer specs hardcode `GST_TIZEN_TV`; no `WAM`/`HAWKA` profile
  branch; PulseAudio special-cases only `hawkp`, not HawkA) without
  inferring TV product or installed services from forced TV defines;
  who owns UDP 53 vs. 5353 listeners (ConnMan dnsproxy vs.
  an embedded mDNS/Avahi stack vs. dnsmasq started by an outside
  component — dnsmasq-as-packaged is not an mDNS responder); presence,
  enablement, and state of referenced-but-missing services —
  `net-config.service`, `net.netvdconfig`/`org.tizen.alarm.manager`,
  `org.tizen.system.deviced.PowerOff`, `org.vip.resourced`,
  `com.tcore.ps`/`org.tizen.telephony.Network`,
  `fi.w1.wpa_supplicant1`/`wpa_supplicant`, `org.bluez`/oFono,
  `dbus-daemon`/`dbus.service` and `/tmp/dbus_launch`,
  `factory-init.service`, `ttrace-marker.service`,
  `org.tizen.bridge-service`, plus `platform_restart` units (in source
  tree, no install evidence) — and present-in-source services (`smack`,
  `security-tzdaemon`, `connman`, `pulseaudio`); do not assume any service
  is installed/running from source presence or absent from the source drop.
  Caution from [`hardware.md` §3](hardware.md): opening the SDP debug
  UART duplicate suppresses console output in that driver — any
  documented debug-port use must expect that side-effect.
- **Outcomes → decision:** binaries absent → spec conclusion confirmed
  for shipped build, close the systemd branch permanently; binaries
  present but units disabled → record exact enablement, still not an
  mDNS explanation (resolved-219 cannot publish — D-07 owns that);
  5353 owned by a named stack → that stack's state becomes the D-07
  target; logging variant null → retroactively weaken any “no logs”
  reading in D-05. Profile evidence → record observable AV/AUDIO and TV
  flags independently (e.g. ConnMan `TIZEN_AUDIO_PRODUCT`-specific
  behavior vs TV `--nodnsproxy`/`TIZEN_TV_PRODUCT` behavior; PulseAudio
  TV vs non-TV unit) rather than assuming a single product label from the
  folder name or hardcoded TV strings. Service checks → absent on device
  is recorded as absence (not inferred from source); present → record
  enablement/state before linking it to mDNS or receiver behavior; do not
  assume `net-config`, `netvdconfig`, alarm-manager, wpa_supplicant, BlueZ,
  D-Bus, or any other peer is installed/running.

#### D-07 · Receiver component: identity, service state, configuration — DEFERRED

- **Deferred until:** D-06 access (or D-05 logs naming the component).
  *Sources:* [`spotify_investigation.md` §11.3](../spotify_investigation.md);
  [`discovery.md` §§3, 7, 8.2, 8.7](discovery.md);
  [`product-profiles.md`](product-profiles.md).
- **Question:** which binary/unit advertises (or should advertise)
  `_spotify-connect._tcp` — Spotify receiver app, Avahi, embedded mDNS,
  or Samsung audio/IoT application — and what is its recorded state:
  fails to start / exits early / disabled / gated on account or
  cloud-fetched configuration? Record service state and startup errors
  **before** any settings are even considered; no changes are authorised
  by this item. Source-only caveats from
  [`product-profiles.md`](product-profiles.md): **NetSpeaker has zero
  occurrences** in the 105 archives (raw bytes incl. binary/UTF-16LE,
  filenames, nested depth ≤2, 7z/RPM sources); its only report mention is
  the TLS certificate identity in
  [`spotify_investigation.md` §3](../spotify_investigation.md) — no spec,
  unit, or D-Bus name references it, so do not assume a Linux
  unit/service named NetSpeaker exists. Do not infer TV/receiver behavior
  from forced TV flags (`GST_TIZEN_TV`, ConnMan ARM `TIZEN_TV_PRODUCT`) or
  assume referenced-but-missing peers (`net-config`, `netvdconfig`,
  alarm-manager, `wpa_supplicant`, BlueZ, D-Bus, etc.) are installed or
  running.
- **Outcomes → decision:** named failing unit → diagnosis narrows to
  its exit reason (missing binary/config → firmware-scope question
  D-08; crash/dependency → log-led, still read-only); unit healthy +
  registered but not answering → network/interface/mDNS-stack branch
  (D-03/D-06 listener evidence); no receiver component found at all →
  supports missing-package/retired-integration hypotheses → D-10
  becomes decisive; gated flag/config found → D-09/D-10 test whether
  clearing it is vendor-side. Receiver logs/startup timing → compare
  against kernel `do_settimeofday` log timing from D-04; neither the
  green nor the red line proves the clock was applied, and absence does
  not exclude other clock paths. No source reference to NetSpeaker →
  record actual on-device process/unit/
  D-Bus names rather than expecting a NetSpeaker unit; if no receiver
  component is found, include the uninspected application/OCF layer and
  binary firmware in the D-08/D-10 scope questions.

#### D-08 · Firmware key path: package/MSD key and SWU/TEE leads — DEFERRED

- **Deferred until:** legitimate read-only access to the speaker's own
  operating environment (same gate as D-06). *Sources:*
  [`spotify_investigation.md` §11.3, §§6–7](../spotify_investigation.md);
  [bugficks/msddecrypt](https://github.com/bugficks/msddecrypt),
  [`msddecrypt.py`](https://raw.githubusercontent.com/bugficks/msddecrypt/master/src/msddecrypt.py),
  [`swu.py`](https://raw.githubusercontent.com/bugficks/msddecrypt/master/src/samygo/swu.py).
- **Scope boundary:** a *separate* firmware-analysis question from D-07
  receiver state. 161 combinations already failed offline. On-device
  read-only presence checks only: a speaker-local SWU/TEE passphrase
  arrangement or package/model-specific key — the TV-targeted reference
  proves nothing about VL350 until presence is shown on this firmware.
- **Outcomes → decision:** arrangement present → firmware decryption
  re-opens as its own workstream (hashes/evidence handling per source
  report); absent → MSD11 stays blocked, do not repeat the 161-combo
  search; either way no flashing/modification is authorised by this
  backlog.

### P4 — single network intervention, baseline-first

#### D-09 · `lc` pair block against the extended online baseline — DEFERRED

- **Deferred until:** a fresh extended online baseline capture exists
  (template: [`spotify_investigation.md` §9 extended baseline](../spotify_investigation.md)
  — discovery already absent before `lcstg1`/`lcprd1` exchanges that
  boot, variable `lc` timing elsewhere, no `lc` block run yet).
  *Source:* [`spotify_investigation.md` §11.4](../spotify_investigation.md).
- **Design constraints (from source):** block **only** the `lc`pair
  hostnames for the test speaker; leave Samsung time sync and Samsung
  IoT reachable; verify the intervention in the capture; compare mDNS
  behaviour before/after the usual update-check window; one unit.
- **Outcomes → decision:** discovery appears → narrow to an individual
  endpoint/hostname, then D-10 vendor question becomes urgent
  (consistent with a server-side gate masking the receiver; interpret
  any absent DNS query under the DNS-timing caution above); still
  silent with the block verified → `lc` gating excluded for this boot,
  **do not** broaden blocking (full-WAN confounding, §9, is the
  cautionary precedent); intervention unverifiable in capture → run is
  invalid, record as inconclusive like the first attempted WAN block.

### P5 — external comparison and vendor confirmation

#### D-10 · Working comparison unit and/or vendor confirmation — DEFERRED

- **Deferred until:** a confirmed-working VL350/VL550 is available for a
  reference boot/discovery trace, and/or vendor contact is made by the
  owner. *Sources:* [`spotify_investigation.md` §11.5](../spotify_investigation.md);
  vendor template + requirements benchmark in
  [`next-test.md`](next-test.md).
- **Ask (template in source):** for this exact model,
  firmware build, and region/build `ZF` — receiver/eSDK version,
  retired/disabled (firmware or server-side) and when, documented
  log-export route, and what condition/action should make it advertise
  while awake. Benchmark only: Spotify's current
  [technical requirements](https://developer.spotify.com/business/documentation/commercial-hardware/implementation/requirements/technical)
  require ZeroConf discovery always active while running — a present-day
  partner requirement, **not** proof of what the legacy VL350 integration
  was required/able to do or why it is silent now.
- **Outcomes → decision:** working unit advertises → diff its boot/
  discovery/D-02–D-09 evidence against the silent unit (same firmware?
  region? account/provisioning state?); vendor confirms retirement →
  native restoration feasibility closes, backlog pivots to documenting
  end-of-support; vendor gives a log-export route → feeds D-05 gate.

## Source-to-item map

| Source item | Backlog ID |
|---|---|
| `spotify_investigation.md` §11.1 SERVICE identity + HW revision | D-01 |
| §11.2 documented diagnostic interface / startup logs / USB enumeration | D-05 (gated by D-01) |
| §11.3 receiver + config inspection; SWU/TEE separate | D-07; D-08 |
| §11.4 `lc`-pair test vs. extended online baseline | D-09 (baseline: D-03/D-04 windows) |
| §11.5 vendor confirmation / working comparison unit | D-10 |
| `next-test.md` plain-GET WAM comparison + interpretation/stop rules | D-02 |
| `next-test.md` follow-up evidence 1 (mDNS + control) | D-03 |
| `next-test.md` follow-up evidence 2 (documented startup logs) | D-05 |
| `next-test.md` follow-up evidence 3 (Spotify requirements) + vendor template | D-10 |
| `discovery.md` §8.1 on-device negative confirmations | D-06 |
| `discovery.md` §8.2 advertiser identity / startup failure | D-07 |
| `discovery.md` §8.3 ConnMan early-dependency assessment | D-06 (recorded; prior captures already fit ConnMan running) |
| `discovery.md` §8.4 clock / UDP-123 / receiver-by-name discriminators | D-04, D-07 |
| `discovery.md` §8.5 log-visibility variant | D-06 → interprets D-05 |
| `discovery.md` §8.6 dnsmasq not an mDNS responder | D-06 |
| `discovery.md` §8.7 “Samsung mDNS” layer | D-07 |
| `hardware.md` WAM/audio-board unknowns (codec, pins, I2C) | D-01 |
| `hardware.md` SERVICE/Ex-Link + UART/logging unknowns | D-01, D-05, D-06 |
| `linux-4.1.10.tgz` release-defconfig RTC/multicast lines (reference config only) + earliest-`Date` vs. capture-UTC bracketing | D-04 (multicast note also in D-03) |
| [`product-profiles.md`](product-profiles.md) AV/AUDIO/WAM/HawkA vs TV branches, proprietary deps, missing services/NetSpeaker, clock-path log semantics | D-04, D-06, D-07 |

## Living log

Append rows; never rewrite history. Redacted evidence only.

| Date | Finding added | Item(s) | Outcome / status change |
|---|---|---|---|
| 2026-12-28 | Backlog created by consolidating `spotify_investigation.md` §11, `next-test.md`, `discovery.md`, `hardware.md` (+ archive scan summary). No live access, network, or physical action taken. | D-01–D-10 | All DEFERRED until device access / stated gates. |
| 2026-12-28 | Added source-only DNS-timing caution: TV-conditional libsoup store-DNS cache (`libsoup.spec:92,108`; default off `configure.ac:377-386`; process-local async cache `soup-address.c:115-119,643-652,688-730,771-774,982-999`, 30s multi/60s single, refreshable — not a hard TTL; no proof of VL350 client/profile use, cannot explain persistence across power loss, no mDNS handling) and PulseAudio-scoped `--disable-avahi` (`pulseaudio.spec:242`). Archives read in memory only; no device/network action. | D-04, D-09 | Interpretation constraint recorded; items remain DEFERRED. |
| 2026-12-28 | Added reference-config RTC/multicast evidence (`linux-4.1.10.tgz` release defconfig:2378-2380 `RTC_CLASS=y`, `RTC_HCTOSYS` unset vs. `drivers/rtc/Kconfig:20-26` startup/resume seeding path — not proof of no RTC/bad time; :576,582,602 `IP_MULTICAST`/`IPV6=y`, `IP_MROUTE` off not required for local discovery) and earliest-speaker-`Date` vs. independent capture-UTC bracketing around the Samsung time exchange + receiver logs (frame-207 match is not startup proof). Tarball read in memory only; no device/network action. | D-04, D-03 | Check added to D-04; items remain DEFERRED. |
| 2026-12-28 | Added source-only product-profile/proprietary/missing-service review [`product-profiles.md`](product-profiles.md): no `WAM`/`HAWKA` build-profile branch; `AV` only in `systemd.tgz`/`gst-openmax`, `AUDIO` only in `connman`; TV flags forced on ARM (`TIZEN_TV_PRODUCT`/`TIZEN_TV_EXT`/`TIZEN_ENABLE_SNAP`) and hardcoded (`GST_TIZEN_TV`); PulseAudio special-cases only `hawkp`; `NetSpeaker` zero hits in all 105 archives (only TLS-cert identity `spotify_investigation.md` §3); referenced-but-missing services include `net-config.service`, `net.netvdconfig`, `org.tizen.alarm.manager`, `org.tizen.system.deviced.PowerOff`, `org.vip.resourced`, `wpa_supplicant`, BlueZ/oFono, `dbus-daemon`, `factory-init.service`, `ttrace-marker.service`, `org.tizen.bridge-service`; proprietary deps (`tztv-hawk-kmodules`, `model-config`, `dlog`, `libtzplatform-config`, `cynara-*`, gst-openmax media stack) absent from source drop. Archives read-only; no device/network action. | D-04, D-06, D-07 | Interpretation constraints recorded; items remain DEFERRED. |
| 2026-12-28 | Corrected clock-path citation: `linux-4.1.10.tgz` `kernel/time/timekeeping.c:908-949` `do_settimeofday64` checks 3 task comms (`net-config`, `vd-net-config`, `ep-boot-manager`), rejects strictly earlier requested time (`timespec64_compare(ts,&cur_ts) < 0`; equal allowed), and logs green `** do_settimeofday called by :[%s] pid:[%d] (UTC)timeval:[Current:%lld Pass:%lld]**` vs red `ERROR : do_settimeofday was called by - %s -` — these distinguish an attempted allowed non-backward setting from rejection, not proof the clock was applied, and this is not all possible clock paths. `net-config.service` is referenced by non-TV ConnMan but absent from source; ConnMan NTP is LFD-gated/external-feature-gated. Added later comparison of log timing vs receiver startup; distinguish actual AV/AUDIO and TV flags independently; no assumptions about installed services. Tarballs read-only; no device/network action. | D-04, D-06, D-07 | Clock citation/check corrected; items remain DEFERRED. |
