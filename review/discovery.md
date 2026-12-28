# Discovery — systemd / ConnMan / dnsmasq archives in `18_AV_HawkA_Tizen4.0`

**Scope of this note:** read-only inspection of `systemd.tar.gz`,
`systemd.tgz`, `connman.zip` and `dnsmasq.zip` in
`18_AV_HawkA_Tizen4.0/`, for (a) actual service startup configuration,
(b) Samsung/mDNS and time handling, and (c) clues relevant to the VL350
Spotify Connect diagnosis in `spotify_investigation.md`.
No archive member was executed, no vendor script was run, and no
vulnerability exploration was performed. Members were listed and text
files read in memory.

**In this note:** archive inventory (§1); systemd startup and mDNS/time
findings (§2–4); ConnMan and dnsmasq (§5–6); negative evidence and
diagnostic implications (§7–8); limits (§9).

---

## 1. Archive inventory (exact)

| Archive | Bytes | SHA-256 | Internal version evidence | Members |
|---|---:|---|---|---|
| `systemd.tar.gz` | 4,954,041 | `2d270af44f984e5b1ff75848b75c8421367016205788559bbfba801390cbae99` | `configure.ac`: `AC_INIT([systemd],[219],…)`; `packaging/systemd.spec:18,22` `Version: 219` | 2,043 (1,765 files, 146 dirs, 132 symlinks); all under `TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[IMPORT]/platform/upstream/systemd/` |
| `systemd.tgz` | 4,899,718 | `99861b8171645b24d8d8f398f3a11829cfebd6d21acb2462bb4a2c39a6cae5cb` | same: systemd **219** (`configure.ac`, `packaging/systemd.spec:22`) | 1,858 (1,719 files, 139 dirs, 0 symlinks); all under `systemd/` |
| `connman.zip` | 842,796 | `443bc593a22a7c8aa67007334d9174f55b829da7d13317522b2ff1b975a79549` | `packaging/connman.spec:7` `Version: 1.29_07.52+tv`; `configure.ac:2` `AC_INIT(connman, 1.29)` | 321 (293 files decoded as text) |
| `dnsmasq.zip` | 719,918 | `fee091d007006d0e028c646e018f29dab5a4cf8d6a18fce716bcc230ac0ddf47` | `packaging/dnsmasq.spec:3` `Version: 2.74, Release: 1`; `VERSION` file literally `(HEAD, tag: v2.74, origin/master, origin/HEAD, master)` | 135 |

Member timestamps: systemd archives 2017‑05‑16 (`systemd.tgz`) and
2017‑05‑31 (`systemd.tar.gz`); `connman.zip` 2017‑05‑15;
`dnsmasq.zip` 2017‑05‑12. All four are **source trees with packaging
specs**, not built RPMs, binaries, or a device rootfs. There is no
`config.h`, no built unit with `@…@` substitutions applied, and no
runtime state (`/etc/systemd/system/*.wants`, `/var/lib/connman/*`)
in any of them.

**Provenance limitation.** The containing folder is labelled
`18_AV_HawkA_Tizen4.0`, yet `systemd.tar.gz` internally declares
`TIZEN_3.0/[MAIN2017]/…/platform/upstream/systemd`. The VL350 reports
platform `tizen30` (`spotify_investigation.md` §1). These archives
therefore cannot by themselves prove which exact build shipped in
VL350 firmware `VL350WWB-1005.1`.

**Unresolved build variables.** Several spec branches depend on
macros *not defined in the archives*: `%{_unitdir}`, `%{_prefix}`,
`%{profile}`, `%{VD_PRODUCT_TYPE}`, `%{_lib}`, `%{TZ_SYS_VAR}`,
`%{?enable_connman_features}` / `%connman_features`, and the `kdbus`
`%bcond_with`. Statements below separate unconditional spec lines
from these conditional branches.

---

## 2. systemd — the two archives compared

After normalising the differing top‑level prefix, **1,695 entries are
byte‑identical, 143 common files differ, and 205 entries exist only in
`systemd.tar.gz` vs 20 only in `systemd.tgz`** (mostly `.gitignore`
files, `Makefile` symlinks → `../Makefile`, and `.in` vs `.m4.in`
unit‑template renames). Crucially:

- `src/resolve/` (41 common files), `src/timesync/` (10) and
  `src/network/` (50): **0 differing files** between the archives.
  The mDNS/time code analysed in §3–4 is therefore the same in both.
