# Product profiles, proprietary dependencies, and missing services — `18_AV_HawkA_Tizen4.0`

**Scope / method.** Offline source-only review of the 105 archives in
`18_AV_HawkA_Tizen4.0/`; no device or network contact, no vendor code
executed, no release files changed. Archives were read read-only (tar/zip
members in memory; the two 7z and three RPM source trees were temporarily
extracted only for text inspection).

**Prefix legend for citations below** (`archive :: member:line`; all macros
such as `%{profile}`, `%{VD_PRODUCT_TYPE}`, `%{TIZEN_PROFILE_TV}`,
`%{tizen_target_name}` are **not defined in these archives**):

- `PA` = `PulseAudio.tar.gz :: TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[COSMOS]/COMMON/Profile/platform/upstream/pulseaudio`
- `COSMOS/<pkg>` = `TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[COSMOS]/COMMON/Profile/platform/upstream/<pkg>` inside that package's archive
- `SYS` = `systemd.tar.gz :: TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[IMPORT]/platform/upstream/systemd`
- `SYS-TGZ` = `systemd.tgz :: systemd`
- `ELM` = `Elementary.tar.gz :: TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[IMPORT]/platform/upstream/elementary`
- `K` = `linux-4.1.10.tgz :: linux-4.1.10`
- Other paths are relative to the named archive (e.g. `connman.zip :: packaging/connman.spec`).

**In this note:** build-profile branches (§1); proprietary/Tizen
dependencies (§2); missing services and D-Bus peers (§3); limits (§4).

---

## 1. Build-profile findings (AUDIO / AV / WAM / HAWKA vs TV)

**Summary.** No `WAM` or `HAWKA` build-profile branch exists in these
archives. `AV` and `AUDIO` appear only as `VD_PRODUCT_TYPE` values in a few
specs; most product branching is `%{profile}=="tv"` / TV feature macros.
Several TV definitions are unconditional on ARM or hardcoded, so an AV/HawkA
build can still compile TV code paths. Exact expansion depends on macros
supplied outside the archives.

