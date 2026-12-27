# Swapper Rev B

Rev B is a redesign of the phase swapper. It fixes the brownout resets seen in the field (see [`../REDESIGN.md`](../REDESIGN.md)) and keeps the controller running as long as any one phase is live.

The electronics are split into two stacked boards:

| Board | Folder | Size | Notes |
|---|---|---|---|
| Power board (mains side) | [`power/`](power/) | 112 x 96 mm, 2 layer | Shared by both versions |
| Logic board, ESP32-DevKitC | [`logic-esp32/`](logic-esp32/) | 112 x 69 mm, 2 layer | Same GPIOs as Rev A, so existing firmware pin numbers still work |
| Logic board, STM32 Blue Pill | [`logic-bluepill/`](logic-bluepill/) | 112 x 69 mm, 2 layer | Needs a firmware port |
| Enclosure, DIN rail, 3D printed | [`enclosure/`](enclosure/) | 120 x 104 x 84 mm (with lid) | ABS, CadQuery source plus STEP and STL |

Every board passes KiCad 9 ERC and DRC with 0 errors, 0 unconnected pads, and schematic-to-PCB parity. The reports are in each `fab/` folder.

| Power board | ESP32 logic board | Blue Pill logic board |
|---|---|---|
| ![power](docs/power-board.png) | ![esp32](docs/logic-esp32.png) | ![bluepill](docs/logic-bluepill.png) |

## What changed from Rev A, and why

| Rev A problem | Rev B fix | Where |
|---|---|---|
| No capacitors anywhere | 1000 uF + 100 nF + SMBJ5.0A TVS at the HLK output, 220 uF at the relays, 1000 uF at the GSM connector, ferrite bead + 220 uF on the MCU 5 V | Power C2-C5, D4. Logic C1-C4, FB1 |
| Hi-Link fed from the R phase only | Each phase has its own fuse (F1-F3) and diode (D1-D3), joined at one node through an NTC (TH1) and an X2 cap (C1). The HLK-20M05 accepts 120-350 VDC | Power board |
| No fuses, MOVs, or terminals | T2A fuse and 14D431K MOV on every phase, 7.5 mm pitch screw terminals for every mains wire | Power J1-J3, F1-F4, RV1-RV3 |
| Aux feedback used the ESP32's own ground, pulled up to 5 V | Each line goes through a PC817C optocoupler powered from an isolated B0505S. The MCU side is pulled up to 3.3 V and RC filtered (1k / 100 nF) | Logic U1-U4 |
| The interlock depended on the 5 V feedback | Same diode interlock, now driven from the optocoupler outputs (D4-D9). A closed contactor holds the other two relay drives low in hardware | Logic D4-D9 |
| Relay drives float while the MCU resets | 100k pull-downs at the ULN2003 inputs | Power R1-R3 |
| PZEM TX (5 V) went straight into an ESP32 pin | 330 ohm series resistor + BAT54S clamp on both PZEM lines | Logic R16, R17, D10, D11 |
| Weak ground (one DevKit GND pin, no ground plane) | GND pours on both layers of the logic board, all 3 DevKit GND pins connected, separate 5 V branches | Logic board |
| DevKit pin 10 (GPIO26) had no pad number in the Rev A footprint, so the PZEM RX3 line was never connected | New footprint with all 38 pins numbered | `lib/Swapper.pretty` |
| Duplicate layout copy, no board outline | Clean single boards with outlines and M3 mounting holes | All boards |

**One planned item was dropped: the on-board coil snubbers.** There was no room to route RC snubbers on the coil outputs with safe spacing. The suppressor works better at the coil anyway. **You must fit an RC suppressor module (100 ohm + 100 nF, 275 VAC rated) or a 275 VAC MOV directly across A1-A2 of every contactor.** This step is required, not optional. Without it, the relay contacts arc and inject noise. The power board has a silkscreen reminder.

## Wiring

**Power board**

| Terminal | Pin (left to right on the silkscreen) | Connect to |
|---|---|---|
| J1 MAINS IN | R, Y, B, N | Incoming 3-phase supply and neutral |
| J2 | N/A2, A1-B, A1-Y, A1-R | A1 of each contactor. Connect all contactor A2 terminals to N |
| J3 | LOAD L, PZEM L, PZEM N | LOAD L = the swapped output phase (after the contactors). PZEM L / PZEM N go to the PZEM-004T voltage terminals (fused by F4) |
| J4 | 10-way IDC | Ribbon cable to logic board J1 |

**Logic board**

| Connector | Pins | Connect to |
|---|---|---|
| J4 (5.08 mm screw terminal) | FB-B, FB-Y, FB-R, COM | Aux NO contact of each contactor between FB-x and COM. COM is common to all three. The loop is isolated from the MCU |
| J2 (JST EH 5) | 1 VDD (3.3 V), 2 GND, 3 TX, 4 RX, 5 VCC (5 V) | Ktron A7672G board. Same pin order as Rev A J3 |
| J3 (JST EH 4) | 1 GND, 2 TX, 3 RX, 4 5 V | PZEM-004T TTL header. Same pin order as Rev A J2 |
| J5 (Blue Pill only) | TX, RX, GND | USB-UART adapter for debug (USART2) |

The PZEM current transformer stays outside the enclosure and its lead comes in through the 7 mm side hole. The GSM antenna goes out through the 6.5 mm side hole (SMA bulkhead or the antenna cable).

## Firmware pin map

