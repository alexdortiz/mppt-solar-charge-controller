# Simulation results

The power stage was simulated in ngspice 42, and the MPPT loop in a Python model. Nothing is measured.

## Steady state

21.2 V in, 13.5 V battery, 3 A:

| Check | Calculated | Simulated |
|---|---|---|
| Inductor ripple | 1.05 A | 0.97 A |
| Peak inductor current | 3.53 A | 3.49 A |
| Input bus ripple | about 115 mV | 106 mV |
| Input capacitor ripple current | 1.53 A rms (bound) | 1.43 A rms |
| High-side FET loss | 0.18 W | 0.18 W |
| Low-side FET loss | 0.17 W | 0.09 W |

![Switch node, currents and output ripple](../images/simulation/fig1_steady.png)

The simulated stage is about 97 % efficient from input bus to battery. That leaves out the input diode, logic supply and core loss, so it does not replace the 93.5 % estimate for the whole charger.

## Switching edges

When the high side turns on, the low side's gate jumps to about 2.3 V. The FET's threshold can be as low as 1.5 V, so both could briefly conduct.

The hand calculation gave 0.12 V because it used the gate-drain capacitance at high voltage. Most of that charge moves near zero volts, where the capacitance is much larger. Using the datasheet charge gives the right size:

```math
V_{bump} \approx \frac{Q_{gd}}{C_{iss}} = \frac{3.1\ \mathrm{nC}}{1.5\ \mathrm{nF}} \approx 2.1\ \mathrm{V}
```

| Version | Gate bump | Highest switch-node peak |
|---|---|---|
| Original | 1.9 to 2.4 V | 36 V |
| 1 nF gate capacitor only | 1.5 V | 56 V |
| 1 nF and snubber (chosen) | 1.4 to 1.5 V | 50 V |

There is a trade-off: keeping the low side off removes accidental damping, so the peak rises. It stays under the FET's 60 V rating only with the snubber fitted.

![Before and after the fix](../images/simulation/fig2_edges.png)

## Startup

Five 2 µs pulses bring the bootstrap capacitor from empty to 11.0 V. The current surge on the right comes from a deliberately fast duty ramp with no current limit, which is why firmware must ramp slowly.

![Bootstrap charging and inductor current](../images/simulation/fig3_start.png)

## Faults

| Event | Result | Safe? |
|---|---|---|
| Output short | Inductor peaks at 6.0 A | Yes, firmware must latch it |
| Battery unplugged at 3 A | Output peaks at 16.1 V | Yes |
| Duty jumps to maximum | Inductor peaks at 6.1 A | Yes |
| Duty drops suddenly, low side switching | 12 A out of the battery, input bus reaches 34 V | **No, firmware must prevent it** |
| Same drop, low side held off | Current stays positive, bus stops at 25 V | Yes |

![Fault waveforms](../images/simulation/fig4_faults.png)

## MPPT tracking

| Step and interval | Steady sun | Fast-moving sun |
|---|---|---|
| 1 count, 50 ms | 99.98 % | 95.7 to 97.6 % |
| 1 count, 100 ms (starting point) | 99.98 % | 95.7 to 98.6 % |
| 2 counts, 50 ms | 99.92 % | 90.8 to 97.9 % |

Above about 86 % sun the 3 A battery limit takes over and the charger leaves the maximum power point on purpose.

![Tracking as the sun changes](../images/simulation/fig5_mppt.png)

## What the model assumes

- **MOSFET:** a model fitted to datasheet numbers, not the manufacturer's.
- **Layout inductance:** 10 to 20 nH, assumed. It drives the ringing height, so the edge results are the least certain.
- **Inductor:** a straight-line loss of inductance with current. Core loss is not included.
- **Panel:** a curve through the Renogy label points at 25 °C, with no partial shading.
- **Battery and wiring:** 45 mΩ in total, assumed.
- **Not simulated:** heat, EMI, and the 12 V and 5 V regulators.

## Run it yourself

Install [ngspice](https://ngspice.sourceforge.io/), then from `simulation/netlists`:

```
ngspice buck_nominal.cir
```

For the Python versions, from `simulation/scripts`:

```
pip install -r ../requirements.txt
python sim.py             # steady state at 3 A
python cases.py short     # or: unplug, runaway, revboost, revboost_de, start
python mppt.py steady     # tracking efficiency
python plots.py           # redraw every figure
```