| Selector | Evidence | Effect / uncertainty |
|---|---|---|
| `VD_PRODUCT_TYPE == "AV"` | `SYS-TGZ/packaging/systemd.spec:337-339` (removes `60-cdrom_id.rules`); `SYS/packaging/systemd.spec` has **no** `VD_PRODUCT_TYPE`/AV branch. `gst-openmax.zip :: packaging/gst-openmax.spec:22-24` adds `BuildRequires: pkgconfig(bdpawm-serviceapi)` for AV; `:45-56` enables `ENABLE_BDAWM` only if `is_kantm && AV` (`is_kantm` reads `model-config-chip == CHIP_KANTM`, `:26`). | AV branch in systemd is trivial; BDAWM is off on HawkA (not KANTM) even if AV. Only these two specs test `"AV"`. |
| `VD_PRODUCT_TYPE == "AUDIO"` | `connman.zip :: packaging/connman.spec:102-104` adds `-DTIZEN_AUDIO_PRODUCT`. Source uses it for 5 GHz BSSID selection (`connman.zip :: plugins/wifi.c:75-78,2426-2510`), `BSSID.List` exposure (`src/service.c:3408-3415`), and selecting `SelectNetwork` rather than TV's `SelectNetworkFreq` (`gsupplicant/supplicant.c:4724-4771`). | Only spec that tests `"AUDIO"`. It is **not** the same branch as AV; an AV build gets `TIZEN_TV_PRODUCT` (see next rows) without `TIZEN_AUDIO_PRODUCT`. Whether VL350 shipped as `AUDIO` or `AV` is unresolved from source. |
| `VD_PRODUCT_TYPE == "TV"` | `trustzone-ree.zip :: packaging/trustzone-nwd.spec:123-129` (HAWKP + TV) and `:145-151` (HAWKM + TV) set `SP_SAVE_LOG=yes` (`-DCONFIG_VD_DUMP`, `source/tzdev/Makefile.gbs:19-21`). | No HAWKA branch in this spec or `Makefile.gbs:5-9`; HAWKA gets neither HAWKP/HAWKM CPU flags nor TV dump flag. |
| `VD_PRODUCT_TYPE == "LFD"` | `connman.zip :: packaging/connman.spec:145-147` passes `--enable-ntp`; `configure.ac:55-60` defines `TIZEN_TV_PRODUCT_ENABLE_NTP`; `src/main.c:974-986` gates `__connman_clock_init()`/`__connman_timeserver_init()` on that macro; `src/ntp.c:332-345` chooses `net.netvdconfig` (TV-NTP) vs `org.tizen.alarm.manager`. | For AV/AUDIO ARM builds NTP is **not** enabled by this spec (only LFD), unless the undefined external `%connman_features` macro (`spec:118-120`) adds it. |
| `%{profile} == "tv"` / `tizen_profile_name` / `TIZEN_PROFILE_TV` / `TIZEN_PRODUCT_TV` | ConnMan: `packaging/connman.spec:90-92,164-173`; TV unit `src/connman_tv.service.in:1-12` (`--nodnsproxy --nodaemon`, no `After=net-config.service`); non-TV `src/connman.service.in:1-14` (`After=net-config.service`, default DNS proxy). PulseAudio: `PA/packaging/pulseaudio.spec:201-203,223-229,301-307,457-461`; TV unit `PA/src/daemon/systemd/system/pulseaudio-tv.service.in:1-12` (`After=factory-init.service dbus.service`, no `SmackProcessLabel`/`[Install]`) vs non-TV `pulseaudio.service.in:1-15` (`After=syslog.target dbus.service`, `SmackProcessLabel=System`, `multi-user.target`). Source: `PA/src/modules/alsa/alsa-sink.c:1698-1711` (TV skips `snd_pcm_rewind`); `PA/src/daemon/main.c:112-117,1225-1235` (TV ready file `/tmp/.pulseaudio_ready`); `PA/src/modules/module-loopback.c:68,97,112,242,314,369,498,532,578,678,722,811,930,986,1103` (TV blocks). `TIZEN_PRODUCT_TV=="1"` also adds `lwipc` and `--enable-prelink --enable-lwipc` (`spec:49-51,264-267`). ISF: `isf.tar.gz :: packaging/isf.spec:45-51,82-95,152-154` (TV adds `libwebsockets`, `-D_TV -DENABLE_REMOTE_INPUT`, remote-input files; mobile/common adds `notification` + `Requires: org.tizen.isf-kbd-mode-changer`). libsoup: `libsoup.tar.gz :: COSMOS/libsoup/packaging/libsoup.spec:92-109` enables 16 Tizen/TV options (client cert, certificate handling, store DNS, etc.). Elementary: `ELM/packaging/elementary.spec:100-110` only branches mobile/wearable. | TV/non-TV choice changes which ConnMan and PulseAudio units install and which Tizen feature macros compile. `%{profile}` values observed in these specs are only `tv`, `mobile`, `wearable`, `common`; **no `av` or `audio` profile value appears**. If the AV build used `profile=tv`/`TIZEN_PROFILE_TV=1`/`TIZEN_PRODUCT_TV=1`, all TV branches above apply; if not, none do. Undefined macros leave this open. |
| `tizen_target_name != "hawkp"` | `PA/packaging/pulseaudio.spec:30-32` (`pkgconfig(sbc)`), `:246-248` (`--enable-bluez5`), `:510-517` (BlueZ modules in `%files`). | Only **HawkP** is special-cased. HawkA is not named; if its target name is e.g. `hawka`, the `!= hawkp` condition is true and SBC/BlueZ5 are built (though BlueZ/SBC sources are absent from the archive set). |
| HawkA vs HawkP/M in kernel / chip config | `K/arch/arm/configs/Hawk.A-Tizen_{debug,perf,release}_defconfig` exist; `Hawk.A-Tizen_release_defconfig:322` `CONFIG_ARCH_SDP1412=y`; `K/arch/arm/mach-sdp/Kconfig:44-46` `ARCH_SDP1412 "SDP1412 : Hawk-A"`; `K/arch/arm/mach-sdp/Makefile:6` `board-hawka-dt.o`; `K/include/soc/sdp/soc.h:79`. AV-named kernel configs are `Kant.M-Tizen-AV_{debug,perf,release}_defconfig`, **not** `Hawk.A-...-AV_...`. | Kernel supports Hawk-A, but the AV-named defconfigs in this tree are for Kant.M, not Hawk.A. Chip-specific userspace specs name HAWKP/HAWKM/JAZZM/KANTM/KANTS (`trustzone-nwd.spec:123-151`) or `hawkp` (PulseAudio); none names HAWKA. |
| TV flags forced into non-TV/ARM builds | `connman.zip :: packaging/connman.spec:98-100` adds `-DTIZEN_TV_EXT -DTIZEN_TV_PRODUCT -DTIZEN_ENABLE_SNAP` for **any** ARM build; `:128` `--enable-telephony=builtin`; `gst-plugins-bad.zip :: packaging/gst-plugins-bad.spec:85`, `gst-plugins-good.zip :: packaging/gst-plugins-good.spec:73`, `gst-plugins-ugly.zip :: packaging/gst-plugins-ugly.spec:37` hardcode `-DGST_TIZEN_TV`; `modules-bt/packaging/modules-bt.spec:2,17,21,28,32,39` says “tizen tv bt drivers” and reads `model-config-sbb-tv`/`model-config-sbb` (`:73-74`). | AV/AUDIO ARM builds still compile substantial TV paths (ConnMan VIP/wait-for-`/tmp/dbus_launch`, TV Wi-Fi helpers; GStreamer TV defines). Source drop is TV-flavoured, not an audio-only package set. |
| `WAM` / folder label | No `WAM`/`HAWKA` profile token in any spec, configure, CMake, unit or source. Only unrelated `wam` hits: `gst-plugins-good.zip :: ChangeLog:55689` (“qtdemux: tweak wam support”), `K/drivers/video/console/vgacon.c:1048` (email), locale tables, `vim` maintainer email. | “WAM” in model/package names is not represented as a build profile here. Folder is `18_AV_HawkA_Tizen4.0`, but most archive internals are `TIZEN_3.0/[MAIN2017]/…` (same provenance caveat as `discovery.md` §1). |