- `packaging/systemd.spec`, `packaging/systemd.manifest`,
  `Makefile.am`, `configure.ac`, `src/core/system.conf`,
  `src/journal/journald.conf` and 57 entries under `units/` differ.

### 2.1 Relevant differences

| Area | `systemd.tar.gz` | `systemd.tgz` |
|---|---|---|
| Spec configure (`%build`) | `--disable-timesyncd --disable-resolved --disable-networkd` (lines 165–167); also `--disable-timedated` (WITH_TIMEDATED=0), `--disable-polkit`, `--disable-machined`, `--disable-importd`, `--disable-gcrypt`, `--disable-hwdb`, `--disable-sysusers`, `--disable-firstboot`; `--with-smack-run-label=System::Privileged` (178); `--disable-logind` only `%if ! %{?with_multiuser}` (179–181, `with_multiuser=1` at line 14) | Same three disables at **lines 155–157**; additionally unconditional `--disable-logind`, `--disable-hostnamed`, `--disable-polkit`, `--disable-pam`, `--disable-ldconfig`, `--disable-utmp`, `--disable-kmod`, `--disable-ima`, `--disable-efi`, `--disable-binfmt`, `--disable-vconsole`, `--disable-quotacheck`, `--disable-localed`, `--disable-plymouth`, `--disable-myhostname` (164–194); `--with-smack-run-label=System` (163) |
| Spec `%install` deletions | Removes `sysinit.target.wants/{dev-hugepages.mount,sys-fs-fuse-connections.mount,systemd-binfmt.service,systemd-modules-load.service,systemd-ask-password-console.path}` and `multi-user.target.wants/systemd-ask-password-wall.path` (274–279); installs `packaging/500.systemd_upgrade.sh` to `/usr/share/upgrade/scripts` (317–318; text only read, not run) | Same deletions **plus** `serial-getty@.service`, `local-fs.target.wants/systemd-remount-fs.service`, `timers.target.wants/systemd-tmpfiles-clean.timer` (293–295); removes `systemd-logind.service` files (306–308); creates `multi-user.target.wants/user@.service` symlink (310–311) and `syslog.service → systemd-journald.service` (314); installs `packaging/init.wrapper` as `/sbin/init` target (218–219; text only read, not run) and `systemd.notstrip` to `/etc/notstrip/` (283–284) |
| Spec scriptlets | `%post`: machine‑id setup, `daemon-reexec`, start udevd (334–340) — **no `systemctl preset`** | Same, plus `%post` line 362 `systemctl mask ttrace-marker.service`, and a long `%posttrans` deleting many `/usr/lib/systemd/user/*` units (385–410+) |
| `src/core/system.conf` | All logging defaults commented (upstream): `#LogTarget=`, `#DefaultStandardOutput=journal`, `#DefaultStandardError=inherit` | **Active non‑upstream defaults:** `LogTarget=null`, `DefaultStandardOutput=null`, `DefaultStandardError=null`, `DefaultOOMScoreAdj=-900`, `DefaultLimitCORE=infinity`, `DefaultEnvironment="XDG_RUNTIME_DIR=/run"`, `RuntimeWatchdogSec=2` |
| `src/journal/journald.conf` | Active: `Storage=persistent`, `SplitMode=none`, `SystemMaxUse=0` | All three commented (upstream `auto`/defaults) |
| Network/time units | `units/systemd-{resolved,timesyncd,networkd}.service.in`; `WatchdogSec=1min` | `…service.m4.in` templates with `m4_ifdef(ENABLE_SYSUSERS,…)`; `WatchdogSec=3min`; otherwise same `WantedBy=` (see §2.2) |
| `packaging/` extras | `500.systemd_upgrade.sh`, `test-runner.c` (Samsung author line, see §6) | `init.wrapper`, `systemd.notstrip` |

`platform_restart/` (6 files) is present and **identical in both**:
`platform-restart.service` (`ExecStart=/usr/bin/systemctl isolate pr-action.target`,
`Requires/After=shutdown.target`), `platform-restart.target`,
`pr-action.target`, `pr-custom.target`, `cleanup-tmp.service`
(`WantedBy=pr-action.target`, umount/mount `/tmp`), `do-return.service`
(`WantedBy=pr-action.target`, `ExecStart=/usr/bin/systemctl default`).
No spec line in either archive installs `platform_restart/*` (no
matching `%install`/`%files` entry was found), so its presence in
the source tree is not evidence it is enabled on a device.

### 2.2 Actual startup configuration (the decisive point)

Three layers exist in the source, and they **contradict** each other
for the network/time daemons:

