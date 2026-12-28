# HawkA / WAM — linux-4.1.10.tgz inspection

Scope: read-only inspection of `18_AV_HawkA_Tizen4.0/linux-4.1.10.tgz` only
(133 MB, 53,255 entries, sha256 `77edec3bf29fc4bca642eafa269db8a600d7c0159fe2a53c4fcbdae884cc0d6f`).
The original archive was left untouched; inspection used a temporary extracted copy.
No device or network contact was made for this inspection.
All paths below are internal to the tarball (`linux-4.1.10/…`). “Exact” = Hawk-A/SDP1412-specific;
“generic” = shared SDP/Samsung/upstream code that does not identify Hawk-A hardware.

## 1. Platform identity (exact)

- Kernel 4.1.10: `Makefile:1-4`; `HOW_TO_BUILD.txt:21`.
- Hawk-A is SDP1412: `arch/arm/mach-sdp/Kconfig:44-46` (`config ARCH_SDP1412 / bool "SDP1412 : Hawk-A"`),
  `include/soc/sdp/soc.h:79` (`IS_SDP_SOC(sdp1412, SDP1412_CHIPID)  //Hawk-A`).
- DT machine: `arch/arm/mach-sdp/board-hawka-dt.c:46-49` compat `"samsung,sdp1412"`,
  `:146-152` `DT_MACHINE_START(SDP1412_DT, "Samsung SDP1412…")`; built via
  `arch/arm/mach-sdp/Makefile:6`.
- All three Hawk-A defconfigs select it — release `arch/arm/configs/Hawk.A-Tizen_release_defconfig:289,319,322`
  (`CONFIG_ARCH_SDP`, `CONFIG_MACH_SDP_DT`, `CONFIG_ARCH_SDP1412=y`); likewise
  debug `:298,328,331` and perf `:294,324,327`.
- Board DTS: `arch/arm/boot/dts/sdp1412.dts:13-14` model “Samsung DTV based on SDP1412 SoC”,
  compatible `"samsung,dtv", "samsung,sdp1412"`; memory `0x40000000 + 0x1A900000` (425 MiB) `:16-19`.
- SoC node: dual Cortex-A7 `arch/arm/boot/dts/sdp1412.dtsi:21-31`; GIC/clock/timer `:36-73`;
  eMMC `:179-220`, MAC `:222-235`, SPI `:254-292`.
- Eval variant differs (not product): root `mmcblk0p3`, `nosmp` `sdp1412-eval.dts:22`;
  TPS56720/TPS56520 regulators on three I2C buses `:73-126`.
- Gaps in tree: no `sdp1412` entry in `arch/arm/boot/dts/Makefile` (searched), and
  `HOW_TO_BUILD.txt:41-48` documents only Kant.M/Kant.S defconfig copies (no Hawk-A build recipe).

### Enabled platform drivers (release defconfig, exact config)

`CONFIG_SOC_SDP=y` `:2576`, `SDP_SPI/SDP_SPIDEV` `:2578-2580`, `SDP_BUS_ERR_LOGGER=y` `:2582`,
`SDP_I2C_DEV=y` `:1368`, `PINCTRL_SDP=y` `:1444`, `SDP_MAC=y` `:1081`, `SDP_MMC=y` `:2364`,
`DVB_SDP=y` `:1742`, `DRM_SDP`/`DRM_PANEL_SDP` `:1871,1885`.
I2C in DTS: four buses enabled at 400 kHz in `sdp1412.dts:57-87`; the `.dtsi` defines a fifth
(`i2c_4@10090180`, `sdp1412.dtsi:134-142`) which the product DTS does not enable. No I2C device
children are listed for the product board in `sdp1412.dts`.

## 2. Audio board / “WAM” (mostly negative — exact vs generic)

Exact Hawk-A evidence:

- Word `WAM` occurs once in the whole tree, unrelated: `drivers/video/console/vgacon.c:1048`
  (an unrelated email address). No WAM board, codec chip, or audio-board device is named.
- Zero hits for `audio|codec|sound|i2s|spdif|pcm|alsa` in `sdp1412.dtsi`, `sdp1412.dts`,
  `sdp1412-eval.dts`, `sdp1412-clocks.dtsi`. The Hawk-A DTS nodes present are CPU/GIC/clock/
  timer/UART/I2C/USB/MMC/MAC/DMA/SPI only (`sdp1412.dtsi:17-292`).
- Defconfig enables generic ALSA only: `CONFIG_SOUND/SND/SND_PCM=y` `:1945-1949`,
  `SND_USB_AUDIO=m` `:1985`, `SND_SOC=y` `:1995`; every listed ASoC codec is
  “not set” `:2019-2076`, and there is no `CONFIG_SND_SOC_SAMSUNG`/SDP-audio symbol.
- Two Hawk-A audio-adjacent *SoC* items exist, neither identifies a board/codec/pinout:
  an audio PLL in the clock driver — `drivers/clk/clk-sdp.c:927-928` (`SDP1412_AUD0_PMS/K`),
  `:945-946` (`pll2_aud`); and bus-monitor names `BUS_MON_AIO/ADSP0/ADSP1/MSP` in the
  SDP1412 branch of `drivers/soc/sdp/sdp_bus_err_logger.c:1039,1055-1058`.

Generic (do not transfer to Hawk-A):