**Profile uncertainty.** These are source trees with packaging specs, not
built RPMs/rootfs: no `config.h`, no substituted units, no build metadata.
We cannot prove the shipped `VL350WWB-1005.1` build used any of these specs
or which `%{profile}`, `%{VD_PRODUCT_TYPE}`, `%{TIZEN_PROFILE_TV}`,
`%{TIZEN_PRODUCT_TV}`, `%{tizen_profile_name}`, `%{tizen_target_name}`, or
`%{BUILD_FLAG_PATH}/model-config-*` values applied.

---

## 2. Proprietary / Tizen-only dependencies (absent from the 105-archive set unless noted)

Absence from this partial source drop is **not** proof a dependency is absent
on the device; it does show what cannot be audited from these archives.

| Dependency | References | Notes |
|---|---|---|
| `pkgconfig(tztv-hawk-kmodules)` | `BTPCM-alsa.tar.gz` and `btusb.tar.gz :: modules-bt/packaging/modules-bt.spec:9`; `trustzone-ree.zip :: packaging/trustzone-nwd.spec:16`; `ecryptfs.tar :: ecryptfs/packaging/ecryptfs.spec:12` (and `Requires: tztv-hawk-kmodules` `:17`); `lwipc.tgz :: lwipc/packaging/lwipc.spec:12` | No provider archive. Name itself is TV-oriented (`tztv`). |
| `pkgconfig(model-config)` + `model-config-*` files | `modules-bt.spec:8`; `trustzone-nwd.spec:20`; `ecryptfs.spec:11`. Shell reads: `model-config-chip` (`trustzone-nwd.spec:44,115-120`; `ecryptfs.spec:51`; `gst-openmax.spec:26`), `model-config-sbb-tv`/`model-config-sbb` (`modules-bt.spec:73-74`), `model-config-panel-resolution` (`ecryptfs.spec:52`) | No provider archive; chip/product values live outside these sources. |
| `pkgconfig(dlog)` | `PA/packaging/pulseaudio.spec:2,46-48` (`%bcond_without pulseaudio_dlog` → default on); `openal-soft.tar.gz :: COSMOS/openal-soft/packaging/openal-soft.spec:11`; `gstreamer.tar.gz :: gstreamer/packaging/gstreamer.spec:14`; `libsoup.tar.gz :: COSMOS/libsoup/packaging/libsoup.spec:29`; `clutter.zip :: packaging/clutter.spec:23`; `isf.tar.gz :: packaging/isf.spec:28`; `trustzone-nwd.spec:18` | No provider archive. |
| `pkgconfig(libtzplatform-config)` | `connman.zip :: packaging/connman.spec:32`; `trustzone-nwd.spec:22`; `isf.spec:34`; `soundtouch.zip :: soundtouch/packaging/org.tizen.soundtouch.spec:16` (TOMATO test package) | No provider archive. |
| `pkgconfig(libsmack)` | `connman.zip :: packaging/connman.spec:19`, `:88,95` (`-DTIZEN_EXT -lsmack -Werror`) | Provider source **is** present: `smack.tar :: smack/packaging/smack.spec:15` `Provides: libsmack`. |
| `pkgconfig(cynara-client / -creds-socket / -session)` | `PA/packaging/pulseaudio.spec:43-45`; `isf.spec:40-42`; PulseAudio has `src/pulsecore/cynara.c/.h` | No Cynara service/source archive. |
| `gst-openmax` media stack | `gst-openmax.zip :: packaging/gst-openmax.spec:10-11` (`vd_kernel-headers`, `pkgconfig(vd_kernel-interfaces)`), `:15` (`audio-session-mgr`), `:16` (`libavoc`), `:17` (`divxdrm`), `:18` (`tv-resource-manager`), `:20` (`ttrace`), `:23` (`bdpawm-serviceapi`, AV only). `configure.ac:65-75,91`; `omx/Makefile.am:66` links `-ldivxdrm`; `omx/gstomx_mpeg4dec.c:41` `dlopen("libdivxdrm.so.0")`; `omx/gstomx_base_audiodec.c:28-32` includes `BdpAWM_Interface.h` under `ENABLE_BDAWM`. | All absent from archive set. This is the proprietary OpenMAX/media middleware layer. |
| `pkgconfig(capi-media-sound-manager)` | `openal-soft.tar.gz :: COSMOS/openal-soft/packaging/openal-soft.spec:13` (with `dlog:11`, `libpulse:12`) | Tizen sound-manager dependency; no provider archive. |
| Tizen UI/input/capi/EFL deps | `clutter.zip :: packaging/clutter.spec:27-45` (`tizen-extension-client`, `vd-win-util`, `uifw_video`, `appcore-volt`, `bundle`, `ttrace`, optional `uprof-0.3`); `isf.spec:9-51` (`appcore-efl`, `elementary`, `vconf`, `ttrace`, `dlog`, `edbus`, `capi-appfw-*`, `capi-network-bluetooth`, `feedback`, `efl-extension`, `pkgmgr-info`, `db-util`, `aul`, `notification`, `tts`, `libwebsockets` TV); `ELM/packaging/elementary.spec:17-48` (`ecore*`, `evas`, `edje`, `eet`, `efreet`, `eina`, `ethumb`, `emotion`, `edbus`, `ttrace`) | Only `elementary` source and `libwebsockets` source are in the archive set; the EFL core libs and Tizen capi services are not. |
| ConnMan Tizen deps | `connman.zip :: packaging/connman.spec:21` `pkgconfig(bridge-interface-api)` (ARM), `:23` `pkgconfig(tpkp-gnutls)`, `:30` `ca-certificates-devel`, `:32` `libtzplatform-config`, `:19` `libsmack`. `BridgeServiceInterface.h` included at `src/technology.c:36-37`, `src/rtnl.c:43-44`, `src/network.c:29-30` when `TIZEN_TV_PRODUCT && TIZEN_ENABLE_SNAP` (both defined for ARM builds, `spec:98-100`). | `bridge.zip` contains bridge-utils/batctl only, **not** `BridgeServiceInterface.h`/bridge-service API. No provider archives. |
| `lwipc` (proprietary source present) | `lwipc.tgz :: lwipc/packaging/lwipc.spec:5` `License: Samsung Proprietary`; `:12` `tztv-hawk-kmodules`; `:17` `Requires: lwipc-common`; used by PulseAudio only when `TIZEN_PRODUCT_TV=="1"` (`PA/packaging/pulseaudio.spec:49-51,264-267`). | Source archive present under proprietary licence; not missing, but not open-source-auditable. |
| `glib-networking` | `libsoup.tar.gz :: COSMOS/libsoup/packaging/libsoup.spec:14,16` (`Requires`/`BuildRequires`) | Absent archive; libsoup HTTPS/GIO TLS backend dependency. |
| `gst-plugins-base` | Required by `gst-plugins-good.spec:40`, `gst-plugins-bad.spec:19-20`, `gst-libav.spec:8-9`, `gst-openmax.spec:12-14` | No `gst-plugins-base` archive in the set; media stack cannot be fully traced offline. |
| `pkgconfig(sbc)` | `PA/packaging/pulseaudio.spec:30-32` (only when `tizen_target_name != hawkp`) | Absent archive. |
| `pkgconfig(tomato)` | `soundtouch/packaging/org.tizen.soundtouch.spec:10-16` (`%{TOMATO}` test package); `lxc_main2017_@1775363(170511).tar :: lxc/packaging/lxc.spec:137` | Absent archive; Tizen test/tooling macro. |

