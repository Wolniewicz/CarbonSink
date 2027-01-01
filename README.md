# CarbonSink

Dry bench prototype for comparing two SCD30 CO₂ sensors over USB. A difference in ppm alone cannot establish capture or stored mass. No pump control or wireless connection.

## First run

1. With power disconnected, connect the Feather ESP32 V2 STEMMA QT port to the PCA9548 upstream port (0x70). Label probes A and B. Connect A to channel 0 and later B to channel 1 (both 0x61). The sketch enables QT power on GPIO 2 and uses SDA 22 and SCL 20.
2. Use Python 3.12 in a virtual environment. From this directory run the following, substituting the actual serial port and a unique filename stem.

        python -m pip install platformio==6.1.18 pyserial==3.5
        python -m unittest
        pio run
        pio device list
        pio run -t upload --upload-port COM5
        python logger.py COM5 dry01 --control A

3. Check the startup diagnostics at 115200 baud. Expect B INIT with only A connected. Stop with Ctrl+C. Power down before adding B and restart with a new run name. A failed initialization needs a reset. Use a new file after USB disconnect. Keep sensor labels and ports fixed when swapping chambers and pass --control B when B measures the control.
4. On a dry bench verify the actual bus clock stays below 50 kHz and clock stretching works through 150 ms on one probe and then both. The requested 40 kHz clock and 250 ms Wire timeout alone cannot establish hardware behavior. Check STOP between command and read with a logic analyzer. Compare both probes in common air for 30–60 minutes. Review offsets, gaps and flags. Test missing probe, reset, laptop disconnect and swapped assignments before chamber work.

## Reading the data

The board emits a CS frame every two seconds. Each probe is polled until fresh or the window closes. UTC is laptop receipt time. a_ms and b_ms are read times in board uptime milliseconds. Sequence restarts identify possible resets. Missing frames are indicated on the next sequence gap. sample.csv is synthetic.

The logger preserves readings and suppresses the control minus test difference for flagged pairs. Provisional thresholds include over 1 second between probes, age over 2 seconds and RH at least 95% as a condensation warning. RH alone cannot rule out surface condensation. Flow stays blank. Record physical probe identities separately.

Automatic self-calibration is requested off. No forced calibration or software correction is applied. Start with factory settings. Pressure defaults to disabled (blank CSV). Only set pressure in src/main.cpp from measured absolute station hPa and rebuild. Avoid simultaneous altitude correction.

[Sensor protocol](https://sensirion.com/media/documents/D7CEEF4A/6165372F/Sensirion_CO2_Sensors_SCD30_Interface_Description.pdf) · [Feather pin definitions](https://github.com/espressif/arduino-esp32/blob/2.0.17/variants/adafruit_feather_esp32_v2/pins_arduino.h) · [Adafruit driver](https://github.com/adafruit/Adafruit_SCD30)

## Dashboard demo

Open dashboard.html directly in a modern browser on Windows or Linux. No installation, build or internet needed. Pause to inspect the generated history, change probe assignments, or export the selected window. The dropout scenario starts mid-outage and recovers after about 40 seconds. Simulation only. No USB connection, real data storage or remote monitoring yet.

For an optional phone preview, run python preview.py (python3 on Linux) on a trusted private network. Open the printed LAN URL on the same Wi-Fi. If no LAN URL appears, use the computer's LAN IP at port 8765. This unauthenticated server binds all IPv4 interfaces and serves only the public simulator page. Stop with Ctrl+C. Each browser has independent controls. Do not forward the port to the internet.

Browser regression checks use Node, Playwright and Edge (node dashboard.test.cjs). These are development tools only.