- Sibling SDP DTSs *do* carry audio nodes, e.g. `sdp1404.dtsi:34-68` and `sdp1501.dtsi:47-81`
  (`samsung,sdp-audio`, `samsung,sdp-codec`, `samsung,sdp-platform`, `samsung,sdp-mc-audio`,
  `samsung,sdp-audio-spdif`, with their own `audio-base`/IRQ values). Hawk-A’s DTS has none of
  these, so those register bases/IRQs cannot be assumed for SDP1412.
- No driver in `drivers/` or `sound/` matches `samsung,sdp-audio/-codec/-mc-audio` (searched;
  0 hits), and `sound/soc/samsung/` contains only non-SDP (SMDK/Arndale/etc.) drivers.

Conclusion: this tarball does **not** document a WAM audio board — no codec identity, I2S/S/PDIF
pins, I2C bus/address, or connector assignment. Any such mapping would need board documentation
outside this tarball; none is inferred here.

## 3. SERVICE connector and logging clues

SERVICE/Ex-Link (negative, scoped): searching `arch/arm/mach-sdp`, SDP DTSs, `drivers/soc/sdp`,
SDP serial drivers and `sound/soc/samsung` finds no `SERVICE` connector, no `ExLink`, and no
RS-232 assignment. (Tree-wide `SERVICE` hits are upstream/unrelated, e.g. service-time
pathscheduler, `ste-href-ab8505.dtsi:172`.) So the physical SERVICE connector — its UART,
pins, or voltage — is **not documented in this tarball**; `ttyS0` below is only a kernel
console device name, not evidence about a rear-panel connector.

Documented kernel logging (exact Hawk-A bootargs/config):

- Console: `sdp1412.dts:22` —
  `console=ttyS0,115200N8 root=/dev/mmcblk0p10 SELP_ENABLE=00000000 rootfstype=squashfs rootwait earlyprintk QUIET_PARAM`.
  `QUIET_PARAM`/`SELP_PARAM` macros are defined in `arch/arm/boot/dts/sdp-bootargs.dtsi:48-61`
  (included via `sdp.dtsi:10`); the Hawk-A line uses the literal token `QUIET_PARAM` and
  `SELP_ENABLE=00000000`, so no release-mode value is asserted here.
- UART hardware: `.dtsi` defines two SDP UARTs — `serial@10090A00` (IRQ 65) and
  `serial@10090A40` (IRQ 66), status disabled — `sdp1412.dtsi:75-92`. The product/eval DTS
  sets `status="okay"` for four addresses including `10090A80/10090AC0`
  (`sdp1412.dts:32-46`), but the `.dtsi` defines no compatible/reg for those two — a tree
  inconsistency; no connector mapping is documented for any of them.
- UART driver (generic SDP, Hawk included): `drivers/tty/serial/Kconfig:10-17`
  (`SERIAL_SDP`, help “…Samsung DTV Chips Fox/Golf/Hawk/Jazz”); Hawk-A release sets
  `CONFIG_SERIAL_SDP=y`, `SERIAL_SDP2` not set, `SERIAL_SDP_CONSOLE=y` `:1298-1300`.
- Debug-port mechanism (generic SDP driver behaviour, not a Hawk-A physical port):
  `drivers/tty/serial/sdp_uart.c:35-46` (`ttyS` vs duplicate `ttySD`), `:705-713` debug
  uart_driver, `:839-847` probe registers a debug duplicate per UART, `:316-325` opening the
  debug port sets `debug_active`, and `:600-601` then console output is ignored.
- printk config (release): `CONFIG_LOG_BUF_SHIFT=18` `:114`, `CONFIG_PRINTK=y` `:153`,
  `PRINTK_TIME/CPUID=y` `:2839-2840`, `DYNAMIC_DEBUG` not set `:2843`, `DEBUG_INFO` not set
  `:2848` (debug defconfig sets it, `Hawk.A-Tizen_debug_defconfig:2893`), `PSTORE` not set `:2775`.
  Note inconsistency: `DEBUG_LL` is not set `:2968` despite `DEBUG_LL_INCLUDE="mach/debug-macro.S"`
  `:2969` and that file’s early-printk support claim (`arch/arm/mach-sdp/include/mach/debug-macro.S:10,16-17`);
  the effect of the `earlyprintk` token is therefore not proven by this tree alone.
- Other logging paths: SDP bus-error logger is SDP1412-aware and printks register dumps
  (`sdp_bus_err_logger.c:1039-1103`; `sdp_bus_mon_debug` is “not implemented” `:1105-1109`).
  Debug defconfig only: `KDEBUGD*` `:3095-3103` and ftrace output to `/mtd_rwarea/trace.dat` `:3112`.
  Thermal `log_file_path="/rwarea/ThermalThrottle.txt"` appears in eval DTS (`sdp1412-eval.dts:170-195`)
  and inside a commented-out block in the product DTS (`sdp1412.dts:129-157`).

## Bottom line

Exact evidence establishes: Hawk-A = SDP1412, dual Cortex-A7, `ttyS0,115200N8` + `earlyprintk`
bootargs, SDP v1 UART driver with a `ttySD` debug duplicate, generic ALSA enabled, and an
SDP1412 audio PLL and bus monitors. It does **not** establish any WAM/audio-board identity or
wiring, nor any SERVICE/Ex-Link connector pinout/UART/level. Those require evidence outside
`linux-4.1.10.tgz` and are not inferred here.
