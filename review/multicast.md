# Multicast / mDNS filtering, suspend/power and defaults — wireless packages in `18_AV_HawkA_Tizen4.0`

**Scope.** Offline, source-only inspection of `wlan_KO.tar.gz`,
`ath6kl_usb_KO.tar.gz` and the related wireless packages
(`connman.zip`, `wireless_tools.zip`, `linux-4.1.10.tgz`) in
`18_AV_HawkA_Tizen4.0/`, focussing on (a) multicast/broadcast and
mDNS filtering, (b) suspend/power behaviour, and (c) shipped
defaults. Members were listed and read with text tools only (using a
temporary working copy). No vendor code was executed, no device was
contacted, and no network or vulnerability research was done.

**Citation convention.** `wlan:` = member of `wlan_KO.tar.gz`,
`ath:` = member of `ath6kl_usb_KO.tar.gz`, `connman:` = member of
`connman.zip`, `wt:` = member of `wireless_tools.zip`. Line numbers
are for the archived file as extracted.

**In this note:** build identity (§1); qcacld multicast/mDNS filters
and power defaults (§2–3); ath6kl comparison (§4); firmware boundary
and related packages (§5–6); summary, limits, and read-only
discriminators (§7–9).

---

## 1. Inventory and build identity

| Archive | Bytes | SHA-256 | Members | Identity in-tree |
|---|---|---|---|---|
| `wlan_KO.tar.gz` | 5,618,773 | `2c8ff417eac3a07496e6acd1997511330571996997833c6520bcdc95f81d3ffa` | 800 | `QCA9379/` — Qualcomm **qcacld-new** (CLD) driver, Rome USB, board **`nt-r1072`** |
| `ath6kl_usb_KO.tar.gz` | 3,680,513 | `b760cd4a43680681c86cb4d383a20aa8ad145e723e6da98f809c3be050ee7fa8` | 667 | `WLAN-AIO/` — Qualcomm **ath6kl** driver, board **`ss`**, AR6004-family USB |
| `connman.zip` | 842,796 | `443bc593a22a7c8aa67007334d9174f55b829da7d13317522b2ff1b975a79549` | 321 | ConnMan 1.29_07.52+tv (see [`discovery.md`](discovery.md) §5) |
| `wireless_tools.zip` | (356 K) | `09ab86821ade19706eea898026c4a2e63707d788e56aa49b29751c00d26deaa5` | 70 | upstream wireless_tools.29 (2013-03) |

### 1.1 `wlan_KO.tar.gz` is a build-specific package, not generic qcacld

- Board identity: `wlan:QCA9379/set_env.sh:2` (`BOARD_TYPE=nt-r1072`);
  `wlan:QCA9379/build/env.makefile:1-3`
  (`AIO_VER=1.4.2.nt-r1072.056.000`, `HOST_DRIVER_VERSION=4.5.30.016`,
  `IF_TYPE=USB`); `wlan:QCA9379/build/scripts/nt-r1072/release.nt-r1072`
  (`HOST_DRIVER_VERSION=4.5.30.016`, `IF_TYPE=USB`).
- Bus: `wlan:QCA9379/build/scripts/nt-r1072/config.nt-r1072:54`
  (`CONFIG_ROME_IF=usb`), with `CONFIG_CUST_PLATFORM=y` (:62),
  `CONFIG_SS_REGULATORY=y`, `CONFIG_DIRECT_AUDIO_SUPPORT=y`,
  `CONFIG_SWOW_SUPPORT=y`.
- Firmware install selects the USB INI:
  `wlan:QCA9379/drivers/Makefile:188-207` (`firmware_install`),
  USB branch at :201 copies `WCNSS_qcom_cfg.usb.ini` to
  `${INSTALL_ROOT}/lib/firmware/wlan/qcom_cfg.ini`; the PCIE branch
  copies the non-USB `WCNSS_qcom_cfg.ini` instead.
- USB device IDs in the HIF layer:
  `wlan:QCA9379/drivers/qcacld-new/CORE/SERVICES/HIF/USB/if_usb.c:617-618`
  (QCA `0x9379`, Samsung `0x04E8:0x20A5`).

### 1.2 `ath6kl_usb_KO.tar.gz` is a different Samsung board build

- Board identity: `ath:WLAN-AIO/set_env.sh` (`BOARD_TYPE=ss`);
  `ath:WLAN-AIO/build/scripts/ss/config.ss:26,29,32`
  (`USB_CUSTOMIZE_SUSPEND=y`, `CONFIG_SWOW_SUPPORT=y`,
  `BUILD_BDATA_DB7=y`).
- Kernel-version dispatch in `ath:WLAN-AIO/build.sh` /
  `drivers/Makefile` selects among bundled `cfg80211_357/382/3109/
  3439/4118` trees; the 4.1 branch uses `cfg80211_4118`.
