# DPS swapper board v2 – schematic and wiring

Redesign of the swapper board to stop the "swap → ESP32 resets / goes offline" fault.
The schematics are drawings, not a KiCad project yet: use them, the netlist and the BOM below
to draw the KiCad schematic and lay out the PCB, then check it with KiCad's ERC/DRC.

| Sheet | File |
|---|---|
| 1. Mains input, 5 V supply, filtered branches, modem power switch | [sch1-power.png](sch1-power.png) |
| 2. Relay driver, hardware interlock, contactor coil suppression | [sch2-relays-interlock.png](sch2-relays-interlock.png) |
| 3. Isolated contactor feedback | [sch3-feedback.png](sch3-feedback.png) |
| 4. ESP32 DevKit, A7672S module, PZEM-004T | [sch4-esp32-modem-pzem.png](sch4-esp32-modem-pzem.png) |
| Panel wiring | [wiring-panel.png](wiring-panel.png) |

SVG versions sit next to each PNG. `tools/gen.py` regenerates them (`pip install schemdraw cairosvg`).

## Why the current board resets on a swap

1. **No capacitors at all on the current board.** The HLK-20M05 feeds the relays, the ESP32 and
   the modem from one unfiltered 5 V rail. A relay pulling in, a contactor coil spike and a 2 A
   modem transmit burst together pull that rail down, and the ESP32 brownout detector resets it.
2. **The feedback wires are ESP32 GND.** The contactor aux contacts switch board GND, so long GND
   wires run beside 230 V contactor coils. Every coil switch-off spike is injected straight into the
   ESP32 ground.
3. **No coil suppression.** A 230 VAC contactor coil opening makes a kilovolt-range spike that arcs
   across the relay contact and radiates into the board and the modem antenna.
4. **The modem cannot be power-cycled.** Once a spike freezes it, only a physical power cycle helps.

You can check which one you are seeing without opening a box: every heartbeat sends
`restart_reason`. `brownout` = power (points 1–3). `task_wdt`/`panic` = firmware.

## What v2 changes

| Problem | v2 fix | Sheet |
|---|---|---|
| Shared, undecoupled 5 V | +5V_MAIN with 1000 µF + 100 nF + SMBJ5.0A TVS, then three ferrite-filtered branches: relays (470 µF), ESP32 (1000 µF), modem (1000 µF low-ESR before the switch, 470 µF + 100 nF at the module) | 1 |
| Mains surges | F1 T1A fuse + RV1 275 VAC MOV in front of the HLK; separate F2 T2A for the coil circuit | 1 |
| Frozen modem | Q1 AO4407A high-side switch on the modem 5 V, driven from GPIO25 (default ON at boot), soft start ~10 ms | 1 |
| ULN2003 diodes not working | Pin 9 (COM) tied to +5V_RLY; 10 k pull-downs keep relays off during boot | 2 |
| Two contactors at once | Hardware interlock through the G5LE NC contacts: phase reaches K2 only via K1 NC, K3 only via K2 NC | 2 |
| Coil spikes | 100 Ω 1 W + 100 nF X2 snubber and 275 VAC MOV across each coil output | 2 |
| GND loop to the panel | Feedback loop powered from an isolated B0505S; PC817 per channel; 10 k pull-up to 3.3 V + 100 nF at the GPIO | 3 |
| 5 V into 3.3 V pins | PZEM TTL side fed from 3.3 V; feedback pull-ups to 3.3 V only | 3, 4 |

The pin map is unchanged from the firmware on `main` (FW 1.5.x), so no firmware change is needed
to run v2. GPIO25 (modem power) is new: the firmware leaves it floating, so the modem simply stays
on until the firmware is taught to power-cycle it.

## Netlist

Same net name on different sheets = same net. `ISO_*` nets are isolated and must never touch GND.