1. **Upstream templates + Makefile (would enable them).**
   `system-preset/90-systemd.preset:15-17` contains
   `enable systemd-timesyncd.service`, `enable systemd-networkd.service`,
   `enable systemd-resolved.service` (and line 32 disables
   `systemd-networkd-wait-online.service`). `Makefile.am` installs
   wants‑symlinks under `$(pkgsysconfdir)/system/…` *if the feature
   is compiled in*: timesyncd → `sysinit.target.wants`
   (tar.gz 5122 / tgz 5144), resolved → `multi-user.target.wants`
   (5473 / 5498), networkd → `multi-user.target.wants` +
   `sockets.target.wants` + `network-online.target.wants` for
   wait‑online (5697–5698 / 5722–5723).
   Unit templates themselves: `systemd-resolved.service.in:29`
   `WantedBy=multi-user.target`, `Type=notify`, `Restart=always`;
   `systemd-timesyncd.service.in:33` `WantedBy=sysinit.target`,
   `Before=time-sync.target sysinit.target`, `Wants=time-sync.target`;
   `systemd-networkd.service.in:31-32` `WantedBy=multi-user.target`,
   `Also=systemd-networkd.socket`.

2. **Packaging spec (disables all three at build time).**
   **Both** specs pass `--disable-timesyncd`, `--disable-resolved`,
   `--disable-networkd` (`systemd.tar.gz` spec 165–167;
   `systemd.tgz` spec 155–157), plus `--disable-timedated`
   (WITH_TIMEDATED=0 in both). Upstream `configure.ac` defaults are
   the opposite (timesyncd 1048–1054, resolved 1119–1125, networkd
   1137–1144 all default‑enabled unless `--disable-*`), so the
   disable is a deliberate Tizen packaging choice, not an upstream
   default. With the feature off, the `ENABLE_TIMESYNCD`/
   `ENABLE_RESOLVED`/`ENABLE_NETWORKD` conditionals exclude the
   binaries and the Makefile wants‑symlinks.

3. **Spec install/files (removes the enablement machinery anyway).**
   Both specs delete buildroot wants links:
   `rm -r %{buildroot}%{_sysconfdir}/systemd/system/*.target.wants`
   (tar.gz 225 / tgz 234), and both `%files` sections contain
   `%exclude %{_prefix}/lib/systemd/system-preset/90-systemd.preset`
   (tar.gz 504 / tgz 563). Neither `%post` runs `systemctl preset …`
   (the `%systemd_post` macro that would do so exists in
   `src/core/macros.systemd.in` but is not invoked by these specs).

**Conclusion for systemd startup:** *if* the VL350/Tizen build used
either spec as written, `systemd-resolved`, `systemd-timesyncd`,
`systemd-networkd` and `systemd-timedated` were **not built**, hence
not present to start, regardless of the preset file in the source
tree. This is the single most important startup finding. It must
still be verified on a real device (`systemctl list-unit-files`,
presence of `/usr/lib/systemd/systemd-resolved` etc.) because the
archives contain no built RPM/rootfs.

---

## 3. systemd-resolved and mDNS (219)

Even ignoring §2.2, systemd‑219‑resolved is **not an mDNS responder**:

- Config surface: `src/resolve/resolved.conf.in:13-16` has only
  `#DNS=`, `#FallbackDNS=@DNS_SERVERS@`, `#LLMNR=yes` (all commented).
  `resolved-gperf.gperf:17-19` parses only `Resolve.DNS`,
  `Resolve.FallbackDNS`, `Resolve.LLMNR`. **There is no `Mdns=`/
  `mDNS=` directive.**
- `man/systemd-resolved.service.xml:59-64`: “implements a caching
  DNS stub resolver and an LLMNR resolver and responder” — no mDNS.
- `TODO:297-299`: “mDNS/DNS‑SD / avahi compat / DNS‑SD service
  registration from socket units” listed as future work.
  `NEWS:799-800`: “In the next releases we intend to add a DNSSEC
  and mDNS/DNS‑SD implementation to systemd‑resolved.”
- Code: `DNS_PROTOCOL_MDNS` exists as an enum
  (`resolved-dns-packet.h:41`, string table `resolved-dns-packet.c:1463`)
  with matching stubs in `resolved-dns-scope.c:325-332` (`.local`
  suffix → `DNS_SCOPE_MAYBE`) and `resolved-dns-query.c:196`
  (single‑transaction split). But **no scope is ever created**:
  the only `dns_scope_new(` call sites (excluding the definition and
  header) create `DNS_PROTOCOL_DNS` (`resolved-link.c:89`,
  `resolved-manager.c:493`) and `DNS_PROTOCOL_LLMNR` v4/v6
  (`resolved-link.c:100,112`). There is no `manager_mdns_*`, no
  port‑5353 socket, and no `224.0.0.251`/`ff02::fb` handling in
  `src/resolve/`.