- USB device IDs: `ath:WLAN-AIO/drivers/ath6kl/usb.c:3181-3185`
  (QCA `0x9375` etc., Samsung `0x04E8:0x2082`, `0x04E8:0x2085`),
  with an external-dongle table at :3188-3190.

**The two archives are not two copies of one driver.** `wlan:` is
qcacld-new for QCA9379/Rome-USB (`nt-r1072`); `ath:` is ath6kl for
AR6004-family (`ss`). Which of them shipped in any given VL350
firmware cannot be settled from these archives (see §7).

### 1.3 Patch-application state (affects every conclusion below)

- `ath:` tree already contains Samsung modifications in-tree, e.g.
  forced `wdev->ps = false` (`ath:WLAN-AIO/drivers/cfg80211/core.c:842-845`,
  provenance patch `drivers/patches/17-disable_power_save.patch`)
  and `#undef CONFIG_ANDROID` (`ath:WLAN-AIO/drivers/ath6kl/core.h:23-28`).
  A `drivers_patch` target applying ~25 patches exists
  (`ath:WLAN-AIO/build/scripts/ss/Makefile.ss.drivers:16ff`) but is
  **not** in that file's default `targetList`, and
  `40-remove_CONFIG_PM.patch` (which would `#if 0` the cfg80211
  suspend ops) is commented out there (:68-69). The tree as-is is
  therefore the primary evidence; patch files are provenance only.
- `wlan:` `custom_patch` (`wlan:QCA9379/build/scripts/nt-r1072/Makefile.nt-r1072:52-59`)
  references `drivers/patches/nt-r1072-002-qcacld_ss.patch` and
  `nt-r1072-006-cfg80211.patch`, but **no `drivers/patches/`
  directory exists in `wlan_KO.tar.gz`**. Whether those patches were
  applied before packaging cannot be determined from the archive.

---

## 2. qcacld-new (`wlan:`) — multicast / mDNS filtering

### 2.1 `McastBcastFilter`: code default 0, shipped INI 3 (build-specific override)

Generic code default is **no filtering**:

- `wlan:…/CORE/HDD/inc/wlan_hdd_cfg.h:1203-1206` —
  `CFG_MCAST_BCAST_FILTER_SETTING_NAME "McastBcastFilter"`,
  `…_DEFAULT (0)`.
- Value decoding: `wlan_hdd_cfg.h:1676-1681` — `0x00` none,
  `0x01` filter all multicast, `0x02` filter all broadcast,
  `0x03` filter all multicast+broadcast (plus `0x04/0x05`
  multicast-list set/clear).

Both shipped INIs override this to filter-all:

- `wlan:…/firmware_bin/WCNSS_qcom_cfg.usb.ini:82-88` —
  `# Flags to filter Mcast abd Bcast RX packets … McastBcastFilter=3`
- `wlan:…/firmware_bin/WCNSS_qcom_cfg.ini:79-85` — same, `=3`.

Initialisation copies INI → runtime state:
`wlan:…/CORE/HDD/src/wlan_hdd_main.c:15096-15101`
(`configuredMcastBcastFilter = cfg_ini->mcastBcastFilterSetting`).

### 2.2 The suspend-time effective filter is **not** simply the INI value

Two host-offload interactions rewrite the filter before it reaches
firmware at suspend. This is the most important non-obvious point
in the qcacld tree:

1. `hdd_mcbc_filter_modification`
   (`wlan:…/CORE/HDD/src/wlan_hdd_early_suspend.c:1366-1401`):
   if `fhostArpOffload`, clear
   `FILTER_ALL_BROADCAST` (:1376-1384); if `fhostNSOffload`
   (under `WLAN_NS_OFFLOAD`), clear `FILTER_ALL_MULTICAST`
   (:1388-1396). The modified value is written back to
   `configuredMcastBcastFilter` (:1400).
2. `hdd_conf_hostoffload(TRUE)` does the same inline:
   `wlan_hdd_early_suspend.c:1008-1044` — ARP path clears the
   broadcast bit unconditionally (:1019-1020); NS path clears the
   multicast bit only if `fhostNSOffload && ns_offload_enable`
   (:1029-1043).
3. The suspend indication then passes the (possibly rewritten)
   value to firmware:
   `wlan_hdd_early_suspend.c:1477-1482` — only when
   `nEnableSuspend == WLAN_MAP_SUSPEND_TO_MCAST_BCAST_FILTER`
   (value 3, `wlan:…/CORE/HDD/inc/wlan_hdd_power.h:49-55`) does it
   call `hdd_conf_hostoffload(pAdapter, TRUE)` and set
   `wlanSuspendParam->configuredMcstBcstFilterSetting`.

