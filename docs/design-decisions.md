# Design decisions

Eight problems were settled before the schematic was drawn. Each entry gives the choice, the reason, and what was rejected.

Values are labelled **datasheet**, **calculated** or **assumed**. Nothing has been measured yet.

## 1. Reverse boost

**Problem.** The low-side MOSFET conducts both ways. If the duty cycle falls below Vbat ÷ Vin, current reverses and the converter boosts the battery into the input capacitors.

**Choice.** Keep the IR2104, and drive its shutdown pin from a second timer output. At light load both pins pulse together, so only the high side switches and the low side's body diode carries the current (diode emulation).

| Option | Why not |
|---|---|
| Stop switching at low current | Charging stops in weak light, and current can still reverse |
| Output blocking diode | About 1.5 W lost at 3 A |
| Driver with separate high and low inputs | The candidates lacked either an enable pin or built-in dead time |

This works because the driver's shutdown delay (220 ns maximum) is shorter than its dead time (400 ns minimum), so the low side never turns on. Both are datasheet values, and the timing still needs a scope check.

## 2. Starting into a live battery

**Problem.** The switch node sits at battery voltage before switching starts, so the bootstrap capacitor cannot charge and the high side has no gate drive.

**Choice.** Send five 2 µs low-side pulses to charge the capacitor, then start with the low side off at a duty that matches the battery, and ramp slowly.

## 3. Panel sensor voltage

**Problem.** The INA219 is limited to 26 V. With a −0.28 %/°C coefficient, a 25.5 V panel reaches 28.0 V at −10 °C (calculated).

**Choice.** INA226, rated 36 V with a 40 V absolute maximum. The cost is a 0.5 mm pitch package.

**Rejected.** A divider and amplifier into the Arduino's 10-bit ADC gives only 29 mV per step at 30 V, and picks up switching noise.

## 4. Battery-side sensing

**Problem.** Float charging must hold 13.65 V within ±1 %, or ±137 mV. Estimating battery voltage from the panel side carries 2 to 5 % of unknown loss.

**Choice.** A second INA226 on a low-side shunt. Its error is about 22 mV at 14.5 V (calculated). The same shunt feeds the fast over-current comparator.

## 5. Gate driver supply

**Problem.** The IR2104 needs at least 10 V, and a low battery sits near that limit.

**Choice.** A 12 V regulator fed from the panel, since there is nothing to convert without sun. The 5 V logic runs from whichever of the panel or battery is higher.

**Correction made during calculations.** The regulator was first connected after the input diode. At night the battery would have reached it backwards through the inductor and the high-side body diode. It now connects on the panel side of that diode.

## 6. Duty cycle limits

**Problem.** The bootstrap capacitor recharges only while the switch node is low, so 100 % duty is impossible.

**Choice.** Timer1 at 31.37 kHz, with the command capped at 237 of 255. That gives about 0.913 at the gate. The worst case needs 0.897 (cold battery, hot panel), so the margin there is thin and that corner may run slightly off the maximum power point.

## 7. Faults that must not depend on firmware

**Choice.** One active-high enable node, `SD_EN`, with a pull-down. Any fault can only pull it low.

| Fault | Protection |
|---|---|
| Microcontroller resets | Its pins float and the pull-down turns the driver off |
| Output short | LM393 comparator trips at about 5 A |
| Battery unplugged while charging | LM393 comparator trips at about 15.9 V, with a TVS diode behind it |
| Reversed battery | MOSFET in the negative lead stays off, with a fuse behind it |
| Reversed panel | Input Schottky blocks it |
| Input over-voltage | INA226 alert at 30 V, with a TVS diode behind it |
| Overheating | Thermistor inputs, handled in firmware |

The comparators release as soon as a fault clears, so firmware must latch it by reading the node back.

## 8. Battery temperature

**Choice.** A 10 kΩ thermistor on the battery case adjusts the charge voltage by −4 mV/°C per cell in absorption and −3 mV/°C per cell in float, from 20 °C (datasheet), clamped to 0 to 40 °C. If the sensor fails, firmware uses the 40 °C values, which undercharge slightly and never overcharge.

## Compared with TI's designs

- **[TIDA-00476](https://www.ti.com/tool/TIDA-00476)** is the closest reference: a microcontroller-based, synchronous, lead-acid MPPT design. It switches at 100 kHz and uses a driver with separate inputs.
- **[BQ24650](https://www.ti.com/product/BQ24650)** does the job in one chip by holding the panel at a fixed voltage instead of searching for the peak. For a product it would probably be the better choice. This project exists to learn what that chip hides.

## Known compromises

- The IR2104 is marked "not for new designs". It was chosen because it is through-hole and in stock.
- The input Schottky is the largest single loss, about 1.1 W. A later version could use an ideal-diode controller.
- In a dead short, the output capacitor briefly pushes about 165 A through the reverse-battery MOSFET (simulated), right at its 164 A pulsed rating.