- What resolved *does* do: LLMNR. `resolved-manager.c:473`
  `m->llmnr_support = SUPPORT_YES` (default), `manager_llmnr_start`
  at 414–453/520, LLMNR UDP/TCP v4+v6 listeners; per‑link LLMNR
  scopes in `resolved-link.c:97-117`, gated by both link and manager
  support not being `SUPPORT_NO`. Hostname publication is LLMNR‑only.

Keyword counts (UTF‑8 text, both systemd archives, identical):
`mdns` 12 hits (1 in `resolved-manager.h:103` comment “hostname we
publish on LLMNR and mDNS”, rest the stubs/`NEWS`/`TODO` above),
`avahi` 19 hits — all in man pages, `NEWS`, `TODO`, one code comment
(`bus-match.c:794`) and `src/test/test-install.c:49` test fixture
(`avahi-daemon.service`). `zeroconf`: **0**. There is no Avahi
package, unit, or code in either systemd archive.

**Diagnostic implication:** absence of `_spotify-connect._tcp`
advertisements cannot be caused by “resolved’s mDNS being disabled”
in this codebase — resolved‑219 has no mDNS/DNS‑SD responder to
disable. If the VL350 ever advertised Spotify Connect, it did so
through a **different component not in these four archives**
(a Spotify receiver application, Avahi, or Samsung‑specific code),
whose startup failure would be invisible in systemd‑resolved logs.

---

## 4. systemd time handling (219)

- `src/timesync/timesyncd{,-manager,-conf}.c`: SNTP client.
  `timesyncd.conf.in:14-15` `#NTP=` / `#FallbackNTP=@NTP_SERVERS@`
  (commented); `timesyncd-gperf.gperf:17-19` keys `Time.NTP`,
  `Time.Servers`, `Time.FallbackNTP`; server priority in
  `timesyncd-manager.h:39-41` is system → link → fallback, link
  servers refreshed from `sd_network_get_ntp()` in
  `timesyncd-manager.c:1013`.
- Compile‑time fallback: `configure.ac:1056-1063`
  `--with-ntp-servers` default **`time1.google.com time2.google.com
  time3.google.com time4.google.com`**; neither spec overrides it
  (no `--with-ntp-servers=` line in either spec). Likewise resolved’s
  fallback DNS default is Google (`configure.ac:1127-1134`).
- `src/timesync/90-systemd.list` contains only
  `systemd-timesyncd.service` (the `ntp-units.d` mechanism read by
  timedated); both specs create the empty
  `/usr/lib/systemd/ntp-units.d/` dir (tar.gz 259 / tgz 268) but,
  per §2.2, timedated and timesyncd are both disabled in the build.
- `networkd` NTP propagation (`Network.NTP` in
  `networkd-network-gperf.gperf:48`, DHCP `sd-dhcp-lease.c` option
  42 handling, `sd_network_get_ntp` in `sd-network.c:92`) is likewise
  compiled out by `--disable-networkd`.

**Diagnostic implication:** on a build from these specs, *no*
systemd component sets the clock from NTP and *no* systemd
component passes DHCP NTP servers anywhere. Observed Samsung
`GET /openapi/timesync` HTTP 200 traffic (prior captures,
`spotify_investigation.md` §9) therefore cannot be
systemd‑timesyncd; it is Samsung‑service time sync (see §5.3).

---

## 5. ConnMan 1.29_07.52+tv

### 5.1 Startup configuration

Two unit templates and a spec‑driven symlink:

- `src/connman.service.in`: `After=net-config.service` (3),
  `DefaultDependencies=no` (4), `Type=dbus`, `BusName=net.connman`,
  `Restart=on-failure`,
  `ExecStart=@sbindir@/connmand -n --noplugin vpn` (10),
  `[Install] WantedBy=multi-user.target` (14). Note the
  `WantedBy=` is only a template for `systemctl preset/enable`;
  the spec (below) overrides the effective boot target.
- `src/connman_tv.service.in`: `DefaultDependencies=no`,
  `ExecStart=/usr/sbin/connmand --nodnsproxy --nodaemon --noplugin vpn` (8),
  `Restart=always`, `WantedBy=sysinit.target`.
