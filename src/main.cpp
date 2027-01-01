#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_SCD30.h>

constexpr uint16_t pressure = 0; // zero disables pressure compensation
static_assert(!pressure || (pressure >= 700 && pressure <= 1400), "Check station hPa");
constexpr uint8_t mux = 0x70, address = 0x61;
struct Probe {
  Adafruit_SCD30 device;
  bool configured = false, fresh = false;
  uint32_t stamp = 0;
  const char *fault = "INIT";
};
Probe probes[2];
uint32_t deadline, sequenceNumber;
bool bus;

bool selectPort(int port) {
  Wire.beginTransmission(mux);
  Wire.write(uint8_t(1 << port));
  return Wire.endTransmission(true) == 0;
}

bool configure(int port) {
  if (!selectPort(port)) return false;
  Wire.beginTransmission(address);
  if (Wire.endTransmission(true)) return false;
  auto &sensor = probes[port].device;
  bool started = selectPort(port) && sensor.begin(address, &Wire);
  Wire.setTimeOut(250);
  return started && Wire.setClock(40000) && Wire.getClock() <= 50000 &&
         Wire.getTimeOut() == 250 &&
         selectPort(port) && sensor.selfCalibrationEnabled(false) &&
         selectPort(port) && sensor.startContinuousMeasurement(pressure);
}

// Read the full ready word with CRC so a bus error is distinct from busy.
int ready(int port) {
  if (!selectPort(port)) return -1;
  Wire.beginTransmission(address);
  Wire.write(0x02);
  Wire.write(0x02);
  if (Wire.endTransmission(true)) return -1;
  delay(4);
  if (Wire.requestFrom(address, size_t(3), true) != 3) return -1;
  int high = Wire.read(), low = Wire.read(), crc = Wire.read();
  if (high || low > 1 || crc != (low ? 0xb0 : 0x81)) return -1;
  return low;
}

void setup() {
  Serial.begin(115200);
  pinMode(2, OUTPUT);
  digitalWrite(2, HIGH);
  delay(2000);
  bus = Wire.begin(22, 20, 40000);
  Wire.setTimeOut(250);
  for (int i = 0; i < 2; ++i) {
    probes[i].configured = bus && configure(i);
    Serial.printf("# port %d %s clock=%lu timeout=%u ASC requested off pressure=%u\n",
      i, probes[i].configured ? "OK" : "INIT_ERROR", (unsigned long)Wire.getClock(),
      Wire.getTimeOut(), pressure);
  }
  deadline = millis() + 3000;
}

void loop() {
  for (int i = 0; i < 2; ++i) {
    auto &p = probes[i];
    if (!p.configured || p.fresh) continue;
    int state = ready(i);
    if (state < 0) p.fault = "I2C";
    else if (!state) p.fault = "NOT_READY";
    else if (!selectPort(i) || !p.device.read()) p.fault = "READ_ERROR";
    else {
      p.stamp = millis();
      p.fresh = true;
    }
  }
  uint32_t now = millis();
  if (int32_t(now - deadline) >= 0) {
    Serial.printf("CS,%u,%u,%u", sequenceNumber++, now, pressure);
    for (auto &p : probes) {
      if (p.fresh) Serial.printf(",OK,%u,%.6g,%.6g,%.6g", p.stamp,
        p.device.CO2, p.device.temperature, p.device.relative_humidity);
      else Serial.printf(",%s,,,,", p.fault);
      p.fresh = false;
    }
    Serial.println();
    deadline += 2000;
  }
  delay(100);
}
