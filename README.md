# MPPT Solar Charge Controller

A 50 W maximum power point tracking (MPPT) charger that takes a 12 V solar panel and charges a 12 V, 12 Ah sealed lead-acid battery. It uses a synchronous buck converter, an Arduino Uno for control, and hardware fault protection that does not depend on firmware.

![Buck power stage, drawn in KiCad](images/schematic/B-buck-power-stage.png)

> **Status: design stage.** The schematic is complete with 0 ERC errors, the power stage has been simulated, and the parts list is done. PCB layout is next. **Nothing has been built or measured yet**, so every number here is calculated or simulated and says which.

**[Schematic PDF](hardware/MPPT-schematic.pdf)** · **[KiCad project](hardware/kicad)** · **[Design decisions](docs/design-decisions.md)** · **[Calculations](docs/calculations.md)** · **[Simulation results](docs/simulation.md)** · **[Parts list](hardware/bom/mppt_bom.csv)**

## At a glance

| | |
|---|---|
| **Input** | 50 W, 36-cell panel (Vmp about 21 V, 28 V open-circuit at −10 °C), 30 V design maximum |
| **Output** | 12 V sealed lead-acid (Yuasa NP12-12), limited to 3.0 A by the battery's own rating |
| **Power stage** | Synchronous buck, 31.4 kHz, 220 µH, 60 V N-channel MOSFETs, IR2104 half-bridge driver |
| **Control** | ATmega328P (Arduino Uno), perturb and observe MPPT, then bulk, absorption and float stages |
| **Sensing** | Two INA226 monitors, one each for panel and battery voltage and current |
| **Protection** | Over-current, over-voltage, reverse battery, reverse panel, over-temperature inputs, fuse |
| **Efficiency** | 93.5 % at 40.5 W out (calculated, to be measured) |

## How it works

```mermaid
flowchart LR
    PV[50 W panel] --> IN[Input protection<br/>Schottky + TVS]
    IN --> S1[Panel sensing<br/>INA226]
    S1 --> BUCK[Synchronous buck<br/>2x NMOS + 220 uH]
    BUCK --> OUT[Battery sensing and<br/>reverse-battery FET]
    OUT --> F[5 A fuse] --> BAT[12 V battery]
    S1 -. I2C .-> MCU[Arduino Uno<br/>MPPT + charge stages]
    OUT -. I2C .-> MCU
    MCU -- PWM --> DRV[IR2104 driver]
    DRV --> BUCK
    OUT --> CMP[LM393 comparators<br/>5 A and 15.9 V trips]
    MCU -- enable --> EN((SD_EN))
    CMP -- pulls low --> EN
    S1 -- alert pulls low --> EN
    EN --> DRV
```

The Arduino measures panel power, nudges the duty cycle, and keeps going in whichever direction gives more power. When the battery reaches 3 A or its voltage limit, those limits take over from the tracking.

Every shutdown path meets at one node, `SD_EN`. A pull-down resistor holds it off, so the converter only runs while the microcontroller is actively enabling it and no fault is pulling it low.

## Engineering problems worth asking me about

**1. A synchronous buck can run backwards.** The output is a battery, so if the duty cycle drops too fast the converter becomes a boost and pushes battery energy into the input capacitors. In simulation, a sudden duty cut pulled 12 A out of the battery and drove the input bus to 34 V. Holding the low-side FET off kept the current positive and the bus at 25 V. That set two firmware rules: limit how fast duty can fall, or turn the low side off first.

**2. The simulation caught a mistake in the hand calculation.** The hand calculation put the low-side gate bump at 0.12 V when the high side turns on. The simulation showed about 2.3 V, above the FET's 1.5 V minimum threshold. The calculation had used the gate-drain capacitance at high voltage, where it is smallest. The fix was a 1 nF gate capacitor and an RC snubber (C23, R27 and C24 on the buck sheet).

![Switch node and low-side gate at turn-on, before and after the fix](images/simulation/fig2_edges.png)

**3. The common current sensor would have been out of spec.** The INA219 is limited to 26 V. Cold weather raises this panel's open-circuit voltage to 28 V, so the design uses the 36 V INA226.