- `packaging/connman.spec:155-179`: `%make_install` (which, via
  `Makefile.am:66-69` + `configure.ac:299-306`, already installs
  non‑TV `src/connman.service` to `--with-systemdunitdir`
  =`%{_libdir}/systemd/system`, spec 149), then if
  `%{profile}=="tv"` (164) overwrites `connman.service` with the
  TV variant (165–167). **Unconditionally** it creates
  `sysinit.target.wants/connman.service → ../connman.service`
  (175–179) and lists both in `%files` (235–239). Net effect:
  connmand is pulled in at **sysinit.target** (early; `basic.target`
  Requires sysinit), i.e. earlier than its own `WantedBy=multi-user`
  suggests. `%postun` runs `systemctl daemon-reload` (216); `%post`
  is empty except under `with kdbus` (207–211, busname wants link).
- Bus activation: if `with kdbus`, installs
  `resources/usr/lib/systemd/system/net.connman.busname`
  (`Service=connman.service`, spec 185); else installs
  `resources/usr/share/dbus-1/system-services/net.connman.service`
  (`Exec=@sbindir@/connmand -n`, `SystemdService=connman.service`,
  spec 187–188). Which branch a VL350 build took depends on the
  unresolved `kdbus` bcond.
- Shipped state/config: `resources/var/lib/connman/settings`
  installed to `%{TZ_SYS_VAR}/lib/connman/settings` (182–183):
  `OfflineMode=false`, **`[WiFi] Enable=false`**, Bluetooth/Wired/
  Cellular `Enable=true`. `src/main.conf` installed to
  `/etc/connman/main.conf` (191): active lines include
  `BackgroundScanning=false` (22), `PreferredTechnologies =
  wifi, ethernet, cellular` (57),
  `NetworkInterfaceBlacklist = veth, vmnet,…,usb,rndis,…` (65),
  `SingleConnectedTechnology=true` (83),
  `DHCPVendor = udhcpc1.21.1` (114). Build flags (108–151) include
  `--disable-bluetooth --disable-gadget --disable-ofono
  --disable-wispr --disable-dundee --disable-neard --disable-pacrunner`,
  `--enable-wifi=builtin --enable-telephony=builtin
  --enable-ethernet --enable-loopback --enable-ipv6`, and on ARM
  (`%ifarch %{arm}`, 98–100,121–144) `-DTIZEN_TV_PRODUCT
  -DTIZEN_ENABLE_SNAP`, bridge/snap‑vsie options; `%if
  VD_PRODUCT_TYPE=="AUDIO"` (102–104) adds `-DTIZEN_AUDIO_PRODUCT`.
  Spec also `Requires: net-config` (39) — the unit `After=` target
  above — which is **not in these archives**.

### 5.2 DNS handling — proxy, not mDNS

`src/dnsproxy.c` + `src/resolver.c`: by default
(`option_dnsproxy=TRUE`, `main.c:553,588-589,977`) connmand acts as
a DNS proxy for `127.0.0.1` (`doc/connman.8:70-77`), listeners created
per‑interface and on loopback at init (`dnsproxy.c:4274-4293`
`__connman_dnsproxy_init` adds listener for index of `lo`).
The TV unit passes `--nodnsproxy`, disabling this entirely
(`resolver.c:689-702` returns early; fallback to `resolv.conf`).
Keyword search of the whole zip: `mdns` 0, `avahi` 0, `zeroconf` 0,
`5353` 0, `224.0.0.251` 0, `.local` only as generic DNS‑domain code.
**ConnMan in this tree contains no mDNS responder or querier.**
`dnsproxy` is unicast DNS forwarding on port 53; it neither
publishes nor answers `_spotify-connect._tcp` service records.

### 5.3 Time handling — gated, multi‑path, not Samsung‑cloud by name

- Entry points are compile‑time gated in `src/main.c`:
  `__connman_clock_init()` (974–976) and `__connman_timeserver_init()`
  (984–986) run **only `#if defined TIZEN_TV_PRODUCT_ENABLE_NTP`**.
  `configure.ac:55-60`: that macro is defined only with
  `--enable-ntp`. Spec 145–147: `--enable-ntp` is passed **only**
  `%if ("%{VD_PRODUCT_TYPE}" == "LFD")`. For an AUDIO product
  (spec 102–104) it is not passed there; the only other possible
  source is the external `%connman_features` macro (118–120),
  whose expansion is not in the archive. **Whether a VL350 build
  compiled ConnMan NTP in therefore cannot be settled from these
  files alone** — it depends on `VD_PRODUCT_TYPE`/`profile`
  variables and an external macro.