---

## 3. Referenced-but-missing system services / D-Bus peers

| Name | Referenced at | Gating / profile | Archive status and notes |
|---|---|---|---|
| **NetSpeaker** (`netspeaker`, `net-speaker`, `net_speaker`, `net speaker`) | Only report mention: [`spotify_investigation.md`](../spotify_investigation.md) §3 (“TLS certificate identified it as a 2017 NetSpeaker OCF device”). | n/a | **0 occurrences** in any archive: raw case-insensitive byte scan of all top-level tar/zip members (including binary bytes and UTF-16LE), member filenames, nested archive expansion (depth ≤2, ≤64 MiB/member), and 7z/RPM source trees. No spec, unit, D-Bus name, binary or package references it. It cannot be identified as a Linux service from this source drop; if it is a device identity, it belongs to the uninspected OCF/application or binary-firmware layer. |
| `net-config` / `net-config.service` | `connman.zip :: packaging/connman.spec:39` (`Requires: net-config`); `src/connman.service.in:3` (`After=net-config.service`). Kernel: `K/kernel/time/timekeeping.c:908-949` `do_settimeofday64` checks 3 task comms (`net-config`, `vd-net-config`, `ep-boot-manager`; `:928-930`), rejects a strictly earlier requested time (`timespec64_compare(ts, &cur_ts) < 0`, `:938-944`; equal allowed), and logs green `** do_settimeofday called by :[%s] pid:[%d] (UTC)timeval:[Current:%lld Pass:%lld]**` (`:946-947`) vs red `ERROR : do_settimeofday was called by - %s -` (`:933,941`). `K/kernel/pwsvmode.c:36-37,421` lists `vd-net-config`/`net-config`. | Non-TV ConnMan unit only (`connman.service`); TV unit `src/connman_tv.service.in` omits the `After=`. Package `Requires` is unconditional. | No `net-config` source, unit, or binary in archive set; presence/installation on device is unproven. The log strings distinguish an attempted non-backward setting (allowed task, requested time ≥ current) from rejection (unauthorized task or strictly earlier time); they are **not** proof the clock was applied, and this is one kernel API path, not all possible clock-setting paths. Kernel evidence makes `net-config` a concrete expected time-setter candidate; aligns with [`deferred-investigations.md`](deferred-investigations.md) D-04/D-06. |
| `net.netvdconfig` (`net.netvdconfig.network` / `SetTimeinfo`) | `connman.zip :: src/ntp.c:335-339` | Only `TIZEN_EXT` (always defined by spec:88) **and** `TIZEN_TV_PRODUCT_ENABLE_NTP` (only `--enable-ntp`, LFD-gated by `spec:145-147` or external `%connman_features`). | No provider archive. For an AV/AUDIO ARM build without external NTP flag, `main.c:974-986` never initialises clock/timeserver, so this path is not reached. |
| `org.tizen.alarm.manager` (`alarm_set_time_with_propagation_delay`) | `connman.zip :: src/ntp.c:340-345` | Non-`TIZEN_TV_PRODUCT_ENABLE_NTP` branch, still only reachable if ConnMan NTP was compiled in (`main.c:974-986`). | No provider archive. |
| `org.tizen.system.deviced.PowerOff` | `connman.zip :: gsupplicant/supplicant.c:3751-3753,6132-6136` (signal watch `ChangeState`) | `TIZEN_EXT` (all builds, `connman.spec:88`). | No provider archive. |
| `org.vip.resourced` (`LAUNCH_VIP`) | `connman.zip :: src/main.c:57-60,794-828,939-944` | `TIZEN_TV_PRODUCT` (defined for every ARM build by `connman.spec:98-100`). | No provider archive. |
| `com.tcore.ps` and `org.tizen.telephony.Network` | `connman.zip :: plugins/telephony.c:41-46,1860-1922` | Plugin builtin (`--enable-telephony=builtin`, `connman.spec:128`) with `TIZEN_EXT`. | No provider archive. Likely irrelevant to Wi-Fi, but compiled in. |
| `fi.w1.wpa_supplicant1` | `connman.zip :: gsupplicant/dbus.h:28-30`; `configure.ac:437-440` looks for `wpa_supplicant`. | Wi-Fi builtin (`--enable-wifi=builtin`, `connman.spec:111`). | No `wpa_supplicant` source/unit in archive set (only `wlan_KO.tar.gz`/`ath6kl_usb_KO.tar.gz` kernel drivers). Prior live captures show Wi-Fi working, so it presumably exists on device; absent from source drop. |
| `org.bluez` / BlueZ5 / oFono | `PA/src/daemon/default.pa.in:66-67` and `system.pa.in:24-25` load `module-bluetooth-discover`; `PA/packaging/pulseaudio.spec:246-250` enables BlueZ5 (unless `hawkp`) and sets `--with-bluetooth-headset-backend=ofono`; `PA/src/daemon/pulseaudio-system.conf:9-10` allows `org.bluez`/`org.bluez.ag_agent`. ConnMan disables oFono: `connman.spec:126` (`--disable-ofono`). | BlueZ5/SBC active if `tizen_target_name != hawkp` (HawkA is not excluded). | No BlueZ or oFono archive. HawkA would include BlueZ modules at build time while BlueZ userspace is absent from the source set. |
| `dbus.service` / `dbus-daemon` / `/tmp/dbus_launch` | `PA/src/daemon/systemd/system/pulseaudio.service.in:3` (`After=syslog.target dbus.service`); `pulseaudio-tv.service.in:4`; `connman.zip :: src/main.c:909-919` (under `TIZEN_TV_PRODUCT`, waits for `/tmp/dbus_launch`, else logs “DBus Launched Failed. returning” and returns 0); `src/connman.service.in:7-8` `Type=dbus`, `BusName=net.connman`. | ConnMan wait is `TIZEN_TV_PRODUCT` (all ARM builds). | Archive set has only `dbus-tools.tgz` (`tools/` only: dbus-send/monitor/launch etc.; no `dbus-daemon`, `dbus.service`, or system bus config). Prior captures imply a working system bus on device. |
| `factory-init.service` | `PA/src/daemon/systemd/system/pulseaudio-tv.service.in:4` (`After=factory-init.service dbus.service`) | TV profile only (`PA/packaging/pulseaudio.spec:201-203`). | No provider archive. |
| `ttrace-marker.service` / `ttrace` | `SYS-TGZ/packaging/systemd.spec:361-362` masks `ttrace-marker.service`; `pkgconfig(ttrace)` BuildRequires in `clutter.spec:41`, `ELM/packaging/elementary.spec:48`, `gst-openmax.spec:20`. | n/a | No `ttrace` source/unit archive. |
| `org.tizen.bridge-service` | `lxc_main2017_@1775363(170511).tar :: lxc/packaging/lxc.spec:76-79` (`Requires: openssl org.tizen.bridge-service` when `tizen_version` defined); `lxc/packaging/lxc-net-bridge.service:7` `ExecStart=/usr/apps/org.tizen.bridge-service/bin/brctl addbr virbr0` (unit install commented out at `lxc.spec:220-222`); ConnMan ARM `bridge-interface-api` dep (`connman.spec:20-22`). | ARM ConnMan bridge/SNAP code (`TIZEN_TV_PRODUCT && TIZEN_ENABLE_SNAP`). | No provider archive; `bridge.zip` is bridge-utils/batctl only. |
| `glib-networking` (GIO TLS modules) | `libsoup.spec:14,16` | libsoup runtime/build dep. | No provider archive. |
| `media-controller-user.service` | Removed by `SYS-TGZ/packaging/systemd.spec:390,406` | n/a | Not in archives; only referenced as a deletion. |