Shipped USB INI sets both offloads on:
`WCNSS_qcom_cfg.usb.ini:93` (`hostArpOffload=1`) and `:101`
(`hostNSOffload=1`), against code defaults of 0
(`wlan_hdd_cfg.h:1255`, `:1284`). **Consequence, stated narrowly:**
starting from INI `McastBcastFilter=3`, the broadcast bit is
cleared in both paths above; the multicast bit is cleared by
path (1) always (when NS offload INI is on) and by path (2) only
when `ns_offload_enable` is true at suspend time. The archive
therefore does **not** prove that firmware drops all
multicast/broadcast traffic while suspended under the shipped
INI; the effective value is path- and state-dependent (0, 1).
Any claim stronger than that would need runtime logs (§8).

A further gate: the PMC power-state callback that reapplies the
filter on BMPS entry is only registered when power-save offload
is **off** — `wlan_hdd_early_suspend.c:1737-1745`
(`if (!cfg_ini->enablePowersaveOffload) pmcRegisterDeviceStateUpdateInd(…)`,
with a `/* TODO: For Power Save Offload case */`). The shipped
USB INI sets `gEnablePowerSaveOffload=1` (`WCNSS_qcom_cfg.usb.ini:484`,
see §3), so this callback registration is skipped in the shipped
configuration; the `hdd_conf_suspend_ind` path in (3) is the one
that applies.

### 2.3 Multicast address list (`ndo_set_rx_mode`): compiled in, gated off by shipped INI

Generic mechanism (compiled in unconditionally in this tree:
`wlan:…/Kbuild:923` `-DWLAN_FEATURE_PACKET_FILTERING` in the global
`CDEFINES`):

- `wlan:…/CORE/HDD/src/wlan_hdd_main.c:10311-10313` registers
  `ndo_set_rx_mode = hdd_set_multicast_list` (kernel >3.1 branch).
- `__hdd_set_multicast_list` (`wlan_hdd_main.c:10171-10255`):
  `IFF_ALLMULTI` ⇒ `mc_cnt = 0` (allow all, :10196-10200);
  `mc_count > max_mc_addr_list` ⇒ allow all, return (:10208-10213);
  otherwise copies the list, skipping the IPv6 router-solicitation
  address `33:33:00:00:00:02` and any `addr_filter_pattern` match
  (:10222-10235), then calls `wlan_hdd_set_mc_addr_list(true)`.
- `wlan_hdd_set_mc_addr_list`
  (`wlan:…/CORE/HDD/src/wlan_hdd_wext.c:10554-10649`) sends the
  list via `sme_8023MulticastList` **only if**
  `cfg_ini->fEnableMCAddrList` is set (:10579); otherwise it logs
  `"gMCAddrListEnable is not enabled in INI"` (:10649).

That gate is off in the shipped configuration: code default 0
(`wlan_hdd_cfg.h:2065-2068`, “Default: Disable”), and
**`gMCAddrListEnable` appears in neither shipped INI** (text search
of both `WCNSS_qcom_cfg*.ini` files: no match). So as packaged,
the kernel multicast list is collected by HDD but not sent to
firmware. This is a build-configuration “off”, not absence of code.

### 2.4 mDNS offload (firmware responder): triple-gated, off for this USB build

The large `wlan_hdd_mdns_offload.c` (~1,400 lines) implements an
**AP-side** mDNS responder offload (FQDN/unique-FQDN + A/TXT/PTR/
SRV response packing → SME → firmware). It is gated three times:

1. **Compile gate (SDIO only):** `wlan:…/Kbuild:185-189` sets
   `CONFIG_MDNS_OFFLOAD_SUPPORT := 1` only under
   `CONFIG_QCA_WIFI_SDIO=1` (itself set only by
   `CONFIG_CLD_HL_SDIO_CORE=y`, `Kbuild:9-12`); `-DMDNS_OFFLOAD`
   follows at `Kbuild:1012-1013`. The `nt-r1072` config is USB
   (`config.nt-r1072:54`), and no SDIO flag is set in the packaged
   build scripts.
2. **Call-site gate (SoftAP start + DHCP-server offload):**
   `wlan:…/CORE/HDD/src/wlan_hdd_cfg80211.c:14249-14255` calls
   `wlan_hdd_set_mdns_offload()` only `#ifdef DHCP_SERVER_OFFLOAD`
   (SDIO-only define, `Kbuild:1000-1003`) **and**
   `iniConfig->enableDHCPServerOffload`.
3. **INI gate:** `wlan_hdd_cfg.h:3237-3247` — default
   `CFG_MDNS_OFFLOAD_SUPPORT_DEFAULT (CFG_MDNS_OFFLOAD_SUPPORT_MIN)`
   i.e. 0 = “Disable mDNS (Default)”; and
   `wlan_hdd_mdns_offload.c:1323-1332` returns `FALSE` unless
   enabled **and** an FQDN/unique-FQDN is configured. Neither
   shipped INI contains any `gMDNS*` entry (text search: no match).

If compiled out, the stub is a no-op:
`wlan:…/CORE/HDD/inc/wlan_hdd_mdns_offload.h:35-41`.
**Conclusion:** in the packaged `nt-r1072` USB build there is no
evidence of an active firmware mDNS responder, and nothing in
this path filters station-mode mDNS queries. (It also could not
be a responder for a station interface: its only call site is
SoftAP BSS start.)

