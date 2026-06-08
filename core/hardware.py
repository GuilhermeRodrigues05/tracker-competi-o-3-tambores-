import platform
import logging

logger = logging.getLogger(__name__)

class MockSensor:
    """Mock implementation for development on Windows/Mac"""
    def __init__(self, pin, bounce_time, pull_up):
        self.pin = pin
        self.bounce_time = bounce_time
        self.pull_up = pull_up
        self.when_pressed = None
        logger.info(f"Initialized MockSensor on virtual pin {self.pin} (bounce: {self.bounce_time}s)")

    def simulate_trigger(self):
        """Simulates the sensor beam being broken"""
        logger.info("MockSensor trigger simulated")
        if self.when_pressed:
            self.when_pressed()


class SensorHandler:
    def __init__(self, pin=17, debounce_ms=300, relay_mode="NA", callback=None):
        """
        relay_mode: "NA" = Normalmente Aberto (COM + NA)
                    "NF" = Normalmente Fechado (COM + NF)
        
        Intelbras IVA 5080 AT relay behavior:
          - Beam WHOLE:   NA = Open circuit,   NF = Closed circuit
          - Beam BROKEN:  NA = Closed circuit, NF = Open circuit
        
        With pull_up=True (internal RPi pull-up):
          - NA mode: pin reads HIGH (not pressed) when beam whole, LOW (pressed) when broken  -> active_high=False
          - NF mode: pin reads LOW  (pressed) when beam whole, HIGH (not pressed) when broken -> active_high=True
        """
        self.pin = pin
        self.debounce_sec = debounce_ms / 1000.0
        self.relay_mode = relay_mode
        self.callback = callback
        
        # active_high=False means gpiozero considers LOW as "pressed" (active state)
        # For NA with pull_up: beam broken = relay closed = GND on pin = LOW = "pressed"
        # For NF with pull_up: beam broken = relay open  = pull-up HIGH  = HIGH = inverted
        self.active_high = (relay_mode == "NF")
        
        self.sensor = None
        self._initialize_sensor()

    def _initialize_sensor(self):
        if platform.system() == "Windows" or platform.machine() not in ("armv7l", "aarch64"):
            logger.warning("Not running on a Raspberry Pi. Using MockSensor.")
            self.sensor = MockSensor(pin=self.pin, bounce_time=self.debounce_sec, pull_up=True)
            if self.callback:
                self.sensor.when_pressed = self.callback
        else:
            try:
                from gpiozero import Button
                logger.info(f"Initializing hardware sensor on GPIO {self.pin} | relay_mode={self.relay_mode} | debounce={self.debounce_sec}s")
                # pull_up=True: internal RPi pull-up resistor enabled
                # active_high=False (NA): button "pressed" when pin goes LOW (relay closes to GND)
                # bounce_time: hardware debounce filter in seconds
                self.sensor = Button(
                    self.pin,
                    pull_up=True,
                    active_state=not self.active_high,
                    bounce_time=self.debounce_sec
                )
                if self.callback:
                    self.sensor.when_pressed = self.callback
            except Exception as e:
                logger.error(f"Failed to initialize gpiozero: {e}. Falling back to MockSensor.")
                self.sensor = MockSensor(pin=self.pin, bounce_time=self.debounce_sec, pull_up=True)
                if self.callback:
                    self.sensor.when_pressed = self.callback

    def set_callback(self, callback):
        self.callback = callback
        if self.sensor:
            self.sensor.when_pressed = self.callback

    def trigger_mock(self):
        if isinstance(self.sensor, MockSensor):
            self.sensor.simulate_trigger()
        else:
            logger.warning("trigger_mock called, but hardware sensor is active.")