| Net | Connections |
|---|---|
| L (J1.1) | F1.1, F2.1 |
| L_SW | F1.2, RV1.1, PS1 AC-L |
| N (J1.2) | RV1.2, PS1 AC-N, C12–C14 (snubber ends), RV2–RV4, J2.4 |
| L_COIL | F2.2, K1 COM |
| K1_NC | K1 NC, K2 COM |
| K2_NC | K2 NC, K3 COM |
| — | K3 NC: not connected |
| COIL_R | K1 NO, R12, RV2, J2.1 |
| COIL_Y | K2 NO, R13, RV3, J2.2 |
| COIL_B | K3 NO, R14, RV4, J2.3 |
| (snubbers) | R12–C12, R13–C13, R14–C14 in series; C12–C14 other end to N |
| +5V_MAIN | PS1 +Vo, C1+, C2, D1 cathode, FB1, FB2, FB3 |
| GND | PS1 −Vo (star point), all GND below |
| +5V_RLY | FB1 out, C3+, C4, U1.9 (COM), K1/K2/K3 coil + |
| K1_COIL− / K2_COIL− / K3_COIL− | U1.16 / U1.15 / U1.14 |
| +5V_ESP | FB2 out, C5+, C6, DevKit 5V, PS2.1 (VIN) |
| +5V_GSM_IN | FB3 out, C7+, C8, Q1 S, R5, C11 |
| Q1_G | Q1 G, R5, C11, R6 |
| Q2_D | R6, Q2 D |
| +5V_GSM | Q1 D, C9+, C10, J5.2 |
| MODEM_PWR | DevKit GPIO25, R8 |
| Q2_G | R8, R7, Q2 G (R7 other end to +3V3) |
| +3V3 | DevKit 3V3, C19, R7, R18–R20, J5.3, J4.1 |
| RELAY_R / RELAY_Y / RELAY_B | GPIO18 / GPIO17 / GPIO16 → U1.1 / U1.2 / U1.3, R9 / R10 / R11 to GND |
| GSM_TXD | GPIO32 → J5.4 (modem RX) |
| GSM_RXD | GPIO33 ← J5.5 (modem TX) |
| PZEM_TXD | GPIO26 → J4.2 (PZEM RX) |
| PZEM_RXD | GPIO27 ← J4.3 (PZEM TX) |
| LED | GPIO2 → R21 → LED1 → GND |
| ISO_5V | PS2.6, C15, R15, R16, R17 |
| ISO_0V | PS2.4, C15, J3.1 (FB_COM) |
| FB_R_FIELD / FB_Y_FIELD / FB_B_FIELD | U2.2 / U3.2 / U4.2 (LED cathodes) → J3.2 / J3.3 / J3.4 |
| (LED anodes) | U2.1 / U3.1 / U4.1 ← R15 / R16 / R17 |
| FB_R / FB_Y / FB_B | U2.4 / U3.4 / U4.4 (collectors), R18 / R19 / R20, C16 / C17 / C18 → GPIO36 / GPIO39 / GPIO34 |
| — | U2.3 / U3.3 / U4.3 (emitters) → GND |

## BOM