### 2.5 WoW mDNS/SSDP/LLMNR pattern: code default on, shipped INI off

The only explicit mDNS-address handling in the qcacld host code
is the default WoW (wake-on-WLAN) discovery pattern:

- `wlan:…/CORE/SERVICES/WMA/wma.c:22838-22844`
  (`wma_configure_ssdp`): “Setup multicast pattern for mDNS
  224.0.0.251, SSDP 239.255.255.250 and LLMNR 224.0.0.252” —
  returns immediately (`"mDNS, SSDP, LLMNR patterns are disabled
  from ini"`, :22841) if `!wma->ssdp`.
- If enabled, either the SSDP multicast MAC `01:00:5e:7f:ff:fa`
  is added as an MC-list filter (`wma_configure_mc_ssdp`,
  :22792-22826) when `enable_mc_list` is set, or a WoW byte
  pattern `{0xe0,0x00,0x00,0xf8}` / mask `{0xf0,0x00,0x00,0xf8}`
  at offset 30 is installed (`wma_configure_wow_ssdp`,
  :22762-22777). `enable_mc_list` itself comes from
  `gMCAddrListEnable` (`wma.c:7589`, fed by
  `wlan:…/CORE/VOSS/src/vos_api.c:593-595`).

Shipped INI disables it: code default is on
(`wlan_hdd_cfg.h:1257-1260`, `CFG_ENABLE_HOST_SSDP_DEFAULT (1)`),
but both INIs set `ssdp = 0`
(`WCNSS_qcom_cfg.usb.ini:547`, with the mDNS/SSDP/LLMNR comment at
:540-545; `WCNSS_qcom_cfg.ini:523ff` same). `wma_configure_ssdp`
is only reached during STA WoW setup (`wma.c:22902`). **As
packaged, neither the MC-list nor the WoW-byte-pattern form of
this discovery filter is installed.**

### 2.6 Runtime overrides exist in code; no userspace in these archives calls them

- WEXT dynamic filter: `__iw_set_dynamic_mcbc_filter`
  (`wlan_hdd_wext.c:9872-9992`) accepts `mcastBcastFilterSetting`
  0-3 (or 4/5 = MC-list set/clear under `WLAN_FEATURE_PACKET_FILTERING`,
  :9892-9936) and applies immediately if suspended (:9948-9988);
  `__iw_clear_dynamic_mcbc_filter` (:10007-10070) resets to the
  INI value (`:10024`).
- WEXT power params: parameter type 3 = “Broadcast Multicast
  Filter” (`wlan_hdd_wext.c:11503`, handled :11555-11556) via
  `sme_SetPowerParams`.
- Text search of `connman:` and `wt:` found **no caller** of
  either (see §6). Whether the device's actual userspace (not in
  these archives) sets these at runtime is undeterminable here.

Note on a similarly-named but unrelated knob:
`gMulticastHostFwMsgs` (INI `=0`, `WCNSS_qcom_cfg.usb.ini:674`;
code default 1, `wlan_hdd_cfg.h:3517-3520`) only controls
multicast **logging** (`vos_set_multicast_logging`,
`wlan:…/CORE/HDD/src/wlan_hdd_cfg.c:7533`). It is not a filter.

---

## 3. qcacld-new (`wlan:`) — suspend / power defaults

### 3.1 Code defaults vs shipped USB INI

| Knob | Code default (generic) | `WCNSS_qcom_cfg.usb.ini` (build-specific) | `WCNSS_qcom_cfg.ini` (non-USB ref.) |
|---|---|---|---|
| `gEnableSuspend` | 1 = standby (`wlan_hdd_cfg.h:131-134`) | **3** = Mcast/Bcast filter (:28) | 3 (:26) |
| `gEnableImps` | 1 (`wlan_hdd_cfg.h:149`) | 1 (:8) | 1 |
| `gEnableBmps` | 1 (`wlan_hdd_cfg.h:170`) | **0** (:22) | 1 (:20) |
| `gEnablePowerSaveOffload` | 0 = off (`wlan_hdd_cfg.h:2480-2483`; decode :2472-2479) | **1** = legacy PS, deep-sleep disabled (:484) | 2 = QPower (:451) |
| `gEnableWoW` | 3 = magic+pattern (`wlan_hdd_cfg.h:2580-2583`) | commented out, default applies (:513-519) | commented out |
| `gRuntimePM` | 0, only under `FEATURE_RUNTIME_PM` (`wlan_hdd_cfg.h:1262-1266`) | absent; feature itself needs `CONFIG_BUS_AUTO_SUSPEND=y` (`Kbuild:1404-1406`), not set in `config.nt-r1072` | absent |
| `gRuntimePmEnableBcastPattern` | 0 (`wlan_hdd_cfg.h:1231-1234`; intent comment :1222-1230) | absent ⇒ 0 | absent |

