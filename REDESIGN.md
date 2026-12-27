# Swapper PCB redesign plan (Rev B)

> **Status:** implemented in [`rev-b/`](rev-b/README.md): power board, ESP32 and Blue Pill logic boards, and the DIN-rail enclosure.
> Where the implementation differs from this plan, the section is marked below.

## 1. Background

The swapper is an ESP32 controller that moves a single-phase load between the
R, Y and B phases. Three Euro Controls D32 PRO contactors (220 VAC coil,
3NO + 1NO/1NC aux) are each driven by one Omron G5LE relay on this board.
The website controls it over a Ktron SIM A7672G 4G/2G board, and a PZEM-004T
measures energy.

**Field fault:** after some swaps the unit goes offline. The ESP32 serial log
shows brownout resets and garbage. The garbage is most likely the ESP32 boot
ROM printing at 74880 baud after each reset.

## 2. Findings on Rev A (current `Swapper.kicad_sch` / `Swapper.kicad_pcb`)

| # | Finding | Effect |
|---|---------|--------|
| A1 | No capacitors anywhere on the board | Modem bursts (up to 2 A on 2G) and relay inrush pull the 5 V rail down, so the ESP32 browns out |
| A2 | No ground plane. GND runs as 0.7–1.2 mm traces | Ground bounce between the relay, modem and ESP32 currents |
| A3 | Only DevKit pin 38 tied to GND. Pin 14 is unconnected, pin 32 goes only to J7 | Weak ESP32 ground return |
| A4 | Hi-Link fed from R phase only | Unit dies when R phase fails, exactly when it must swap |
| A5 | No fuse, MOV, X2 capacitor or terminal blocks on the mains side. Wires soldered to the relay and HLK pads | No surge protection; unreliable field wiring |
| A6 | No suppressor across the contactor coils (A1–A2) | Coil kickback and G5LE contact arcing put high-voltage spikes onto the board |
| A7 | J5 feedback: aux NO contacts switch the ESP32's **own GND**, and the lines are pulled up to **5 V** (R10–R12) into GPIO34/36/39 | The logic ground runs into the contactor panel next to 220 V wiring, and the 3.3 V-only pins see 5 V |
| A8 | PZEM-004T TX (5 V TTL) goes into an ESP32 GPIO through only 10 Ω | 5 V on a 3.3 V pin |
| A9 | No pull-downs on R/Y/B_Drive | Relays can glitch while the ESP32 resets or boots |
| A10 | The PCB contains two copies of the layout and no board outline (Edge.Cuts) | The board file cannot be fabricated as it stands |

Rev A already does these things correctly, and Rev B keeps them:
- ULN2003 COM (pin 9) is tied to +5 V, so its internal flyback diodes protect the relay coils.
- The D1–D6 diode interlock blocks the other two relay drives while a contactor's aux NO contact is closed.
- The firmware waits about 3 s between turning one contactor off and the next one on.

## 3. Rev B design

### 3.1 Mains input and 3-phase-ORed supply

```
R ──F1 T2A──┬──MOV1 (14D431K) to N
            ├──D_R (1N5408) ──┐
            └── relay K1 COM  │
Y ──F2 T2A──┬──MOV2 to N      │
            ├──D_Y (1N5408) ──┼── AC_OR ──NTC (5D-9)──┬── HLK L
            └── relay K2 COM  │                       ├── X2 100nF to N
B ──F3 T2A──┬──MOV3 to N      │                       │
            ├──D_B (1N5408) ──┘                       │
            └── relay K3 COM                          │
N ────────────────────────────────────────────────────┴── HLK N
```