- If enabled, `src/timeserver.c` builds the server list in
  `__connman_timeserver_get_all` (179–242), in priority order:
  (1) service `Timeservers.Configuration`, (2) service DHCP
  timeservers, (3) default‑service gateway, (4) persisted global
  timeservers (`load_timeservers`, 69–79/226–229), (5) `FallbackTimeservers`
  from main.conf (233–239, only in the `#if !defined
  TIZEN_TV_PRODUCT_ENABLE_NTP` branch — i.e. the fallback list is
  compiled out precisely when TV‑NTP is on; conversely the
  service/DHCP/gateway sources are compiled out when it is on,
  leaving only the global list). Returns `NULL` immediately if
  `TimeUpdates==manual` (195–196). Started/stopped via the
  `timeserver` notifier `default_changed` (421–438), resolving
  hostnames through the service’s nameservers (`g_resolv_*`, 344–383),
  rechecked every `TS_RECHECK_INTERVAL=7200` s (35, 292).
  Shipped `src/main.conf:29-30`: `# FallbackTimeservers =` /
  `#FallbackTimeservers = pool.ntp.org` — **commented out**, so the
  shipped fallback is empty even in the branch that uses it.
- `src/ntp.c`: UDP/123 client (`addr.sin_port = htons(123)`, 173;
  socket at 559–572), slew logging `ntp: time slew …` (330). On a
  reply under `TIZEN_EXT` (332+) it propagates time over D‑Bus to
  **either** `net.netvdconfig … SetTimeinfo` (TV‑NTP macro defined,
  335–339) **or** `org.tizen.alarm.manager
  alarm_set_time_with_propagation_delay` (else branch, 341–344) —
  i.e. even the non‑TV path does not set the kernel clock directly
  in this code; it asks alarm‑manager to. Neither D‑Bus peer is in
  these archives.
- DHCP collection is unconditional in source: `src/dhcp.c:436-452`
  and `src/dhcpv6.c:599-614` append/remove per‑service timeservers
  from lease data; `src/config.c:1313-1315` applies stored service
  `Timeservers=`. So timeserver *data* is tracked even if the
  TV‑NTP init path above is compiled out; actual sync depends on
  the gate.

**Diagnostic implication:** three time mechanisms are conceivable
on device and only one is in these archives: (i) ConnMan NTP
(LFD‑gated, §5.3), (ii) Samsung cloud `/openapi/timesync` HTTP
(observed working in prior captures), (iii) alarm‑manager/other
Samsung service (not inspected). The verified WAN‑blocked boot in
`spotify_investigation.md` §9 blocked *all* of them, so it cannot
isolate time. Conversely, online boots had Samsung time sync
working yet still no Spotify advertisement, so a wrong clock alone
is not a sufficient explanation for the silence — though a
Spotify receiver that validates TLS/certificates could still be
time‑sensitive in ways a capture cannot show.

---

## 6. dnsmasq 2.74

- **No service is installed by its own packaging.**
  `packaging/dnsmasq.spec:26-38` builds with CMake
  (`cmake . -DCMAKE_INSTALL_PREFIX=%{_prefix}`) and `%install` runs
  `%make_install`, then copies only `dbus/dnsmasq.conf` to
  `%{_sysconfdir}/dbus-1/system.d/` and `COPYING` to the licence dir.
  `%files` (40–44) lists only `%{_bindir}/dnsmasq`, the licence,
  and the D‑Bus conf. `CMakeLists.txt:41,75` installs just the
  binary to `${PREFIX}/bin`; upstream `Makefile:99-102`
  `install-common` installs binary + man page only. **No
  `dnsmasq.service`, no wants‑symlink, no `dnsmasq.conf` (the
  example is never installed), no trust‑anchors install.**
- The systemd unit in the tree is upstream contrib only:
  `contrib/systemd/dnsmasq.service` (`Type=dbus`,
  `ExecStart=/usr/sbin/dnsmasq -k`, `WantedBy=multi-user.target`)
  with `contrib/systemd/README` explicitly asking packagers to
  adopt it. The accompanying `contrib/systemd/dbus_activation`
  text is a 2012 mailing‑list patch proposing `ExecStart=… -k -1`
  plus a new `dbus/uk.org.thekelleys.dnsmasq.service` — **that
  D‑Bus service file does not exist in the zip** (only
  `dbus/dnsmasq.conf` and `dbus/DBus-interface` are present), and
  the in‑tree unit still lacks `-1`. Nothing in spec/CMake/Makefile
  references `contrib/systemd/`.
