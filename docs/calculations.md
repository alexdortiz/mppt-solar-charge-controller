# Power stage calculations

Everything here is calculated from datasheet values unless marked **assumed**. Nothing is measured.

## Operating corners

| Corner | Vin | Vbat | Why it matters |
|---|---|---|---|
| Maximum power point | 21.2 V | 13.5 V | Losses and efficiency |
| Cold panel | 24.0 V | 14.5 V | Largest realistic ripple |
| Hot panel | 16.7 V | 14.0 V | Highest duty |
| Near open circuit | 28.0 V | 14.0 V | Upper bound on ripple |

Battery current is 3.0 A in each.

## Inductor

```math
D = \frac{V_{out}}{V_{in}} \qquad \Delta I_L = \frac{(V_{in} - V_{out})\,D}{L\,f_{sw}}
```

At 21.2 V in and 13.5 V out, D is 0.637. The target was a ripple of roughly 30 to 40 % of the 3 A output.

The chosen part is the Bourns 2300LL-221, rated 220 µH at no load and 116.6 µH at 5.1 A. Assuming a straight line between those points, it behaves like about 149 µH at the peak current:

```math
\Delta I_L = \frac{(21.2 - 13.5)\ \mathrm{V} \times 0.637}{149\ \mathrm{\mu H} \times 31.37\ \mathrm{kHz}} = 1.05\ \mathrm{A}
```

```math
I_{pk} = 3.0\ \mathrm{A} + \frac{1.05\ \mathrm{A}}{2} = 3.53\ \mathrm{A}
```

A smaller 100 µH part was rejected because its ripple would be 1.56 A even if it lost no inductance under load.

| Corner | Ripple, nominal L | Ripple, L −20 % | Peak, L −20 % |
|---|---|---|---|
| Maximum power point | 1.05 A | 1.34 A | 3.67 A |
| Cold panel | 1.25 A | 1.60 A | 3.80 A |
| Hot panel | 0.47 A | 0.59 A | 3.29 A |
| Near open circuit | 1.56 A | 2.01 A | 4.00 A |

In an output short the current reaches about 5.8 A before the high side turns off. This core loses inductance gradually, so the current does not run away.

## Capacitors

```math
I_{Cin,rms} \approx I_{out}\sqrt{D(1-D)}
```

This peaks at half the output current when D is 0.5. Including inductor ripple, the input capacitors carry 1.53 A rms. One 1.5 A capacitor would be overloaded after derating, so two share it.

If the battery is unplugged at full current, the inductor's energy goes into the output capacitor. The worst case reaches 16.5 V, below the 17.8 V where the output TVS starts to conduct.

## Bootstrap

The high-side gate, level shifter and driver current together draw about 31 nC per cycle. A 1 µF capacitor therefore droops only about 31 mV per cycle.

## Protection thresholds

```math
I_{trip} = \frac{2.5\ \mathrm{V} \times \frac{1.00\ \mathrm{k\Omega}}{48.7\ \mathrm{k\Omega} + 1.00\ \mathrm{k\Omega}}}{10\ \mathrm{m\Omega}} = \frac{50.3\ \mathrm{mV}}{10\ \mathrm{m\Omega}} = 5.0\ \mathrm{A}
```

```math
V_{trip} = 2.5\ \mathrm{V} \times \frac{53.6\ \mathrm{k\Omega} + 10.0\ \mathrm{k\Omega}}{10.0\ \mathrm{k\Omega}} = 15.9\ \mathrm{V}
```

Comparator offset spreads the current trip from 4.1 to 5.9 A, still above the 3.0 A firmware limit.

## Loss budget at 40.5 W out

| Loss | Watts |
|---|---|
| Input Schottky D1 | 1.07 |
| Inductor copper | 0.57 |
| 5 V logic supply (assumed load) | 0.28 |
| High-side FET Q1 | 0.18 |
| Low-side FET Q2 | 0.17 |
| Both shunts | 0.15 |
| Reverse-battery FET Q3 | 0.13 |
| 12 V driver supply | 0.12 |
| Inductor core (assumed) | 0.10 |
| Input capacitor resistance | 0.04 |
| Gate drive | 0.02 |
| **Total** | **2.83** |

```math
\eta = \frac{40.5\ \mathrm{W}}{40.5\ \mathrm{W} + 2.83\ \mathrm{W}} = 93.5\ \%
```

The diode and the inductor copper are 58 % of the total, so those are the first places to look if the measured number is lower.

## Superseded result

These calculations first put the low-side gate bump at 0.12 V, which was wrong. See [the simulation](simulation.md#switching-edges).
