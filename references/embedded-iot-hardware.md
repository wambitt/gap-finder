# Embedded, IoT, and hardware-adjacent code

- Watchdog/reset behavior; brownout and power-loss safe state; safe defaults on boot
- Input validation for sensors (range, noise, disconnected sensors); calibration
- Timeouts and retries on buses/radios; reconnection (WiFi/MQTT/BLE) with backoff
- OTA updates: signing, rollback on failure, resumable downloads
- Secure provisioning: no shared default credentials; per-device keys; encrypted transport
- Resource limits: memory, stack, flash wear, battery; sleep modes
- Logging that doesn't fill storage; remote diagnostics
- Time sync and timezone handling; offline buffering and replay
- Fail-safe for actuators (relays, motors, heaters): limits, interlocks, manual override
- Hardware abstraction and simulation for tests
- Documentation: wiring, pinouts, flashing, configuration, safety warnings