| Function | ESP32-DevKitC (unchanged from Rev A) | Blue Pill |
|---|---|---|
| Relay R / Y / B drive (active high) | GPIO18 / GPIO17 / GPIO16 | PB12 / PB13 / PB14 |
| Feedback R / Y / B (LOW = contactor closed) | GPIO36 / GPIO39 / GPIO34 | PB6 / PB7 / PB8 |
| GSM UART | GPIO33 (J2.3), GPIO32 (J2.4) | USART3: PB11 RX from J2.3, PB10 TX to J2.4 |
| PZEM UART | GPIO27 (J3.2), GPIO26 (J3.3) | USART1: PA10 RX from J3.2, PA9 TX to J3.3 |
| Debug | USB on the DevKit | USART2: PA2 TX / PA3 RX on J5, SWD on the Blue Pill header |

The Blue Pill hardware UART pins are fixed. If the GSM board or the PZEM does not answer, swap the TX and RX wires in that JST lead. Many Blue Pills sold today carry clone chips (CKS32 or APM32), so buy from a supplier you trust.

Firmware changes I recommend for both versions:
- Log `esp_reset_reason()` (or `RCC->CSR` on the STM32) and report it to the website.
- Keep the brownout detector enabled.
- Read the J4 feedback before restoring the saved phase after a reset.
- Check the feedback about 500 ms after each switch, to catch a contactor that failed to close or welded shut.
- Keep the 3 s break-before-make delay.
- Use `AT+CNMP=38` (LTE only) where 4G coverage exists, to avoid the 2 A peaks of 2G.
- Enable the watchdog.

## Mechanical stack (inside the enclosure)

```
lid (2.5 mm)  - PZEM-004T and GSM board sit in fenced bays, held with zip ties
~22 mm        - space for the lid-mounted boards
logic board   - top at Z = 42.2 mm; DevKit / Blue Pill on 8.5 mm female headers
30 mm         - M3 brass standoffs (female-female), 4x
power board   - on 6 mm printed bosses with M3 heat-set inserts
base floor    - 3 mm, with the DIN clip screwed on the back (4 x M3)
```

Board mounting holes (same on both boards, logic board y = power board y - 13): (4, 17), (108, 17), (4, 49), (108.5, 46) mm, measured from the power board's top-left corner.

## Enclosure

The enclosure is in [`enclosure/`](enclosure/). Edit the parameters at the top of `enclosure.py` and re-run it to regenerate `out/*.step` and `out/*.stl`.

| Part | File | Print notes |
|---|---|---|
| Base | `swapper_base.stl` | Floor on the bed, no supports. ABS at 0.2 mm layers, 4 walls, 30 % infill. Fit 8 x M3 heat-set inserts (4 board bosses, 4 lid blocks) |
| Lid | `swapper_lid.stl` | Outer face on the bed. 4 x M3 x 10 countersunk screws |
| DIN clip | `swapper_din_clip.stl` | Flat on the bed. Print this first and test it on your rail. The sprung latch is released with a flat screwdriver in the pull tab |

Wall openings:
- Bottom wall: M20 gland for the mains wires.
- Top wall: M16 glands for the contactor A1 wires and LOAD L, plus an M12 gland for the aux feedback wires.
- Right side: 6.5 mm antenna hole and 7 mm CT lead hole.
- Both sides: vent slots beside the HLK-20M05.

**Before printing the lid, measure your two modules.** The GSM bay (55 x 45 mm) and the PZEM bay (78 x 37 mm) use placeholder sizes, because I could not get verified drawings of the Ktron A7672G board or your PZEM-004T variant. Set `GSM_BOARD`, `PZEM_BOARD` (and optionally `GSM_HOLES` / `PZEM_HOLES` for screw bosses) in `enclosure.py`.

## Manufacturing files

Each board's `fab/` folder contains:
- `*-gerbers.zip`: Gerbers and Excellon drill files, ready for JLCPCB or PCBWay. Order 1.6 mm FR4 with 2 oz copper for the power board, 1 oz for the logic boards.
- `*-BOM.csv` and `*-positions.csv`: for assembly.
- `*-schematic.pdf`.
- `*-DRC.rpt` and `*-ERC.rpt`.

Order the power board with 2 oz copper. After assembly, conformal-coat both boards, because the units are installed outdoors.

## Electrical spacing rules used

- Between mains nets (phase to phase, phase to N): at least 2.5 mm copper clearance (net class `HV`, 1.0 mm tracks).
- Between mains and low-voltage copper: at least 4 mm, enforced by a custom DRC rule in `power/Swapper-Power.kicad_dru`. The only exceptions are the pads inside the G5LE relay and HLK-20M05 footprints, whose spacing is set by the part itself.
- No copper under the HLK-20M05 body.

## Before you order: please check

1. The B0505S pinout matches my footprint: SIP-4, 2.54 mm pitch, pins 1 GND, 2 Vin, 3 0V, 4 +Vo (Mornsun B0505S-1WR3). Older "B0505S-1W" parts use a different pin spacing.
2. Your ESP32 DevKit has 38 pins with 25.4 mm (1.0 inch) row spacing.
3. Your Blue Pill pinout matches the silkscreen labels next to each pad. Fit it so the labels match.
4. The GSM and PZEM board sizes for the enclosure lid (see Enclosure above).
5. The routing is autorouted and checked by DRC. Review it in KiCad before ordering, especially around the relays and the mains input.

## Regenerating the design

The boards are generated from Python in [`scripts/`](scripts/), so the schematic and PCB always share one netlist. See [`scripts/README.md`](scripts/README.md). You can also edit the KiCad files directly in KiCad 9. If you do, the scripts no longer apply.