**4. Software is too slow for some faults.** A shorted output needs a response in microseconds. Analog comparators do the protecting and the INA226 does the measuring. In simulation the comparator trips 1.9 µs after the current crosses the limit, and the inductor peaks at 6.0 A.

The other choices, including what was rejected and why, are in [design decisions](docs/design-decisions.md).

## Simulation results

All simulated in ngspice, plus a Python model for the MPPT loop.

| Check | Hand calculation | Simulation |
|---|---|---|
| Inductor ripple at 3 A | 1.05 A | 0.97 A |
| Peak inductor current at 3 A | 3.53 A | 3.49 A |
| Inductor peak in an output short | 5.8 A | 6.0 A |
| Output voltage if the battery is unplugged at 3 A | 16.5 V | 16.1 V |
| Low-side gate bump | 0.12 V (wrong) | 2.3 V |
| Tracking in steady sun, below the 3 A limit | not calculated | 99.9 % of available power |

![Fault simulations: output short, battery unplugged, and reverse current](images/simulation/fig4_faults.png)

In full sun the charger deliberately leaves the maximum power point, taking about 41 W of the 49 W available, because the 12 Ah battery is rated for 3 A.

## Schematics

Drawn in KiCad 10 as seven sheets under one top level. Select any image to enlarge it.

| | |
|---|---|
| **A. Panel input and protection**<br/>![Sheet A](images/schematic/A-panel-input.png) | **B. Buck power stage**<br/>![Sheet B](images/schematic/B-buck-power-stage.png) |
| **C. Gate driver and bootstrap**<br/>![Sheet C](images/schematic/C-gate-driver.png) | **D. Battery output and protection**<br/>![Sheet D](images/schematic/D-battery-output.png) |
| **E1. Voltage and current sensing**<br/>![Sheet E1](images/schematic/E1-sensing.png) | **E2. Fast faults and temperature**<br/>![Sheet E2](images/schematic/E2-fast-faults.png) |
| **F. Supplies, Arduino and interface**<br/>![Sheet F](images/schematic/F-supplies-mcu-ui.png) | **Everything in one file**<br/>[Schematic PDF](hardware/MPPT-schematic.pdf), including the top-level sheet |

The [ERC report](hardware/erc-report.txt) shows 0 errors and 1 warning. The warning is expected: `SD_EN` and `SD_READ` are two names for the same node, because the Arduino reads the shutdown line back to detect a fault.

## My role and how I used AI

I wrote the project brief: the topology to start from, eight problems to solve before drawing anything, and the rule that every value needs a datasheet source or shown math. I drew every KiCad sheet myself, worked through the ERC errors, and approved each phase before the next one started.

I used Claude (Anthropic's AI) as a design mentor. It researched the datasheets, compared the options, ran the calculations, wrote the simulation scripts, drew reference schematics that I worked from, and reviewed my sheets. My next step on the learning side is repeating the simulations myself in LTspice.

## Repository layout

```
hardware/
  kicad/                 KiCad 10 project (MPPT.kicad_pro and its sheets)
  MPPT-schematic.pdf     all sheets, no KiCad needed
  erc-report.txt         electrical rules check
  bom/mppt_bom.csv       parts, footprints and prices
docs/
  design-decisions.md    each problem, the choice, and what was rejected
  calculations.md        component sizing and loss budget
  simulation.md          results, assumptions and how to rerun
simulation/
  netlists/              ngspice files you can run directly
  scripts/               Python that generates the cases and plots
images/                  schematic and simulation images
```

## Roadmap

- [x] Specification and design decisions
- [x] Power stage calculations
- [x] Schematic in KiCad, 0 ERC errors
- [x] Power stage and MPPT simulation
- [x] Parts list
- [ ] PCB layout (in progress: checking footprints)
- [ ] Assembly and bring-up on a current-limited bench supply
- [ ] Firmware: MPPT, charge stages and fault latching
- [ ] Measured efficiency, tracking accuracy and temperatures

## Safety

This design has not been built or tested. Lead-acid batteries can deliver hundreds of amps into a short circuit and vent hydrogen while charging. Do not build from these files without checking them yourself.

## License

[MIT](LICENSE)