- `dbus/dnsmasq.conf` (installed) allows user `root` and
  **`network_fw`** to own/talk to `uk.org.thekelleys.dnsmasq`.
- mDNS/time relevance: none as a responder. `dnsmasq.conf.example:10`
  `#port=5353` is a commented example of “listen on 5353 instead of
  53” — a unicast DNS port change, not mDNS (no multicast
  224.0.0.251 handling; `src/rfc1035.c:735` merely recognises
  169.254/16 as “zeroconf” link‑local for bogus‑priv filtering).
  Zeroconf mentions are comments in `dnsmasq.conf.example:630-644`
  (SRV/TXT serving examples). NTP appears only as a **DHCP server
  option it can hand out** (`option:ntp-server`, example lines
  342–365, 383; `src/dhcp-common.c:532,602` option codes 42/56),
  and man/CHANGELOG notes about DNSSEC‑vs‑clock ordering. ConnMan
  source contains **zero** occurrences of the string `dnsmasq` —
  in this tree nothing spawns dnsmasq (e.g. for tethering).

**Diagnostic implication:** dnsmasq’s presence in this collection
is not evidence it runs on the VL350’s LAN interface, publishes
anything via mDNS (it cannot do DNS‑SD service advertisement in
the form Spotify Connect needs without Avahi‑style registration,
which is absent), or supplies time. If it runs at all on device,
it must be started/managed by a component outside these archives.

---

## 7. Samsung‑specific and Spotify negative evidence

Case‑insensitive text search over all decoded members of all four
archives:

| Term | systemd.tar.gz | systemd.tgz | connman.zip | dnsmasq.zip |
|---|---:|---:|---:|---:|
| `spotify` / `_spotify-connect` | **0 / 0** | **0 / 0** | **0 / 0** | **0 / 0** |
| `mdns` | 12 (stubs/TODO/NEWS, §3) | 12 (identical) | 0 | 0 |
| `avahi` | 19 (docs/tests/TODO only) | 19 (identical) | 0 | 0 |
| `zeroconf` | 0 | 0 | 0 | 3 (2 example comments, 1 code check) |
| `samsung` | 360 total, **358 in `hwdb/*` vendor databases**; non‑hwdb: `packaging/test-runner.c:5-6` (copyright/author email, tar.gz only) and `packaging/systemd.changes:17` (2013 entry) | 358 total, 357 in hwdb; non‑hwdb: same `systemd.changes` line only | 5: `AUTHORS:34,64,73,82` (contributor email addresses) and `plugins/telephony.c:1993` description “Samsung Telephony Framework plug-in” | 0 |

There is **no Samsung‑named unit, no Samsung mDNS daemon, and no
Spotify string** in any of these four source trees. Samsung‑specific
behaviour that *is* present is generic Tizen packaging: Smack labels
(`--with-smack-run-label=System[::Privileged]`, `connman` spec
`-DTIZEN_EXT -lsmack`, `dnsmasq.conf` `network_fw` user), the
`net-config.service` ordering dependency, `TIZEN_AUDIO_PRODUCT`/
`TIZEN_TV_PRODUCT` compile flags (§5.1), and D‑Bus time propagation
to `org.tizen.alarm.manager`/`net.netvdconfig` (§5.3).

**What this does and does not prove.** It proves the Spotify
Connect receiver/advertiser is not supplied by systemd‑219‑resolved,
ConnMan‑1.29‑tv, or dnsmasq‑2.74 as packaged here. It does **not**
prove the VL350 firmware lacks Spotify code — that would live in
other packages (application/content‑provider components) not
inspected here, consistent with the content‑provider catalogue
observation in `spotify_investigation.md` §2.1.

---

## 8. Diagnostic implications for the VL350 Spotify investigation

1. **Stop attributing local‑discovery silence to systemd‑resolved/
   timesyncd/networkd state.** On a build from either spec they are
   compiled out (§2.2), and resolved‑219 could not publish mDNS
   services even if built (§3). The useful on‑device checks, if
   shell access is ever legitimately available, are negative
   confirmations: presence/absence of
   `/usr/lib/systemd/systemd-{resolved,timesyncd,networkd}`,
   `systemctl cat connman` (which variant, §5.1), and listeners on
   UDP 5353 vs 53 — not attempts to “enable resolved mDNS”.