**Present in the source set (for contrast, not missing):**
`smack.service`/`smack.mount` (`smack.tar :: smack/init/smack.service:1-16`,
`smack.mount:1-8`; installed to `basic.target.wants`/`local-fs.target.wants`
by `smack/packaging/smack.spec:59-62,96-99`);
`security-tzdaemon.service` (`trustzone-ree.zip :: security-tzdaemon.service.in:1-8`,
installed by `packaging/trustzone-nwd.spec:222-226,289-290`);
`connman.service` (`connman.zip :: packaging/connman.spec:175-180,235-239`);
`pulseaudio.service` (`PA/packaging/pulseaudio.spec:301-307,454-461`);
`dnsmasq` binary only, no unit/config (as in `discovery.md` §6).

**Minor packaging inconsistency:** ALSA utilities install
`alsa-store.service`/`alsa-restore.service` via
`alsa-util.tar.gz :: alsa-util/alsactl/Makefile.am:19-32` and unit templates
exist (`alsa-util/alsactl/alsa-restore.service.in:1-11`,
`alsa-store.service.in:1-8`), but `alsa-util/packaging/alsa-utils.spec:57-64`
`%files` does not list any unit files. Whether the shipped build included
them is unresolved.

---

## 4. Uncertainty and limits

- Source-only: no built binaries, RPMs, `config.h`, substituted units, or
  device rootfs state. Undefined build macros make every profile branch
  conditional; none of the above proves what `VL350WWB-1005.1` shipped.