Suspend-value mapping: `wlan_hdd_power.h:49-55`
(1 standby, 2 deep-sleep, 3 Mcast/Bcast filter).

### 3.2 Early-suspend standby/deep-sleep paths are compiled out as packaged

`hdd_enter_standby` (`wlan_hdd_early_suspend.c:237-330`, disassociates
via `sme_RequestStandby`) and `hdd_enter_deep_sleep` (:345-426,
disconnect + `vos_stop`) are only reachable under
`#ifdef SUPPORT_EARLY_SUSPEND_STANDBY_DEEPSLEEP` (:1605-1620,
:1641-1646, :1827ff, :1889ff). **That macro is never defined** in
any `Kbuild`/`Makefile`/`config.*` file in `wlan_KO.tar.gz`
(text search: only the four use sites in `wlan_hdd_early_suspend.c`).
With the shipped value 3 they would not trigger anyway; the
applicable suspend action as packaged is the §2.2 filter/offload
configuration plus TX-queue stop (`wlan_hdd_early_suspend.c:1622-1633`).

### 3.3 USB bus suspend (HIF layer)

- `wlan:…/CORE/SERVICES/HIF/USB/if_usb.c:630-634`: usb_driver
  `.suspend/.resume/.reset_resume` registered under `ATH_BUS_PM`
  (defined: `Kbuild:192` `CONFIG_ATH_BUS_PM := 1`, :1226-1227
  `-DATH_BUS_PM`); **`.supports_autosuspend = false`** (:634).
- `hif_usb_suspend` (`if_usb.c:523-573`): cancels scans, drains
  TX (`ol_txrx_get_tx_pending_hl` loop), pauses TXRX, sets
  `suspend_state=1`, flushes USB. It calls `hdd_suspend_wlan`
  only under `WLAN_LINK_UMAC_SUSPEND_WITH_BUS_SUSPEND`
  (declarations guarded at :518-521, :577-580); no definition of
  that macro was found in the packaged `nt-r1072` config/`Kbuild`.
- `hif_usb_resume` (:581-613) reverses: `suspend_state=0`, restart
  RX pipes, unpause TXRX. `hif_usb_reset_resume` (:382-390) also
  calls the cfg80211 resume path.

So for this build, USB system suspend and the cfg80211/early
suspend (WoW/filter) paths are **separate** mechanisms; the
archive does not show them linked.

### 3.4 Station power-save default is ON in this build system

`wlan:QCA9379/drivers/Makefile:47-49` forces
`CONFIG_CFG80211_DEFAULT_PS=y` when unset (-> `-D…` at :89),
which sets `WIPHY_FLAG_PS_ON_BY_DEFAULT`
(`wlan:…/drivers/cfg80211/net/wireless/core.c:425-426`) and hence
`wdev->ps = true` on interface creation (:1014-1017). Contrast
ath6kl `ss` below (§4.3), where the same flag is set but
`wdev->ps` is forced false. (Different drivers/products; the
contrast does not by itself identify the VL350 driver.)

---

## 4. ath6kl (`ath:`) — multicast, mDNS and suspend/power

### 4.1 No mDNS code, no multicast-list filtering, unused WMI IDs

- Text search of `ath:WLAN-AIO/drivers/ath6kl` (`*.c/*.h`) for
  `mdns`: **0 hits**. For `224.0.0.251` / SSDP discovery patterns:
  none. There is no INI-file concept in this driver at all.
- `ath:WLAN-AIO/drivers/ath6kl/main.c:3989-3995`:
  `ath6kl_netdev_ops` has **no** `ndo_set_rx_mode` /
  `ndo_set_multicast_list` (only open/stop/start_xmit/get_stats/
  do_ioctl). The kernel multicast list is never consumed.
- WMI multicast-filter command IDs exist as enums
  (`ath:WLAN-AIO/drivers/ath6kl/wmi.h:588-589,607`:
  `WMI_SET_MCAST_FILTER_CMDID`, `WMI_DEL_MCAST_FILTER_CMDID`,
  `WMI_MCAST_FILTER_CMDID`) but **no sender exists** in the tree
  (text search: definitions only). They cannot be cited as an
  active filter.
- The multicast handling that **does** exist is AP-side TX
  power-save queuing/classification, not RX discovery filtering:
  `ath:…/ath6kl/txrx.c:54` (`is_multicast_ether_addr` on TX),
  `:102-117,319-329` (`_powersave_ap_tx_multicast`, separate PS
  queue for multicast/broadcast to sleeping AP clients), and
  WoW/ARP handling in `wmi.c:3493ff` (rejecting multicast IPs for
  ARP-offload address). None of these filters incoming mDNS in
  station mode.

### 4.2 Generic ath6kl suspend architecture (present, largely gated off in `ss`)

- Modes: `ath:…/ath6kl/cfg80211.h:20-23`
  (`ATH6KL_CFG_SUSPEND_DEEPSLEEP/CUTPOWER/WOW`).