2. **The advertiser, if present, must be a component outside these
   archives.** Options consistent with the evidence: a Spotify receiver
   binary that fails to start/exits early, registers through an Avahi
   (or embedded mDNS) stack that is itself absent/failing, or is gated
   on account/configuration state fetched from Samsung/Spotify
   cloud. The archives give no unit name, ExecStart, or log tag for
   it, so its startup failure would have to be found via device
   logs/process list, not via these packages.
3. **ConnMan is the early network dependency in these sources.**
   It starts at sysinit (§5.1), `After=net-config.service`
   (non‑TV variant), with DHCP‑supplied DNS/NTP data tracked in
   `src/dhcp.c`. Prior captures show DHCP, local SmartThings
   (TCP 56001), and Samsung cloud all working, which fits ConnMan
   having run. Nothing in ConnMan’s DNS‑proxy path (§5.2) would
   swallow LAN‑multicast mDNS queries — it only proxies unicast
   DNS via loopback — so ConnMan is an unlikely culprit for
   non‑response to phone `_spotify-connect._tcp` queries, whereas
   the TV unit’s `--nodnsproxy` makes even that path inert.
4. **Full‑WAN‑block experiments conflate time and cloud gating.**
   With systemd time disabled (§4) and ConnMan NTP LFD‑gated (§5.3),
   blocking WAN removes Samsung `/openapi/timesync` *and* any
   cloud‑config fetch *and* (if built) ConnMan NTP at once. A
   “still silent when blocked” result therefore cannot distinguish
   “receiver needs cloud” from “receiver needs correct time/TLS”.
   The cleaner discriminators, in order: verify device clock
   correctness on an online boot (compare capture timestamps);
   check for any UDP/123 traffic (ConnMan NTP, §5.3) vs only
   Samsung HTTP timesync in existing captures; and look for the
   receiver process/unit by name on device.
5. **Log visibility depends on which systemd variant shipped.**
   `systemd.tgz`’s `system.conf` defaults (`LogTarget=null`,
   `DefaultStandardOutput=null`, `DefaultStandardError=null`)
   would discard most unit stdout/stderr and PID‑1’s own logs,
   while `systemd.tar.gz` defaults to journal and ships
   `journald.conf` with `Storage=persistent` (§2.1). Absence of
   journal evidence for a failing receiver is therefore weaker
   evidence under the tgz variant. Which variant (if either)
   matches `VL350WWB-1005.1` is unresolved from the archives.
6. **dnsmasq is not the LAN mDNS responder.** Its spec installs no
   unit/config (§6) and it has no DNS‑SD advertisement capability
   in this tree. UDP/5353 traffic, if ever seen from the speaker,
   should not be attributed to dnsmasq‑as‑packaged here; and its
   DHCP `ntp-server` option is a *server* feature irrelevant to a
   Wi‑Fi station obtaining time.
7. **“Samsung mDNS” is not a component in these archives.** No
   Samsung‑named mDNS/Avahi service exists here (§7). Any Samsung
   mDNS handling on the VL350 would have to be inside the
   (uninspected) Samsung audio/IoT applications that also handle
   SmartThings/OCF/SSDP — the same layer that prior captures show
   answering local traffic while remaining silent for Spotify Connect.

---

## 9. Limitations

- Source‑only: no compiled binaries, RPMs, `config.h`, generated
  units (`.service` after `@…@`/`%…%` substitution), or on‑device
  filesystem state. Build‑time macros (`%{_unitdir}`, `%{profile}`,
  `%{VD_PRODUCT_TYPE}`, `%connman_features`, `%{with kdbus}`,
  `%{enable_connman_features}`, `_lib`, arch) are undefined in the
  archives; every conditional branch depending on them is reported
  as unresolved rather than guessed.
- Text search decoded members as UTF‑8 and skipped undecodable
  files (e.g. `unifont.hex`, images, `.mo`); keyword counts are
  therefore counts over decodable text, adequate for the files
  cited line‑by‑line but not a proof about binary blobs.
- Line numbers cite the archived files as listed in §1 (systemd
  paths normalised by stripping the archive‑specific top prefix).
- Cross‑references to VL350 behaviour (captures, `/openapi/timesync`,
  SmartThings/Spotify picker results) are taken from
  `spotify_investigation.md`; no new network or device interaction
  was performed for this note.
- Vendor scripts present as text (`packaging/500.systemd_upgrade.sh`,
  `packaging/init.wrapper`) were read only, never executed.