- Each phase passes through its own fuse and diode into the shared node AC_OR. The HLK-20M05 runs as long as **any** phase is alive.
- The HLK-20M05 accepts 120–350 VDC as well as 85–264 VAC
  ([spec](https://ampere-electronics.com/product/hlk-20m05-ac-dc-module-220vac-to-5vdc-20w-hi-link/)),
  so the pulsating DC on AC_OR is within its rating.
  Its internal capacitor sees the same peak (about 325 V at 230 VAC) as on plain AC.
  At sustained mains above about 247 VAC, the peak exceeds the 350 VDC figure on paper. Check this at sites with high voltage.
- The 1N5408 (1000 V, 3 A, 200 A surge) handles the HLK inrush (about 34 A typical). The NTC limits it further.
- Limitation: the supply still needs neutral. A broken neutral takes the unit down, as it does today.
- Each phase fuse also feeds that phase's relay COM, so one blown fuse only removes one phase.

### 3.2 Contactor coil outputs and suppression

- Screw terminals for R, Y, B, N (inputs) and Cont_R, Cont_Y, Cont_B (to contactor A1). Contactor A2 goes to N.
- ~~On the PCB, from each Cont_x to N: an RC snubber (100 Ω 1 W + 100 nF X2 275 VAC) plus a MOV.~~
  Dropped in the implementation. It could not be routed with safe mains spacing on a board this size.
- **Required:** fit an RC suppressor module (100 Ω + 100 nF, 275 VAC) or a 275 VAC MOV directly across each contactor's A1–A2. This is the most effective single fix for the spikes.

### 3.3 5 V distribution (star at the HLK output)

| Rail | Feeds | Parts |
|------|-------|-------|
| 5V_MAIN | Star point | 1000 µF 10 V low-ESR + 100 nF + SMBJ5.0A TVS at the HLK output |
| 5V_GSM | J3 VCC (Ktron board, which has its own regulator) | Copper pour or ≥2 mm trace; 1000 µF low-ESR + 100 nF at J3 |
| 5V_ESP | DevKit 5V pin | Ferrite bead (600 Ω @ 100 MHz, ≥2 A) + 220 µF + 100 nF at the DevKit |
| 5V_RELAY | Relay coils, ULN2003 COM | 220 µF + 100 nF at the relays |
| 5V_ISO | Feedback loop (section 3.5) | B0505S-1W isolated DC-DC, 10 µF on each side |

Current budget: modem 300 mA average and 2 A peak, ESP32 about 500 mA peak, relays 3 × 80 mA.
The average is under 1 A, and the bulk capacitors supply the peaks. The HLK-20M05 (4 A) has plenty of margin.

### 3.4 Relay drive

- Keep the ULN2003 with COM on 5V_RELAY.
- Add 100 k pull-downs at each ULN2003 input (R/Y/B_Drive), so the relays stay off during reset and boot.

### 3.5 Contactor feedback (J5), isolated

```
5V_ISO ──680Ω──►|── J5.FBx ── aux NO ── J5.GND_ISO      (LED side, isolated)
           (PC817C LED, 1N4148 anti-parallel, 100 nF across)

3V3 ──10k──┬── opto collector (emitter to GND)           (ESP32 side)
           ├── D1–D6 interlock diodes (unchanged)
           └──1k──┬── GPIO36/39/34
                  └── 100 nF to GND
```

- The aux contacts and their wiring now sit only on 5V_ISO / GND_ISO, so the ESP32's ground no longer goes to the panel.
- The logic is unchanged: FBx goes low when the contactor is closed.
- The interlock clamp needs the opto to sink about 2 mA. Use the PC817**C** (CTR 200–400 %) with about 5 mA LED current. Standard-rank PC817 parts have too little CTR for this margin.
- The pull-up is now 3.3 V, so the GPIOs stay within rating.

**Interlock note:** a full NC-aux interlock needs **two** NC contacts per contactor, one in each other coil circuit.
The D32 PRO has only one NC. Three options:
- (a) Add a front-mount 2NC aux block, if Euro Controls offers one for the D32.
- (b) Rely on the board's diode interlock. The aux NO contact is mechanically linked to the main contacts, so it also holds the other relays off if the contacts weld.
- (c) Both (a) and (b).

Rev B implements (b). Option (a) is recommended if the aux block is available.

### 3.6 Serial interfaces

- J3 (modem): pinout unchanged: VCC = 5V_GSM, GND, VDD = 3V3 (sets 3.3 V logic level), TX, RX. Add 100 nF on VDD.
- J2 (PZEM-004T): implemented as a 330 Ω series resistor and a BAT54S clamp to 3V3/GND on **both** PZEM lines. 4.7 k was too high for the PZEM's optocoupler input.

### 3.7 ESP32

- Keep the DevKitC-32U as a plug-in module. Moving to a bare WROOM is an open question.
- Tie all three DevKit GND pins (14, 32, 38) to the ground plane.
- Keep the DevKit's antenna end off the board edge and away from the relays.

## 4. Layout rules

- 2-layer board, 2 oz copper. Remove the duplicate layout copy and add an Edge.Cuts outline.
- **HV zone** (terminals, fuses, MOVs, diodes, NTC, HLK input, relay contacts, snubbers) and **LV zone** kept apart. No LV copper in the HV zone on either layer.
- Spacing (as implemented and checked by DRC):
  - Mains net to mains net (phase-phase, phase-N): ≥ 2.5 mm copper clearance.
  - Mains net to low-voltage copper: ≥ 4 mm (custom rule), except inside the G5LE and HLK footprints, where the part sets the spacing.
  - The original targets (6.5 mm phase-phase, 8 mm mains-LV with slots) did not fit a DIN-size board. Conformal coating and the closed enclosure (pollution degree 2) make up the margin.
- Solid GND pour on B.Cu under the whole LV zone; stitching vias around the ESP32 and the modem connector.
- Return currents: relay-coil return and modem return run as separate wide paths back to the HLK output star point, not under the ESP32.
- Keep the feedback and UART traces away from relay contact traces. Cross them at 90° if they must cross.
- HV traces: 1.0 mm (coil current is under 0.4 A inrush; width is set by robustness, not current).
- Conformal coating after assembly (field deployment).

## 5. Firmware changes (outside this repo)

- Log `esp_reset_reason()` at boot and report it to the website.
- Keep the brownout detector **enabled**.
- Save the commanded phase in NVS. After a reset, read the J5 feedback first and only then restore that state.
- After switching, check the feedback within about 500 ms. Report "contactor did not close" or "contactor did not open (welded?)".
- Keep the 3 s break-before-make delay as a floor.
- Use LTE-only mode (`AT+CNMP=38`) where 4G coverage exists, to avoid the 2 A peaks of 2G.
- Enable the task watchdog.

## 6. Validation plan for the first prototype

1. Scope 5V_ESP and 3V3 during: a modem 2G transmit, a relay closing, and a contactor coil switching off. Target: less than 300 mV dip and no reset.
2. Remove each phase in turn. The unit must stay powered and online on any single remaining phase.
3. Run 500 swap cycles with the contactors and load connected. Expect zero brownout resets (`esp_reset_reason`).
4. Interlock: with contactor R held closed, command Y or B. The relay must not energize.
5. Hi-pot or insulation check between HV terminals and the LV ground before field deployment.

## 7. Open questions

- Which phase does the PZEM-004T measure? Should the board also sense presence on all three phases (3 × AC optocoupler)?
- Is a 2NC add-on aux block available for the D32 PRO?
- Board size or enclosure constraints?
- Keep the DevKit, or move to a bare ESP32-WROOM module?