- Dispatcher `ath6kl_cfg80211_suspend` (`cfg80211.c:4381-4463`):
  WOW (via `ath6kl_wow_suspend`, :4028ff — programmes WoW patterns
  from `cfg80211_wowlan` and sets WOW mode, ARP/GTK offload
  filters), DEEPSLEEP (`ath6kl_cfg80211_deepsleep_suspend`,
  :4308ff — dormant interfaces, stop-all), CUTPOWER (HW stop).
  `ath6kl_cfg80211_need_suspend` (:4270ff) refuses suspend if any
  vif is AP mode.
- cfg80211 registration: `.suspend/.resume` ops at
  `cfg80211.c:6433ff` under `#ifdef CONFIG_PM`; WoWLAN capability
  flags/pattern limits at :6977-6999 under the same guard.
- Android/USB-autosuspend variants are guarded by
  `#if defined(CONFIG_ANDROID) || defined(USB_AUTO_SUSPEND)`
  (e.g. `ath6kl_android_enable_wow_default`, `cfg80211.c:7497ff`,
  which installs `wow.any=true` + self-MAC patterns;
  `ath6kl_android_need_wow_suspend`, :7555ff). In this tree
  `CONFIG_ANDROID` is `#undef`'d
  (`ath:…/ath6kl/core.h:23-28`) and **no `USB_AUTO_SUSPEND`
  definition exists** in the `ss` build scripts or
  `drivers/Makefile` (text search: uses only). Those Android/
  autosuspend WoW-default paths are therefore inert as packaged;
  WoW patterns could still be set via nl80211 (`ath6kl_set_wow_mode`,
  `cfg80211.c:6210-6312`) or the `wow_pattern` debugfs file
  (`debug.c:4129-4242`) — neither is exercised by userspace in
  these archives (§6).

### 4.3 Build-specific `ss` overrides (the active behaviour)

1. **Custom USB suspend (Samsung `ss`):**
   `config.ss:26` `USB_CUSTOMIZE_SUSPEND=y` →
   `ath:…/drivers/Makefile:154-155` (`-DUSB_CUSTOMIZE_SUSPEND=y`).
   Effect in `ath:…/ath6kl/usb.c`:
   `suspend_idx` initialised 1 (:2800, reset to 1 on probe :2812);
   `ath6kl_usb_pm_suspend` under `USB_CUSTOMIZE_SUSPEND`
   (:3065-3072) — first suspend: `suspend_idx=0; return 0`
   (no-op); second consecutive suspend: `ath6kl_usb_remove()`.
   This short-circuits **before** the generic WOW/DEEPSLEEP
   dispatch at :3074ff. Resume (:3106-3114) and reset_resume
   (:3146ff) re-probe if `ath6kl_usb_bus_state != 1`.
   Contrast qcacld: `.supports_autosuspend = false` (`if_usb.c:634`)
   vs ath6kl `true` (`usb.c:3207`) — but with customize-suspend
   active, runtime-autosuspend behaviour in the `ss` build depends
   on the (compiled-out, §4.2) `USB_AUTO_SUSPEND` probe code
   (`usb.c:2909-2916`) and on kernel PM config outside the archive.
2. **SWOW (debugfs-triggered WoW):** `config.ss:29`
   `CONFIG_SWOW_SUPPORT=y` → `drivers/Makefile:69-70`.
   `swow_start` debugfs write with option 0 (Indoor) calls
   `swow_set_suspend(vif,1)` (`debug.c:6663-6685`), which invokes
   `ath6kl_usb_suspend` with `wow_setting.disconnect=1,
   gtk_rekey_failure=1` — no multicast/mDNS pattern. Files are
   created only under `CONFIG_SWOW_SUPPORT` (`debug.c:7433-7450`).
   Nothing in the archives writes these at boot.
3. **Power-save default OFF:** `wdev->ps = false` forced
   (`ath:…/drivers/cfg80211/core.c:842-845`, §1.3), despite
   `drivers/Makefile` also forcing `CONFIG_CFG80211_DEFAULT_PS=y`
   under its `ifndef` (same pattern as `wlan:` §3.4). The forced
   assignment in the shipped tree wins at interface creation.
   Station PS params are still programmed at connexion
   (`ath:…/ath6kl/init.c:842-851`, `ath6kl_wmi_pmparams_cmd`), and
   stop puts interfaces in `REC_POWER` (`cfg80211.c:6468ff`) —
   i.e. PS machinery exists but default-on is disabled.

### 4.4 What ath6kl does *not* show

No equivalent of qcacld's `McastBcastFilter`, host ARP/NS offload
filter rewriting, SSDP/mDNS WoW pattern, or INI-driven suspend
mapping was found in `ath:` ath6kl. Its suspend-time packet
selection is entirely “WoW patterns supplied by (absent)
userspace, or nothing” plus the `ss` remove-on-second-suspend
behaviour above.

---