- The archive set is partial and TV-platform-flavoured (TV BT drivers, forced
  `GST_TIZEN_TV`, Tizen UI/input stack); it is not a VL350 package manifest.
- Nested archive expansion for the NetSpeaker search was capped at depth 2 /
  64 MiB per member; the earlier archive scan's caps/limits apply
  (`archive_scan_summary.md`). Encrypted/undecodable or obfuscated content
  cannot be ruled out, but no top-level or nested text/binary match exists.
- NetSpeaker is absent from these sources; its device identity
  ([`spotify_investigation.md`](../spotify_investigation.md) §3) must be
  traced in the uninspected application/OCF layer or binary firmware, not
  in these 105 archives.
- AV/AUDIO product type and TV feature flags must be distinguished
  independently: hardcoded/forced TV defines (`GST_TIZEN_TV`, ConnMan ARM
  `TIZEN_TV_PRODUCT`) do not establish that a unit is a TV product, and
  source presence/absence does not establish installed or enabled services.
- Time-path evidence adds the `do_settimeofday64` task allowlist and
  non-backward rejection/log rules (`K/kernel/time/timekeeping.c:908-949`) to
  the D-04/D-06/D-07 picture alongside disabled systemd time daemons
  (`discovery.md` §4) and LFD-gated ConnMan NTP (`connman.spec:145-147`,
  `src/main.c:974-986`). The log lines record an attempted allowed call vs a
  rejection, not proof the clock was applied; this is one kernel path, not all
  possible clock-setting paths, and it does not prove which process sets the
  clock on VL350 or that `net-config` is installed/running.
