# Arduino Sensor Monitor

An ultrasonic obstacle monitor: an Arduino sketch sends distance readings, and a Python program filters them and reports `OK`, `WARN`, `STOP` or `FAULT`.

## Try it without hardware

```bash
python3 monitor.py --simulate
python3 -m unittest -v
```

## With hardware

Wiring (HC-SR04 to Arduino Uno): VCC → 5V, GND → GND, TRIG → D9, ECHO → D10.

Upload `sensor_node/sensor_node.ino`, close the Serial Monitor, then on Linux:

```bash
stty -F /dev/ttyACM0 9600 raw
python3 monitor.py < /dev/ttyACM0
```

The port name may differ.

## Notes

The sketch has not yet been verified on physical hardware. This is a learning project, not a certified safety system.