## 5. Firmware boundary (applies to both drivers)

Both archives ship binary firmware whose behaviour is **not**
determinable from the host source read here:

- `wlan:` `drivers/firmware/WLAN-firmware/{athwlan,fakeboar,otp,utf}.bin`
  plus `firmware_bin/WCNSS_cfg.dat` (10,234-byte binary, not
  decoded) and the two INIs; `rome_usb_fw_to_h`
  (`Makefile.nt-r1072:22-31`) converts these to C headers at build
  time (including `WCNSS_qcom_cfg.usb.ini` → `qcom_cfg.h`).
- `ath:` `drivers/fw/firmware/AR6004/hw*` blobs converted by
  `firmware_toarray` (`drivers/Makefile`, `firmware_toarray` target).

Host calls such as `sme_ConfigureRxpFilter`, `WMI_SET_MCASTBCAST_FILTER`,
WoW pattern installs, and host-offload requests name the
*intended* firmware state; whether/how firmware applies them
(e.g. RXP drop vs host wake) is a firmware property not evidenced
in these files. No firmware was executed or disassembled.

---

## 6. Related packages

- **`connman:`** — no multicast-address, mDNS, or WoWLAN handling
  found (text search: `multicast` only in `src/rtnl.c:1223-1224`
  IFA_MULTICAST debug printing and IPv6 multicast-loop socket
  options `src/inet.c:1659,2092`; `mdns`/`5353`: 0). Its
  suspend-related code is Tizen-TV-gated DHCP state, not WLAN
  filtering: `src/manager.c:268-289` (`Suspend` D-Bus property
  `#if defined TIZEN_TV_PRODUCT`, sets suspend flag / calls
  `connman_network_pre_wakeup`, `src/network.c:1307ff`);
  `gdhcp/client.c:3040` suppresses DHCP RELEASE while suspended.
  Shipped `src/main.conf:22` `BackgroundScanning=false`,
  `:83` `SingleConnectedTechnology=true`. ConnMan neither
  joins multicast groups for discovery nor installs WoW patterns
  in this tree.
- **`wt:` wireless_tools.29** — upstream tool only. Its sole
  multicast-power feature is WEXT `iwconfig power … multicast`
  setting `IW_POWER_MULTICAST_R` (“Repeat multicasts”,
  `wt:wireless_tools.29/iwconfig.c:1088-1089`, `iwlib.c:1810-1820`)
  — a repeater-mode flag, not an RX filter, with no evidence of
  use in any shipped script in these archives.
- **`linux-4.1.10.tgz`** contains a generic upstream in-tree
  ath6kl (`drivers/net/wireless/ath/ath6kl/{usb,cfg80211,…}.c`)
  and ath10k/ath5k trees. The vendor `WLAN-AIO` ath6kl (§4)
  differs from upstream precisely in the `ss` customisations
  (USB_CUSTOMIZE_SUSPEND, SWOW, patch set, multiple bundled
  cfg80211 versions). Upstream files in the kernel tarball must
  not be cited as the `ss` build's behaviour.

---

## 7. Build-specific vs generic — summary

| Behaviour | Generic code capability | Shipped `nt-r1072` USB (`wlan:`) | Shipped `ss` (`ath:`) |
|---|---|---|---|
| Drop all mcast+bcast at suspend (`McastBcastFilter=3`) | Default 0 = none (`wlan_hdd_cfg.h:1206`) | INI 3, **but** ARP/NS offload INI=1 rewrite bits at suspend (§2.2); PMC callback unregistered (PS-offload=1) | n/a — no such knob |
| Kernel MC address list → FW | Compiled in (`Kbuild:923`) | Gate `gMCAddrListEnable` default 0, absent in INIs ⇒ not sent (§2.3) | No `ndo_set_rx_mode` at all (§4.1) |
| Firmware mDNS responder offload | SDIO/AP only (§2.4) | USB build: compiled out / stub; INI entries absent | No code (0 hits) |
| WoW mDNS/SSDP/LLMNR pattern | Default on (`wlan_hdd_cfg.h:1260`) | INI `ssdp=0` ⇒ disabled (§2.5) | Only via userspace WoW/debugfs; none shipped (§4.2) |
| Suspend mapping | Default 1=standby (`wlan_hdd_cfg.h:131-134`) | INI 3 = filter (§3.1); standby/deepsleep compiled out (§3.2) | USB: 1st suspend no-op, 2nd removes iface (§4.3.1) |
| USB autosuspend | qcacld `false` / ath6kl `true` | `supports_autosuspend=false` (`if_usb.c:634`) | `true` (`usb.c:3207`) but customize-suspend dominates |
| Station PS default | cfg80211 flag mechanism | ON (`drivers/Makefile:47-49` → `core.c:1014`) | OFF forced (`cfg80211/core.c:842-845`) |
| Runtime PM | `FEATURE_RUNTIME_PM`/`gRuntimePM` default 0 | Feature needs `CONFIG_BUS_AUTO_SUSPEND=y`, unset (§3.1) | `USB_AUTO_SUSPEND` never defined (§4.2) |