| Ref | Part | Notes |
|---|---|---|
| PS1 | Hi-Link HLK-20M05 | 5 V 4 A |
| PS2 | B0505S-1WR3 (Mornsun) | Isolated 5 V/5 V 1 W, SIP-4 |
| U1 | ULN2003A | SOIC-16 or DIP-16 |
| U2–U4 | PC817 | DIP-4 |
| U5 | ESP32-DevKitC-32U | On 2 × 19 female headers |
| — | A7672S 4G module | On J5, 5-pin female header |
| K1–K3 | Omron G5LE-14-DC5 | SPDT 10 A 250 VAC |
| Q1 | AO4407A | P-MOSFET, SO-8 (AO3401A also works) |
| Q2 | 2N7002 | SOT-23 |
| F1 | T1A 250 V 5×20 + holder | HLK input |
| F2 | T2A 250 V 5×20 + holder | Coil circuit |
| RV1–RV4 | 10D471K (275 VAC MOV) | |
| D1 | SMBJ5.0A | Unidirectional TVS |
| FB1, FB3 | Ferrite 600 Ω @ 100 MHz, ≥ 3 A | 1206 / 1812 |
| FB2 | Ferrite 600 Ω @ 100 MHz, ≥ 2 A | |
| C1 | 1000 µF 16 V low-ESR electrolytic | |
| C5, C7 | 1000 µF 10 V low-ESR electrolytic | C7 within 10 mm of FB3 / Q1 |
| C3, C9 | 470 µF 10 V low-ESR electrolytic | C9 at J5 |
| C2, C4, C6, C8, C10, C16–C18 | 100 nF X7R | |
| C11 | 1 µF X7R | |
| C15, C19 | 10 µF X7R | |
| C12–C14 | 100 nF X2 275 VAC | Pitch 15 mm |
| R12–R14 | 100 Ω 1 W | |
| R15–R17 | 680 Ω | ~5.6 mA LED current |
| R5 | 100 kΩ | |
| R6, R7, R9–R11, R18–R20 | 10 kΩ | |
| R8 | 100 Ω | |
| R21 | 1 kΩ | |
| LED1 | 3 mm / 0805 LED | Status |
| J1 | 2-pin 5.08 mm screw terminal, 300 V | Mains |
| J2 | 4-pin 5.08 mm screw terminal, 300 V | Coils |
| J3 | 4-pin 3.81/5.08 mm screw terminal | Feedback (isolated) |
| J4 | 4-pin 2.54 mm header / JST-XH | PZEM TTL |
| J5 | 5-pin 2.54 mm female header | A7672S module |

## Layout rules

- **Mains isolation:** keep ≥ 6 mm creepage and a 1–2 mm routed slot between any 230 V copper
  (J1, F1, F2, RV1, HLK AC side, relay contacts, J2, snubbers) and everything else. Put all 230 V
  parts in one corner along the board edge. No ground pour under the 230 V area.
- **Isolated feedback:** keep ≥ 3 mm between ISO_5V/ISO_0V copper and GND copper, under PS2 and
  the PC817s too. No pour under them.
- **Star ground:** a single point at PS1 −Vo. Bring the relay/ULN2003 return (U1 pin 8), the ESP32
  return and the modem return to it on separate wide tracks. Use the GND pour only on the
  low-voltage side.
- **Capacitors:** place each 100 nF right at the pin it serves, with a short via to ground. C9/C10
  at J5, C5/C6 at the DevKit 5V pin, C3/C4 next to the relays.
- **Track width:** +5V_MAIN, +5V_GSM and the modem GND ≥ 1.5 mm (2 A peaks). Relay contact and coil
  tracks ≥ 1.5 mm, or reinforce them with solder.
- **Modem:** at the board edge away from the relays and J2, antenna cable leaving the panel. Keep
  the 230 V wiring away from the UART lines.
- **ESP32 DevKit:** keep its PCB antenna (U.FL on the -32U) away from the relays; no copper under the
  antenna end.

## Bring-up checks

1. No modules fitted: power J1 from an isolation transformer, check +5V_MAIN, +5V_RLY, +5V_ESP and
   +5V_GSM at about 5.0–5.1 V.
2. Check with a meter that ISO_0V is **not** connected to GND (open circuit).
3. Fit the ESP32 and the modem, flash the firmware, and swap phases 30 times while watching the
   serial monitor at 115200. There must be no resets and no `brownout`.
4. Short J3.1 to J3.2 / J3.3 / J3.4 in turn: GPIO36 / 39 / 34 must read LOW (`STATUS` command
   shows feedback ON).
5. Pull GPIO25 LOW (temporary wire to GND): +5V_GSM must drop to 0 V and come back within
   about 10 ms when released, without the ESP32 resetting.