**Bottom line supported by the archives:** neither packaged
driver build, as configured by its shipped files, installs an
active mDNS-specific RX filter or responder for a station
interface. qcacld has the machinery but every mDNS/multicast
gate is either default-off, INI-off (`ssdp=0`,
`gMCAddrListEnable` absent, no `gMDNS*`), SDIO-only by compile
gate, or rewritten by host-offload at suspend. ath6kl `ss` has
no mDNS/multicast-list code path and replaces generic USB
suspend with a Samsung remove-on-second-suspend behaviour.
This is a statement about these archives' configurations only —
not about device runtime state, userspace outside the archives,
or firmware-internal filtering (§5, §8).

---

## 8. Limits (non-speculative)

- **Source-only.** No compiled `.ko`, no generated `config.h`/
  `.config`, no built rootfs or RPM in either archive. Outer
  Samsung build steps could pass defines not present here
  (e.g. `CONFIG_BUS_AUTO_SUSPEND`, `CONFIG_CLD_HL_SDIO_CORE`,
  kernel `CONFIG_PM`/`CONFIG_HAS_EARLYSUSPEND`,
  `KBUILD_EXTRA`); every conditional depending on those is
  reported as unresolved, not guessed.
- **Missing patch files (`wlan:`).** `nt-r1072-002-qcacld_ss.patch`
  / `-006-cfg80211.patch` are referenced
  (`Makefile.nt-r1072:52-59`) but absent; their effect, if
  applied before packaging, is unknown from the archive.
- **Firmware not analysed** beyond file inventory (§5).
  `WCNSS_cfg.dat` is binary and was not decoded.
- **On-device INI may differ.** The packaged install path is
  `lib/firmware/wlan/qcom_cfg.ini` (§1.1); a device's actual
  file, and any runtime WEXT overrides (§2.6), are not in these
  archives.
- **Which driver shipped in VL350 is undetermined.** Both
  archives sit in the same collection folder; neither contains
  a VL350 identifier tying it to `VL350WWB-1005.1`.
- Search-based absence claims are over decodable text
  (`*.c/*.h/*.ini/*.txt`, makefiles, configs) in the extracted
  members, adequate for the line-cited files, not a proof about
  binary blobs or generated headers.

---

## 9. Future discriminating observations

Read-only identification only; none performed for this note.
Each item helps discriminate between specific branches above; a match
supports a branch rather than proving the shipped driver or build:

1. **Driver identity on a unit** (module name `wlan` vs
   `ath6kl_usb`; USB IDs `0cf3:9379`/`04e8:20a5` (`if_usb.c:617-618`)
   vs `04e8:2085` (`usb.c:3185`); firmware path
   `lib/firmware/wlan/qcom_cfg.ini` vs `lib/firmware/ath6k/…`)
   matching these supports (does not by itself prove) §1/§4
   applicability; mismatches or multiple matches leave driver/build
   unresolved.
2. **Device INI diff** for exactly these keys —
   `McastBcastFilter`, `gEnableSuspend`, `hostArpOffload`,
   `hostNSOffload`, `ssdp`, `gMCAddrListEnable`, `gMDNS*`,
   `gEnablePowerSaveOffload`, `gEnableBmps` — compares
   shipped-archive config with device config (§2.1-2.5, §3.1).
   Presence of a `gMCAddrListEnable=1` or `ssdp=1` on device
   would flip §2.3/§2.5 conclusions. Absence of these keys cannot
   confirm the runtime defaults: build flags/compile-time options and
   runtime overrides (e.g. §2.6 WEXT paths) could still change the
   effective behaviour, so record build/override evidence too.
3. **Documented log export** (vendor route only) searched for
   the exact strings: `configuredMcastBcastFilter`,
   `mDNS, SSDP, LLMNR patterns are disabled from ini`,
   `gMCAddrListEnable is not enabled in INI`,
   `[QCA9379] hif_usb_suspend`, `ath6kl_usb_bus_state`.
   Matches support the §2.2 rewrite paths or §4.3.1
   customize-suspend path without any probing. Absence of log
   messages is inconclusive (logging may be disabled, filtered or
   rotated, or the path not exercised) and does not rule out a branch.
4. **Interface-create PS default** via a documented read-only
   interface (`wdev->ps` true in qcacld build §3.4 vs forced
   false in ath `ss` §4.3.3) supports (rather than proves) the
   corresponding cfg80211 build; build flags/overrides may alter it.
5. **Second-consecutive-suspend behaviour** (interface remains
   vs removed/re-probed) supports (rather than proves) ath `ss`
   USB_CUSTOMIZE_SUSPEND (§4.3.1) vs qcacld HIF suspend (§3.3)
   — observable from ordinary suspend/resume logs, no new
   configuration needed; build flags or kernel PM configuration
   could affect the observed behaviour.
