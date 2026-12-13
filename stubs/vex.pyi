"""VEX V5 Brain bindings for MicroPython (the built-in ``vex`` module).

Type stubs for editor completion and checking; the implementation is C in ``port/``. The API is
this port's own: names, units and ranges differ from VEXcode (for example percentages are 0-100
or 0-1 as stated per method, joystick axes are -127..127, positions are degrees).

Conventions
-----------
* Smart ports are numbered 1-21 as printed on the Brain. 3-wire (ADI) ports are ``"A"``-``"H"``
  (case-insensitive) or 1-8, on the Brain or on a 3-wire expander (``expander=<smart port>``).
* Every smart-device method checks the port first and raises :class:`PortError` if nothing is
  plugged in or a different kind of device is. Construction does not check, so devices can be
  created before they are plugged in. ``connected()`` never raises. 3-wire devices cannot be
  detected, so they only raise when their expander is missing.
* Units: degrees, rpm, millivolts, milliamps, millimetres, metres for GPS, seconds only where
  stated. Percentages are 0-100 unless a method says 0..1.
* Structured readings are named tuples: index them or use the field names.
* Values come from VEXos's device cache, refreshed every 10 ms (5 ms for some sensors), so polling
  faster than that returns repeated values.
* Device methods never block (``Imu.calibrate()`` and the serial/link ``read()`` return at once).

Example::

    import vex
    m = vex.Motor(1, gearset=vex.GEARSET_18)
    c = vex.Controller()
    while True:
        m.velocity(c.axes().left_y * 200 // 127)

See: https://api.vex.com/v5/home/python/
"""

from typing import Final, NamedTuple, Optional, Sequence, Union, overload

AdiPort = Union[str, int]
"""A 3-wire port: ``"A"``-``"H"`` (case-insensitive) or 1-8."""

# ---------------------------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------------------------

class PortError(OSError):
    """A smart-device method was called on a port with no device, or with a different kind of device.

    The message reads ``port N: no device`` or ``port N: expected X, found Y``. Also raised for
    a 3-wire device whose expander is missing. Constructors and ``connected()`` never raise it.
    Catch it to survive a cable that comes loose mid-match::

        try:
            m.velocity(100)
        except vex.PortError:
            pass
    """

# ---------------------------------------------------------------------------------------------
# Brain, battery, competition, misc
# ---------------------------------------------------------------------------------------------

class Battery(NamedTuple):
    """Reading of the Brain's robot battery, from :func:`battery`."""
    voltage: float      # V (about 10-14.4 V in use)
    current: float      # A drawn from the battery
    capacity: float     # % charge remaining, 0-100
    temperature: float  # C

def battery() -> Battery:
    """Read the robot battery (the 12.8 V pack, not the controller's).

    Returns:
        Battery(voltage V, current A, capacity %, temperature C).

    Example::

        b = vex.battery()
        if b.capacity < 20:
            vex.screen_print(0, "LOW BATTERY", 0xFF0000)

    See: https://api.vex.com/v5/home/python/Sensing/Battery.html
    """

def time_us() -> int:
    """Microseconds since the Brain booted (64-bit, never wraps)."""

def exit() -> None:
    """Stop all motors (coast, 0 V) and end the program (returns to the VEXos home screen)."""

COMP_DISABLED: Final[int]
"""competition() bit 0: robot disabled."""
COMP_AUTONOMOUS: Final[int]
"""competition() bit 1: autonomous period (when not disabled)."""
COMP_CONNECTED: Final[int]
"""competition() bit 2: a field/competition switch is connected."""
COMP_FIELD: Final[int]
"""competition() bit 3: the connection is a field controller (not a competition switch)."""

def competition() -> int:
    """Raw competition status bits from VEXos, an OR of COMP_* flags (0 when driver control).

    Example::

        if vex.competition() & vex.COMP_CONNECTED:
            ...  # on a field or competition switch
    """

def competition_mode() -> str:
    """Current period as ``"disabled"``, ``"autonomous"`` or ``"driver"``.

    Disabled wins over autonomous. With no competition switch connected and the robot enabled
    this is ``"driver"``.
    """

class CompetitionChange(BaseException):
    """Raised in the running code when the competition mode changes while
    :func:`competition_watch` is armed (``vexcomp.run`` arms it around each mode's function).

    A BaseException, so ``except Exception`` in robot code lets it through; ``finally`` blocks
    run as it unwinds.
    """

def competition_watch(mode: Optional[str]) -> None:
    """Arm (or with None, disarm) the competition-mode watch used by ``vexcomp.run``.

    While armed with ``mode``, the first time :func:`competition_mode` differs from it,
    :class:`CompetitionChange` is raised in whatever Python code is running: checked every few
    bytecodes and during sleeps, so within about a millisecond. It fires once per arming; if the
    mode already differs, it fires straight away. Disarming also drops a change noticed but not
    yet raised. Most programs use ``vexcomp.run`` instead.

    Raises:
        ValueError: mode isn't ``"disabled"``, ``"autonomous"`` or ``"driver"``.
    """

class Device(NamedTuple):
    """One occupied smart port, from :func:`devices`."""
    port: int
    type: int  # DEVICE_*

def devices() -> list[Device]:
    """Occupied smart ports (1-21) and their device types, in port order.

    Returns:
        list of Device(port, type); ``type`` is one of the DEVICE_* constants (or a raw VEXos
        type code this module has no constant for). Empty ports are omitted. 3-wire devices
        are not listed (only the expander, as DEVICE_ADI).
    """

DEVICE_MOTOR: Final[int]
"""Device type: V5 Smart Motor."""
DEVICE_ROTATION: Final[int]
"""Device type: V5 Rotation Sensor."""
DEVICE_IMU: Final[int]
"""Device type: V5 Inertial Sensor."""
DEVICE_DISTANCE: Final[int]
"""Device type: V5 Distance Sensor."""
DEVICE_RADIO: Final[int]
"""Device type: V5 Robot Radio (before a VEXlink or serial connection is opened)."""
DEVICE_VISION: Final[int]
"""Device type: legacy V5 Vision Sensor."""
DEVICE_ADI: Final[int]
"""Device type: 3-wire expander."""
DEVICE_OPTICAL: Final[int]
"""Device type: V5 Optical Sensor."""
DEVICE_MAGNET: Final[int]
"""Device type: V5 Electromagnet."""
DEVICE_GPS: Final[int]
"""Device type: V5 GPS Sensor."""
DEVICE_AI_VISION: Final[int]
"""Device type: V5 AI Vision Sensor."""
DEVICE_SERIAL: Final[int]
"""Device type: generic serial (a port opened with SerialPort, or a VEXlink radio)."""

def stop_motors() -> None:
    """Coast every connected motor at 0 V.

    The firmware also does this on soft reset (Ctrl-D), on any crash or uncaught exception, and
    while a debugger has the program paused.
    """

def host_connected() -> bool:
    """True while the hostlink daemon (``host/hostlink.py``) holds the USB link.

    With the daemon attached, the USB user port carries several channels (console, debugger,
    state); without it, the port is plain stdio. The Brain drops back to plain stdio 3 s after
    the daemon goes quiet.
    """

def smartlink(port: Optional[int], baudrate: int = 460800) -> None:
    """Also run the console on a smart port, for the WiFi bridge (``esp32/``) on RS-485.

    Console output then goes to USB and the smart port both, and input comes from both; the
    browser console served by the bridge works as it does over USB. The port is put in generic
    serial mode (it shows as DEVICE_SERIAL; don't open a SerialPort on it). Stays on across soft
    resets. At boot, ``/sd/smartlink.txt`` containing ``PORT [BAUDRATE]`` does the same.

    Args:
        port: smart port 1-21, or None to turn it off.
        baudrate: must match the bridge's (``esp32/platformio.ini``).

    Raises:
        ValueError: port isn't 1-21, or baudrate isn't 1-921600.
    """

class SmartlinkInfo(NamedTuple):
    """From :func:`smartlink_info`."""
    port: Optional[int]  # None: off
    baudrate: int
    connected: bool      # the bridge polled within the last second
    frames_ok: int       # valid frames from the bridge
    frames_bad: int      # corrupt frames (noise, collisions)
    dups: int            # resent input already taken (a reply was lost)
    refused: int         # input refused because stdin was full (the bridge resends it)
    replies_dropped: int # replies VEXos had no transmit room for
    out_dropped: int     # output bytes dropped because the bridge stopped taking output

def smartlink_info() -> SmartlinkInfo:
    """State and counters of the smart-port console (:func:`smartlink`)."""

class SDCard:
    """The microSD card as a block device, for ``vfs.VfsFat``. The firmware already mounts it at
    ``/sd`` (see the ``vexsd`` module): use this only to format a card or mount it yourself::

        import vfs, vex
        vfs.VfsFat.mkfs(vex.SDCard())     # erases the card: one FAT filesystem, no partitions

    Sectors go through VEXos's internal SD driver, found by VEXos version (1.1.3 so far) and
    checked against the recorded code. Calls block the program while the card works (a 4 KiB
    write takes up to ~26 ms).

    Raises:
        OSError: on an unsupported VEXos version (with the reason), ENODEV without a card, EIO
            if VEXos can't start the card.
    """
    def __init__(self) -> None: ...
    def readblocks(self, block: int, buf: bytearray) -> None:
        """Read ``len(buf) // 512`` sectors from ``block`` on. Raises OSError(EIO)."""
    def writeblocks(self, block: int, buf: bytes) -> None:
        """Write ``len(buf) // 512`` sectors from ``block`` on. Raises OSError(EIO)."""
    def ioctl(self, op: int, arg: int) -> int:
        """Block device control: 4 the sector count, 5 the sector size (512); others 0."""

class HostChannel:
    """A hostlink channel as a byte stream (requires the daemon, see :func:`host_connected`).

    Channel 1 carries the debugger (relayed by the daemon to TCP 5678); channel 2 carries data
    from a coprocessor or host program (TCP 5679). A stream: ``read()``, ``readinto()``,
    ``readline()`` and ``write()``, pollable with ``select``. Reads never block and return None
    when nothing is waiting. Incoming data is buffered (8 KiB for channel 1, 2 KiB for channel
    2); frames that don't fit are dropped and counted by :meth:`dropped`.

    Example::

        ch = vex.HostChannel(2)
        while True:
            line = ch.readline()
            if line:
                print("from host:", line)

    Args:
        channel: 1 (debug) or 2 (state).
    """
    def __init__(self, channel: int) -> None: ...
    def any(self) -> int:
        """Bytes waiting to be read."""
    def read(self, n: int = -1) -> Optional[bytes]:
        """Up to ``n`` waiting bytes (all if ``n`` < 0), or None if none."""
    def readinto(self, buf: bytearray, n: int = -1) -> Optional[int]: ...
    def readline(self) -> Optional[bytes]: ...
    def write(self, data: bytes) -> int:
        """Send ``data``; raises OSError(ENOTCONN) when the daemon isn't attached."""
    def close(self) -> None: ...
    def dropped(self) -> int:
        """Frames dropped so far because the receive buffer was full."""

def _jt(offset: int, *args: Union[int, bytes, bytearray]) -> int:
    """Testing only: call the VEXos jump-table function at ``offset`` (a multiple of 4, at most
    0xffc) with up to 4 word arguments and return its 32-bit result. An int is passed as is,
    bytes or a bytearray as a pointer to its data (NUL-terminate strings yourself). Nothing is
    checked: a wrong call can hang or crash the program, or worse. For probing undocumented SDK
    behaviour (``tests/hw/sd_probe.py``).

    Raises:
        ValueError: a bad offset.
    """

def _call(address: int, *args: Union[int, bytes, bytearray]) -> int:
    """Testing only: as ``_jt``, but calls the ARM-mode function at an absolute ``address`` (VEXos
    internals found by disassembly; how ``vex.SDCard``'s routines were found). Even less checked.
    """

def _crash(kind: str) -> None:
    """Testing only: crash deliberately. kind: "data", "undef", "prefetch" or "fatal".

    Raises:
        ValueError: any other kind.
    """

# ---------------------------------------------------------------------------------------------
# Screen (480 x 240 below the status bar) and touch
# ---------------------------------------------------------------------------------------------
# Coordinates are pixels, (0, 0) at the top-left of the area below the 32 px status bar, x right,
# y down. Colors are 0xRRGGBB. Drawing is immediate unless screen_double_buffer(True) is on.
# See: https://api.vex.com/v5/home/python/Screen.html

SCREEN_WIDTH: Final[int]
"""Drawable width in pixels (480)."""
SCREEN_HEIGHT: Final[int]
"""Drawable height in pixels (240), below the 32 px status bar."""

def screen_clear(color: int = 0x000000) -> None:
    """Fill the whole drawable area (below the status bar) with ``color``.

    Also sets the background color used by opaque text. Text drawn by screen_print and
    screen_text is erased with the rest.
    """

def screen_print(line: int, text: str, color: int = 0xFFFFFF) -> None:
    """Print ``text`` on a text line, 0-11 (20 px each, normal 10x17 px characters).

    Args:
        line: 0-11, counted from the top of the drawable area.
        text: Drawn from the left edge (48 normal characters fit across the screen).
        color: 0xRRGGBB foreground.
    """

def screen_text(x: int, y: int, text: str, color: int = 0xFFFFFF, *, size: str = "normal",
                background: Optional[int] = None) -> None:
    """Draw text with its top-left at pixel (x, y).

    Args:
        size: "small", "normal" or "large". Character cells: small 8x13, normal 10x17 (VEXos's
            default, also used by screen_print), large 15x25 px.
        background: If given (0xRRGGBB), the text cell is filled with it first; if None the text
            is drawn transparently over what is there.

    Raises:
        ValueError: unknown ``size``.

    Example::

        vex.screen_text(10, 10, "Hello", 0x00FF00, size="large", background=0x000000)
    """

def screen_fill(x1: int, y1: int, x2: int, y2: int, color: int) -> None:
    """Draw a filled rectangle between corners (x1, y1) and (x2, y2), both inclusive."""

def screen_rect(x1: int, y1: int, x2: int, y2: int, color: int) -> None:
    """Draw a rectangle outline between corners (x1, y1) and (x2, y2), both inclusive."""

def screen_line(x1: int, y1: int, x2: int, y2: int, color: int) -> None:
    """Draw a 1 px line from (x1, y1) to (x2, y2)."""

def screen_pixel(x: int, y: int, color: int) -> None:
    """Set one pixel. Negative coordinates draw nothing."""

def screen_circle(x: int, y: int, radius: int, color: int, *, fill: bool = False) -> None:
    """Draw a circle centred on (x, y) with ``radius`` pixels; filled if ``fill`` is true."""

def screen_text_size(text: str, size: str = "normal") -> tuple[int, int]:
    """Measure ``text`` in pixels without drawing it.

    Args:
        size: "small", "normal" or "large" (see screen_text).

    Returns:
        (width, height) in pixels.
    """

def screen_double_buffer(enable: bool) -> None:
    """Turn double buffering on or off.

    With it on, drawing goes to a back buffer and is shown only by screen_render(), which stops
    flicker when redrawing every frame. Turning it off shows drawing immediately again.
    """

def screen_render() -> None:
    """Show everything drawn since the last render (double buffering only; see
    screen_double_buffer). Call once per frame."""

TOUCH_RELEASED: Final[int]
"""Touch.event: the finger was lifted."""
TOUCH_PRESSED: Final[int]
"""Touch.event: the screen was just pressed."""
TOUCH_HELD: Final[int]
"""Touch.event: the press is still held (auto-repeat)."""

class Touch(NamedTuple):
    """Last touch event on the Brain screen, from :func:`touch`."""
    event: int          # TOUCH_*
    x: int              # screen coordinates (y below the status bar)
    y: int
    press_count: int    # total presses since boot
    release_count: int  # total releases since boot

def touch() -> Touch:
    """Last touch event and position (the position persists after release).

    Compare ``press_count`` with its previous value to detect a new tap. A touch on the status
    bar can report a negative ``y``.
    """

# ---------------------------------------------------------------------------------------------
# Controller
# ---------------------------------------------------------------------------------------------

BTN_L1: Final[int]
"""Controller.buttons() mask: L1 (bit 0)."""
BTN_L2: Final[int]
"""Controller.buttons() mask: L2 (bit 1)."""
BTN_R1: Final[int]
"""Controller.buttons() mask: R1 (bit 2)."""
BTN_R2: Final[int]
"""Controller.buttons() mask: R2 (bit 3)."""
BTN_UP: Final[int]
"""Controller.buttons() mask: D-pad up (bit 4)."""
BTN_DOWN: Final[int]
"""Controller.buttons() mask: D-pad down (bit 5)."""
BTN_LEFT: Final[int]
"""Controller.buttons() mask: D-pad left (bit 6)."""
BTN_RIGHT: Final[int]
"""Controller.buttons() mask: D-pad right (bit 7)."""
BTN_X: Final[int]
"""Controller.buttons() mask: X (bit 8)."""
BTN_B: Final[int]
"""Controller.buttons() mask: B (bit 9)."""
BTN_Y: Final[int]
"""Controller.buttons() mask: Y (bit 10)."""
BTN_A: Final[int]
"""Controller.buttons() mask: A (bit 11)."""

class Axes(NamedTuple):
    """The four joystick axes of a controller, from :meth:`Controller.axes`."""
    left_x: int   # -127..127, right is positive
    left_y: int   # up is positive
    right_x: int
    right_y: int

class Controller:
    """V5 Controller (276-4820): two joysticks, 12 buttons, a 3 x 19 character screen, rumble.

    Args:
        partner: False for the primary controller, True for the partner controller.

    Notes:
        Methods never raise PortError; with no controller connected the axes and buttons read 0
        and ``connected()`` is False. Axes have no built-in dead band: apply your own.

    Example::

        c = vex.Controller()
        if c.pressed() & vex.BTN_A:
            c.rumble(".")
        left = c.axes().left_y

    See: https://api.vex.com/v5/home/python/Controller.html
    """
    def __init__(self, partner: bool = False) -> None: ...
    def connected(self) -> bool:
        """True if this controller is connected to the Brain (radio link up)."""
    def axes(self) -> Axes:
        """Joystick positions, each -127..127 (VEXcode reports -100..100). Up and right are positive."""
    def buttons(self) -> int:
        """Bitmask of BTN_* currently held. Does not allocate, so it is cheap to call every loop."""
    def pressed(self) -> int:
        """BTN_* bits that went down since the previous pressed() call (edge detection).

        State starts from the buttons held at construction, so a button already held does not
        count as pressed. Each controller object keeps its own state.
        """
    def released(self) -> int:
        """BTN_* bits that went up since the previous released() call (edge detection)."""
    def print(self, line: int, col: int, text: str) -> None:
        """Draw text on the controller screen.

        Args:
            line: 0-2.
            col: 0-18 (19 columns).
            text: Drawn from ``col``; it does not clear the rest of the line.

        Raises:
            ValueError: line or col out of range.

        VEXos sends one update per ~50 ms, so printing faster than that drops updates; print
        once per loop iteration of 50 ms or more.
        """
    def clear(self) -> None:
        """Clear the whole controller screen."""
    def rumble(self, pattern: str) -> None:
        """Vibrate the controller.

        Args:
            pattern: Up to 8 characters of "." (short), "-" (long) and " " (pause).

        Raises:
            ValueError: pattern longer than 8 or with other characters.
        """
    def battery(self) -> int:
        """Controller battery charge, % (0-100)."""

# ---------------------------------------------------------------------------------------------
# Smart devices
# ---------------------------------------------------------------------------------------------

class SmartDevice:
    """Base class of every device on a smart port (1-21)."""
    port: int
    """The smart port number, 1-21."""
    def connected(self) -> bool:
        """True if the expected kind of device is on the port. Never raises."""

COAST: Final[int]
"""Motor stop mode: free-spin, no braking."""
BRAKE: Final[int]
"""Motor stop mode: shorted windings resist motion (the default for Motor.stop())."""
HOLD: Final[int]
"""Motor stop mode: actively hold the position at which it stopped."""
GEARSET_36: Final[int]
"""Motor gearset: red cartridge, 36:1, 100 rpm."""
GEARSET_18: Final[int]
"""Motor gearset: green cartridge, 18:1, 200 rpm (the default)."""
GEARSET_6: Final[int]
"""Motor gearset: blue cartridge, 6:1, 600 rpm."""

class MotorTelemetry(NamedTuple):
    """All of a motor's electrical and status readings in one call, from :meth:`Motor.telemetry`."""
    voltage: int            # mV applied
    current: int            # mA (see the note on Motor.current())
    power: float            # W
    torque: float           # Nm
    efficiency: float       # %
    temperature: float      # C
    current_limit: int      # mA
    at_current_limit: bool  # True while the current limit is throttling the motor
    faults: int             # raw VEXos fault bits
    flags: int              # raw VEXos status bits

class Motor(SmartDevice):
    """V5 Smart Motor (276-4840, 11 W) with a built-in encoder and velocity/position controller.

    Args:
        port: Smart port 1-21.
        reversed: Flip the direction of rotation, positions and speeds.
        gearset: GEARSET_36, GEARSET_18 (default) or GEARSET_6. VEXos cannot detect the
            cartridge, so this must match the one installed or speeds and positions will be
            scaled wrongly.

    Notes:
        Position is in degrees of the output shaft; speed in rpm of the output shaft (the
        motor is switched to degree units at construction). Gearset, direction and units are
        written to the motor at construction. Max speed is about 100/200/600 rpm for
        red/green/blue; stall torque is 2.1 Nm with the red cartridge. Above about 55 C VEXos
        reduces the current limit, and at 70 C the motor stops until it cools. Commands
        return immediately; the motor's own controller carries them out. Every command that
        starts motion (voltage, velocity, move_to, move_by) also sets the brake mode to COAST;
        call stop(HOLD) afterwards to hold position.

    Example::

        m = vex.Motor(1, gearset=vex.GEARSET_18, reversed=True)
        m.move_to(360, 100)       # one output revolution at 100 rpm
        m.stop(vex.HOLD)

    See: https://kb.vex.com/hc/en-us/articles/360060929971-Understanding-V5-Smart-Motors
    """
    def __init__(self, port: int, *, reversed: bool = False, gearset: int = ...) -> None: ...
    def voltage(self, millivolts: int) -> None:
        """Open-loop drive at a fixed voltage, -12000..12000 mV (clamped). Negative is reverse.

        No speed regulation: speed varies with load and battery. 12000 mV is full power.
        """
    def velocity(self, rpm: int) -> None:
        """Closed-loop speed on the motor's controller, in rpm at the output of the gearset.

        Args:
            rpm: Signed target; the gearset maximum is about 100, 200 or 600 rpm.
        """
    def stop(self, mode: int = BRAKE) -> None:
        """Stop the motor and apply a stopping mode.

        Args:
            mode: COAST, BRAKE (default) or HOLD.

        Raises:
            ValueError: unknown mode.
        """
    def move_to(self, degrees: float, rpm: int) -> None:
        """Start moving to an absolute position target, without waiting.

        Args:
            degrees: Target position in degrees on the position() scale (see set_position()).
            rpm: Speed limit while travelling, rpm at the output.

        Poll position() against the target to know when it arrives.
        """
    def move_by(self, degrees: float, rpm: int) -> None:
        """Start moving by ``degrees`` relative to the current target (VEXos semantics), without waiting.

        Args:
            degrees: Signed distance in output-shaft degrees.
            rpm: Speed limit while travelling.
        """
    def position(self) -> float:
        """Output-shaft position in degrees (unbounded, counted from the last reset/set)."""
    def set_position(self, degrees: float) -> None:
        """Declare the current shaft position to be ``degrees`` (does not move the motor)."""
    def reset_position(self) -> None:
        """Declare the current shaft position to be 0 (does not move the motor)."""
    def speed(self) -> float:
        """Measured output speed in rpm (signed). Refreshes about every 10 ms."""
    def current(self) -> int:
        """Motor current in mA as reported by the motor.

        Not real battery draw while holding a position: it reads 2-3 A at 0 V / 0 W there.
        """
    def temperature(self) -> float:
        """Motor temperature in degrees C."""
    def telemetry(self) -> MotorTelemetry:
        """Voltage, current, power, torque, efficiency, temperature, current limit and raw
        fault/status bits in one tuple (one port check instead of several)."""
    @overload
    def current_limit(self) -> int:
        """Get, or set when given, the motor's current limit in mA.

        Args:
            milliamps: New limit. VEXos default is 2500 (lower it when more than 8 motors
                share the battery to avoid brown-outs). Not clamped by this module.

        Returns:
            The current limit in mA when called without an argument, else None.
        """
    @overload
    def current_limit(self, milliamps: int) -> None: ...
    @overload
    def voltage_limit(self) -> int:
        """Get, or set when given, the motor's voltage limit in mV (the cap on voltage())."""
    @overload
    def voltage_limit(self, millivolts: int) -> None: ...

IMU_CALIBRATING: Final[int]
"""Imu.status() bit 0: calibration in progress."""

class Attitude(NamedTuple):
    """Orientation as three angles in degrees (Imu and Gps), roll/pitch/yaw about the sensor's axes."""
    pitch: float
    roll: float
    yaw: float

class Quaternion(NamedTuple):
    """Orientation as a unit quaternion: vector part (x, y, z) and scalar part w."""
    x: float
    y: float
    z: float
    w: float

class Vector3(NamedTuple):
    """A 3-axis reading in the sensor's own axes (see Imu.gyro / Imu.accel)."""
    x: float
    y: float
    z: float

class Imu(SmartDevice):
    """V5 Inertial Sensor (276-4855): 3-axis gyroscope and 3-axis accelerometer.

    Args:
        port: Smart port 1-21.

    Notes:
        Call calibrate() once at program start, with the robot still, and wait for
        calibrating() to be False before reading. Calibration takes about 2 s and can be done
        in any of the six mounting orientations. The gyro saturates above 1000 deg/s (readings
        become wrong beyond that) and the accelerometer measures up to 4 g. set_heading() and
        set_rotation() are software offsets kept in this Python object (the sensor itself is not
        changed), so a second Imu object on the same port starts without them.

    Example::

        imu = vex.Imu(2)
        imu.calibrate()
        while imu.calibrating():
            pass
        print(imu.heading())

    See: https://api.vex.com/v5/home/python/Inertial.html
    """
    def __init__(self, port: int) -> None: ...
    def calibrate(self) -> None:
        """Start calibration (~2 s, keep the robot still). Non-blocking: poll calibrating().

        Heading, rotation and rates are inaccurate if the robot moves during calibration.
        """
    def calibrating(self) -> bool:
        """True while calibration is running.

        Reports True from the moment calibrate() is called (up to 1 s while VEXos starts it)
        until the sensor finishes.
        """
    def status(self) -> int:
        """Raw status bits (IMU_CALIBRATING)."""
    def heading(self) -> float:
        """Heading 0..360 degrees, clockwise-positive, wrapping at 360."""
    def rotation(self) -> float:
        """Unbounded yaw in degrees, clockwise-positive (two full turns read 720)."""
    def set_heading(self, degrees: float) -> None:
        """Make the current heading read ``degrees`` (an offset; does not touch the sensor)."""
    def set_rotation(self, degrees: float) -> None:
        """Make the current rotation read ``degrees`` (an offset; does not touch the sensor)."""
    def attitude(self) -> Attitude:
        """Orientation as Attitude(pitch, roll, yaw) in degrees."""
    def quaternion(self) -> Quaternion:
        """Orientation as Quaternion(x, y, z, w)."""
    def gyro(self) -> Vector3:
        """Angular rate about each axis, degrees/s (up to +/-1000)."""
    def accel(self) -> Vector3:
        """Acceleration along each axis, g (up to +/-4); a still sensor reads 1 g on its vertical axis."""
    def data_rate(self, ms: int) -> None:
        """Update interval in ms (5 ms minimum; smaller values are raised to 5)."""

class Rotation(SmartDevice):
    """V5 Rotation Sensor (276-6050): absolute shaft angle, accumulated position and speed.

    Args:
        port: Smart port 1-21.
        reversed: Count the opposite way (done in software by this module).

    Notes:
        Takes a 1/4" shaft (1/8" with the supplied inserts). angle() is absolute and survives
        power cycles; position() is a running total that is not saved across power cycles.
        Readings are in 0.01 degree steps (VEX lists 0.088 deg accuracy).

    Example::

        r = vex.Rotation(3, reversed=True)
        r.reset_position()
        print(r.angle(), r.position())

    See: https://kb.vex.com/hc/en-us/articles/360051368331-Using-the-Rotation-Sensor-with-VEX-V5
    """
    def __init__(self, port: int, *, reversed: bool = False) -> None: ...
    def angle(self) -> float:
        """Absolute shaft angle in degrees, 0 <= angle < 360 (survives power cycles; reversed counts the other way)."""
    def position(self) -> float:
        """Accumulated rotation in degrees since reset/set (unbounded, signed)."""
    def velocity(self) -> float:
        """Shaft speed in degrees/s (signed)."""
    def set_position(self, degrees: float) -> None:
        """Make the current position read ``degrees`` (does not affect angle())."""
    def reset_position(self) -> None:
        """Make the current position read 0 (does not affect angle())."""
    def set_reversed(self, reversed: bool) -> None:
        """Change the counting direction. position() continues from its current value."""
    def data_rate(self, ms: int) -> None:
        """Update interval in ms (5 ms minimum, rounded down to a multiple of 5)."""
    def status(self) -> int:
        """Raw VEXos status bits."""

class DistanceObject(NamedTuple):
    """The object a Distance sensor sees, from :meth:`Distance.object`."""
    distance: int        # mm
    confidence: float    # 0..1 (1 when the object is under 200 mm)
    size: int            # relative size 0..400
    velocity: float      # m/s, positive approaching

class Distance(SmartDevice):
    """V5 Distance Sensor (276-4852): Class 1 laser time-of-flight range finder.

    Args:
        port: Smart port 1-21.

    Notes:
        Measures one object straight ahead (narrow field of view), 20-2000 mm. Accuracy is about
        +/-15 mm below 200 mm and about 5 % above. Shiny, dark or very small targets read less
        reliably. Returns None while the sensor is starting up or sees nothing. Do not block the
        laser window.

    Example::

        d = vex.Distance(4)
        mm = d.distance()
        if mm is not None and mm < 150:
            ...  # object close

    See: https://kb.vex.com/hc/en-us/articles/360050696511-Using-the-Distance-Sensor-with-VEX-V5
    """
    def __init__(self, port: int) -> None: ...
    def object(self) -> Optional[DistanceObject]:
        """The detected object, or None if nothing is in range (~20 mm - 2 m) or the sensor is starting.

        ``size`` is the sensor's relative size value (VEXcode's none/small/medium/large classes
        are not used here); ``velocity`` is positive when the object approaches.
        """
    def distance(self) -> Optional[int]:
        """Distance to the object in mm, or None when there is none."""
    def status(self) -> int:
        """Raw VEXos status (0 while starting up)."""

class Rgb(NamedTuple):
    """Processed color from Optical.rgb(): channel values and overall brightness."""
    red: float
    green: float
    blue: float
    brightness: float

class RawColor(NamedTuple):
    """Unprocessed sensor counts from Optical.raw(); ``clear`` is the unfiltered channel."""
    red: int
    green: int
    blue: int
    clear: int

class Gesture(NamedTuple):
    """A hand gesture detected by an Optical sensor (see Optical.gesture())."""
    direction: str   # "up", "down", "left", "right"
    up: int          # raw per-direction sensor values
    down: int
    left: int
    right: int
    count: int
    time: int        # ms

class Optical(SmartDevice):
    """V5 Optical Sensor (276-7043): color (hue/saturation/brightness), proximity and gestures.

    Args:
        port: Smart port 1-21.

    Notes:
        Has a white LED (see led()) that helps color reading in low light; color is most
        reliable closer than about 100 mm. Proximity uses a built-in infrared LED, so readings
        also depend on ambient light and on the object's reflectivity.

    Example::

        o = vex.Optical(5)
        o.led(100)
        if 340 < o.hue() or o.hue() < 20:
            print("red")

    See: https://kb.vex.com/hc/en-us/articles/360051005291-Using-the-Optical-Sensor-with-VEX-V5
    """
    def __init__(self, port: int) -> None: ...
    def hue(self) -> float:
        """Hue 0..360 degrees on the color wheel (red wraps around 0)."""
    def saturation(self) -> float:
        """Color saturation, 0..1."""
    def brightness(self) -> float:
        """Reflected light, 0..1."""
    def proximity(self) -> float:
        """Closeness of an object, 0 (far) .. 1 (near)."""
    def rgb(self) -> Rgb:
        """Processed color as Rgb(red, green, blue, brightness)."""
    def raw(self) -> RawColor:
        """Raw sensor counts as RawColor(red, green, blue, clear)."""
    @overload
    def led(self) -> int:
        """Get, or set when given, the white LED brightness.

        Args:
            percent: 0-100 (clamped); 0 turns the LED off.

        Returns:
            The LED brightness in % when called without an argument, else None.
        """
    @overload
    def led(self, percent: int) -> None: ...
    @overload
    def integration_time(self) -> float:
        """Get, or set when given, the color integration time in ms.

        Args:
            ms: 3..712 (clamped). Longer times give less noisy color readings but a slower
                update rate.
        """
    @overload
    def integration_time(self, ms: float) -> None: ...
    def gestures(self, enable: bool) -> None:
        """Turn gesture detection on or off. It must be on for gesture() to report anything."""
    def gesture(self) -> Optional[Gesture]:
        """The last gesture seen (hand swiped over the sensor), or None if there is none."""
    def status(self) -> int:
        """Raw VEXos status bits."""

class Point(NamedTuple):
    """A 2-D position in metres (x, y)."""
    x: float
    y: float

class Gps(SmartDevice):
    """V5 GPS Sensor (276-7405): field position and heading from the field's code strips, plus an IMU.

    Args:
        port: Smart port 1-21.

    Notes:
        A camera that reads the printed field code on the field walls; it needs a clear view of
        a stretch of the strip, so mount it upright, high enough to see the strip, and (VEX
        recommends) facing backwards, parallel to the robot's rear. Position is most accurate
        when the robot is still. Field coordinates are metres, origin at the field centre, edges
        about +/-1.8 m. Heading is field heading, 0 at the top of the field, clockwise. It also
        contains a gyro (+/-1000 deg/s) and accelerometer (+/-4 g). The ``position`` reference
        point is the robot point set with offset(), not the sensor itself. set_heading() and
        set_rotation() are software offsets in this object. VEX's signal ``quality`` is not
        exposed: use error() and status().

    Example::

        g = vex.Gps(6)
        g.offset(0.0, 0.1)           # sensor offset from the robot point, metres
        p = g.position()
        print(p.x, p.y, g.heading())

    See: https://kb.vex.com/hc/en-us/articles/360061932711-Using-the-GPS-Sensor-with-VEX-V5
    """
    def __init__(self, port: int) -> None: ...
    def position(self) -> Point:
        """Field position of the configured robot point, metres from the field centre."""
    def heading(self) -> float:
        """Field heading 0..360 degrees, clockwise from the top of the field."""
    def rotation(self) -> float:
        """Unbounded heading in degrees (keeps counting past 360)."""
    def set_heading(self, degrees: float) -> None:
        """Make the current heading read ``degrees`` (a software offset)."""
    def set_rotation(self, degrees: float) -> None:
        """Make the current rotation read ``degrees`` (a software offset)."""
    @overload
    def offset(self) -> Point:
        """Get, or set when given, the sensor's position relative to the robot point, metres.

        Args:
            x: Offset in metres.
            y: Offset in metres.

        Returns:
            Point(x, y) when called without arguments, else None.
        """
    @overload
    def offset(self, x: float, y: float) -> None: ...
    def set_position(self, x: float, y: float, heading: float) -> None:
        """Set an initial pose estimate: x, y in metres, heading in degrees.

        Used until the sensor sees the field strip; use it when starting too close to a wall to
        see enough of the code.
        """
    def error(self) -> float:
        """RMS position error estimate, metres (smaller is better)."""
    def attitude(self) -> Attitude:
        """Sensor orientation as Attitude(pitch, roll, yaw), degrees."""
    def quaternion(self) -> Quaternion:
        """Sensor orientation as Quaternion(x, y, z, w)."""
    def gyro(self) -> Vector3:
        """Angular rate about each axis, degrees/s."""
    def accel(self) -> Vector3:
        """Acceleration along each axis, g."""
    def data_rate(self, ms: int) -> None:
        """Update interval in ms (5 ms minimum)."""
    def status(self) -> int:
        """Raw VEXos status bits."""

class VisionObject(NamedTuple):
    """One object seen by a legacy Vision Sensor, from :meth:`Vision.objects`."""
    signature: int   # 1-7, or a color-code id
    x: int           # left, pixels (0..315)
    y: int           # top, pixels (0..211)
    width: int
    height: int
    angle: float     # degrees, color codes only

class Vision(SmartDevice):
    """Legacy V5 Vision Sensor (276-4850): color-signature camera, 316 x 212 px.

    Args:
        port: Smart port 1-21.

    Notes:
        Tracks up to 7 color signatures and color codes (ordered patterns of signatures).
        Signatures are taught with VEXcode's Vision Utility (or set_signature() with the values
        it displays). Reports at most 64 objects per call. It can host a Wi-Fi hotspot (wifi()).
        Not the newer AI Vision Sensor: see AiVision.

    Example::

        v = vex.Vision(7)
        v.set_signature(1, 5000, 8000, 6500, -3000, -1000, -2000, 2.5)
        objs = v.objects()
        if objs:
            print(objs[0].x, objs[0].width)

    See: https://kb.vex.com/hc/en-us/articles/360035951911-Using-the-Vision-Utility-with-the-Vision-Sensor
    """
    def __init__(self, port: int) -> None: ...
    def objects(self) -> list[VisionObject]:
        """Detected objects, largest (by area) first; empty list if none."""
    def set_signature(self, id: int, u_min: int, u_max: int, u_mean: int, v_min: int, v_max: int,
                      v_mean: int, range: float, type: int = 0) -> None:
        """Store a color signature, using the values VEXcode's Vision Utility shows.

        Args:
            id: Signature 1-7.
            u_min, u_max, u_mean, v_min, v_max, v_mean: The signature's U/V color bounds.
            range: Detection range scale factor from the utility.
            type: 0 for a normal signature.

        Raises:
            ValueError: ``id`` outside 1-7.
        """
    @overload
    def brightness(self) -> int:
        """Get, or set when given, the camera brightness, 0-100 % (clamped)."""
    @overload
    def brightness(self, percent: int) -> None: ...
    @overload
    def white_balance(self) -> Optional[int]:
        """The manual white balance (0xRRGGBB), or None in automatic mode."""
    @overload
    def white_balance(self, rgb: int) -> None:
        """Get, or set a manual white balance when given (0xRRGGBB). Setting switches off automatic mode."""
    def auto_white_balance(self) -> None:
        """Return to automatic white balance."""
    def led(self, rgb: Optional[int] = None, *, brightness: int = 100) -> None:
        """Set the LED to a fixed color, or None to let the sensor drive it.

        Args:
            rgb: 0xRRGGBB, or None for the sensor's own behaviour (automatic).
            brightness: 0-100 % (clamped); used only with a fixed color.
        """
    def wifi(self, enable: bool) -> None:
        """Turn the sensor's Wi-Fi hotspot (live image web page) on or off."""

AI_VISION_COLOR: Final[int]
"""AiVision.mode() flag: detect color signatures (and color codes built from them)."""
AI_VISION_TAGS: Final[int]
"""AiVision.mode() flag: detect AprilTags."""
AI_VISION_MODEL: Final[int]
"""AiVision.mode() flag: detect objects with the sensor's AI model."""

class AiVisionObject(NamedTuple):
    """One detection from an AI Vision Sensor, from :meth:`AiVision.objects`."""
    kind: str        # "color", "code", "tag", "model"
    id: int          # color/code id, tag id, or model class id
    x: int           # centre (color, code, model) or tag centre, pixels
    y: int
    width: int       # 0 for tags
    height: int
    angle: float     # degrees (code, tag); 0 otherwise
    confidence: int  # model objects; 0 otherwise

class AiVision(SmartDevice):
    """V5 AI Vision Sensor (276-8659): detects colors, color codes, AprilTags and AI objects.

    Args:
        port: Smart port 1-21.

    Notes:
        320 x 240 pixel image (74 x 63 degree field of view). Constructing the object resets the
        sensor's detection mode. Up to 7 color signatures (set_color) and 8 color codes
        (set_code). Pixel coordinates have (0, 0) at the top-left of the image. At most 32
        objects are reported per call, in the order VEXos gives them (not sorted by size).
        Colors, tags and models can also be configured with VEXcode's AI Vision Utility.

    Example::

        ai = vex.AiVision(8)
        ai.mode(vex.AI_VISION_COLOR | vex.AI_VISION_TAGS)
        ai.set_color(1, 0xCC2222, 10.0, 0.2)
        for o in ai.objects():
            if o.kind == "color":
                print(o.id, o.x, o.y)

    See: https://kb.vex.com/hc/en-us/articles/24062385752212-Getting-Started-with-the-AI-Vision-Sensor-with-VEX-V5
    """
    def __init__(self, port: int) -> None: ...
    def objects(self) -> list[AiVisionObject]:
        """Current detections (any enabled kind); empty list if none.

        Coordinates are the centre of the object in pixels. For tags, x and y are the mean of
        the four corners, width and height are 0, and ``angle`` is the top edge's rotation in
        degrees. Model detections carry the class id in ``id`` and the score in ``confidence``.
        """
    @overload
    def mode(self) -> int:
        """Get, or set when given, which detectors run (an OR of AI_VISION_* flags).

        Args:
            flags: AI_VISION_COLOR, AI_VISION_TAGS and/or AI_VISION_MODEL; detectors not listed
                are turned off. Other bits are ignored.

        Returns:
            The enabled flags when called without an argument, else None.
        """
    @overload
    def mode(self, flags: int) -> None: ...
    def set_color(self, id: int, rgb: int, hue_range: float, saturation_range: float) -> None:
        """Define color description ``id`` (1-7) by a target color and tolerances.

        Args:
            id: 1-7.
            rgb: Target color, 0xRRGGBB.
            hue_range: Hue tolerance in degrees (VEX examples use about 10).
            saturation_range: Saturation tolerance, 0..1 (VEX examples use about 0.2).

        Raises:
            ValueError: ``id`` outside 1-7.
        """
    def set_code(self, id: int, colors: Sequence[int]) -> None:
        """Define color code ``id`` (1-8) as an ordered pattern of 2-7 color ids.

        Raises:
            ValueError: ``id`` outside 1-8, fewer than 2 or more than 7 colors, or a color id
                outside 1-7.
        """
    def class_name(self, id: int) -> str:
        """Name of AI model class ``id`` (for model detections), as stored in the sensor."""
    def temperature(self) -> float:
        """Sensor temperature in degrees C."""
    def status(self) -> int:
        """Raw VEXos status bits."""

class Electromagnet(SmartDevice):
    """V5 Electromagnet: a permanent magnet that an energizing pulse boosts or cancels.

    Args:
        port: Smart port 1-21.

    Notes:
        Intended for the V5 Workcell. The magnet holds a part on its own; a pulse of one polarity
        strengthens the hold and the opposite polarity releases the part. After an energizing
        pulse it needs a rest (VEX documents about 1 s after a 1 s pulse) before it accepts
        another. power() does not block: the pulse ends by itself.

    Example::

        em = vex.Electromagnet(9)
        em.power(100, 500)     # strong pulse for 500 ms
        em.power(-100, 500)    # opposite polarity

    See: https://api.vex.com/v5/home/blocks/magnet.html
    """
    def __init__(self, port: int) -> None: ...
    @overload
    def power(self) -> float:
        """Get, or energise when given, the magnet.

        Args:
            percent: -100..100 (clamped, truncated to whole percent); the sign selects the
                polarity.
            ms: Pulse length, 0-2000 ms (clamped), default 1000.

        Returns:
            The current power in % when called without arguments, else None. Does not block.
        """
    @overload
    def power(self, percent: float, ms: int = 1000) -> None: ...
    def current(self) -> float:
        """Coil current in A."""
    def temperature(self) -> float:
        """Magnet temperature in degrees C."""
    def status(self) -> int:
        """Raw VEXos status bits."""

class SerialPort(SmartDevice):
    """RS-485 serial on a smart port: a non-blocking byte stream.

    Args:
        port: Smart port 1-21 (the port's RS-485 lines, not a smart device).
        baudrate: 1-921600, default 115200.

    Notes:
        A stream: read(), readinto(), readline(), write(), and select/asyncio polling work, and
        none of them block (``read`` returns None when no data is waiting). The port reports as
        DEVICE_SERIAL once VEXos has processed the enable request, a few milliseconds after
        construction, so a call made immediately may raise PortError. An unplugged port makes
        a poll report an error so waiting tasks wake and the next read raises PortError.

    Example::

        s = vex.SerialPort(10, 115200)
        s.write(b"ping\\n")
        data = s.read()          # None if nothing arrived yet

    See: https://api.vex.com/v5/home/python/
    """
    def __init__(self, port: int, baudrate: int = 115200) -> None: ...
    def any(self) -> int:
        """Bytes waiting to be read."""
    def read(self, n: int = -1) -> Optional[bytes]:
        """Up to n bytes without blocking (all waiting bytes if n < 0); None if none."""
    def readinto(self, buf: bytearray, n: int = -1) -> Optional[int]:
        """Read into ``buf`` (at most ``n`` bytes, default len(buf)) without blocking.

        Returns:
            Number of bytes stored, or None if nothing was waiting.
        """
    def readline(self) -> Optional[bytes]:
        """Read a line (up to a newline) without blocking; None if nothing is waiting."""
    def write(self, data: bytes) -> int:
        """Queue bytes for sending.

        Returns:
            How many bytes fit in the transmit buffer (can be less than ``len(data)`` or 0 when
            full; check write_free() or retry with the rest).
        """
    def write_free(self) -> int:
        """Bytes of free space in the transmit buffer."""
    def flush(self) -> None:
        """Discard buffered input and output."""
    def baudrate(self, baudrate: int) -> None:
        """Change the baud rate (1-921600).

        Raises:
            ValueError: baudrate out of range.
        """

class Link(SmartDevice):
    """VEXlink: a robot-to-robot link over a V5 Robot Radio (not the radio used for the controller).

    Args:
        port: Smart port 1-21 where the radio is plugged in.
        id: Link name, 1-8 characters. Both robots use the same ``id``.
        manager: Keyword-only and required. True on one robot (the manager/transmitter), False
            on the other.

    Notes:
        A stream of bytes, non-blocking: nothing is read or written until linked() is True
        (``write`` returns 0 and ``read`` returns None). VEX documents about 1040 bytes/s outbound
        for the manager and 520 bytes/s for the other side. Reports as DEVICE_SERIAL once VEXos
        has processed the connection request, so a call right after construction may raise
        PortError. Pick a distinctive id so other teams' links do not collide.

    Example::

        link = vex.Link(11, "TEAM1234", manager=True)
        if link.linked():
            link.write(b"go")
        msg = link.read()

    See: https://api.vex.com/v5/home/python/VEXlink/index.html
    """
    def __init__(self, port: int, id: str, *, manager: bool) -> None: ...
    def linked(self) -> bool:
        """True while the link to the other robot is established."""
    def any(self) -> int:
        """Bytes waiting to be read."""
    def read(self, n: int = -1) -> Optional[bytes]:
        """Up to n bytes without blocking (all waiting if n < 0); None if none or not linked."""
    def write(self, data: bytes) -> int:
        """Queue bytes for sending; returns how many were accepted (0 if not linked or full)."""
    def write_free(self) -> int:
        """Bytes of free space in the transmit buffer."""

# ---------------------------------------------------------------------------------------------
# 3-wire (ADI) devices: port "A".."H"; expander=<smart port> for a 3-wire expander
# ---------------------------------------------------------------------------------------------
# The Brain has eight 3-wire ports A-H; a 3-wire expander (276-5299) adds eight more on one smart
# port. 3-wire devices cannot be detected: construction and reads never fail for a missing sensor
# (an unplugged input just floats), only a missing expander raises PortError.
# See: https://api.vex.com/v5/home/python/3-wire/index.html

class AdiDevice:
    """Base class of every 3-wire (ADI) device."""
    port: int          # 1..8
    """The 3-wire port, 1-8 (A=1 ... H=8). For two-wire devices, the first (odd) port."""
    expander: Optional[int]
    """Smart port of the 3-wire expander, or None for the Brain's own ports."""
    def connected(self) -> bool:
        """True if the Brain or the expander is reachable (3-wire devices can't be detected)."""

class DigitalIn(AdiDevice):
    """Digital input: bumper switch, limit switch, or any high/low signal.

    Args:
        port: "A".."H" or 1-8.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Example::

        bump = vex.DigitalIn("A")
        if not bump.value():      # bumper and limit switches read False when pressed
            ...

    See: https://api.vex.com/v5/home/python/3-wire/digital-in.html
    """
    def __init__(self, port: AdiPort, *, expander: Optional[int] = None) -> None: ...
    def value(self) -> bool:
        """True when the input is high (a bumper or limit switch reads False when pressed)."""

class DigitalOut(AdiDevice):
    """Digital output: LED, relay, or a V5 pneumatic solenoid.

    Args:
        port: "A".."H" or 1-8.
        value: Initial level (default low).
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Notes:
        The level is remembered in the object, so value() returns what you last set (VEXos's
        own readback lags by about 10 ms).

    Example::

        piston = vex.DigitalOut("B")
        piston.value(True)       # extend
        piston.toggle()

    See: https://api.vex.com/v5/home/python/3-wire/digital-out.html
    """
    def __init__(self, port: AdiPort, value: bool = False, *, expander: Optional[int] = None) -> None: ...
    @overload
    def value(self) -> bool:
        """Get the last level set, or set the output when given (True = high)."""
    @overload
    def value(self, value: bool) -> None: ...
    def toggle(self) -> None:
        """Invert the output."""

class AnalogIn(AdiDevice):
    """Analog input (12-bit ADC, 0-5 V) for any sensor that outputs a voltage.

    Args:
        port: "A".."H" or 1-8.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Example::

        a = vex.AnalogIn("C")
        print(a.value(), a.voltage())

    See: https://api.vex.com/v5/home/python/3-wire/analog.html
    """
    def __init__(self, port: AdiPort, *, expander: Optional[int] = None) -> None: ...
    def value(self) -> int:
        """Raw reading 0..4095 (12 bit)."""
    def voltage(self) -> float:
        """Input voltage, 0..5 V."""

class Potentiometer(AdiDevice):
    """V5 3-wire Potentiometer: shaft angle from a variable resistor.

    Args:
        port: "A".."H" or 1-8.
        v2: True for the V2 potentiometer (default), False for the original V1.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Notes:
        Absolute: the reading is kept when the Brain is off. Do not force the shaft past its stops.

    Example::

        pot = vex.Potentiometer("D")
        print(pot.angle())

    See: https://api.vex.com/v5/home/python/3-wire/potentiometer.html
    """
    def __init__(self, port: AdiPort, *, v2: bool = True, expander: Optional[int] = None) -> None: ...
    def angle(self) -> float:
        """Shaft angle in degrees: 0..333 for V2 (0..250 for V1); a 12-bit reading scaled to the range."""

class LineTracker(AdiDevice):
    """V5 3-wire Line Tracker: infrared reflectivity of the surface just below it.

    Args:
        port: "A".."H" or 1-8.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Notes:
        Works about 0.02-0.25 in above the surface (best near 1/8 in). A line is visible only if
        its reflectivity differs enough from the floor: pick a threshold from readings.

    Example::

        lt = vex.LineTracker("E")
        on_line = lt.reflectivity() < 0.3

    See: https://kb.vex.com/hc/en-us/articles/360039287611-Using-the-V5-3-Wire-Line-Tracker
    """
    def __init__(self, port: AdiPort, *, expander: Optional[int] = None) -> None: ...
    def reflectivity(self) -> float:
        """Reflectivity of the surface, 0 (dark) .. 1 (bright)."""
    def raw(self) -> int:
        """Raw 12-bit reading 0..4095 (low on a bright surface)."""

class LightSensor(AdiDevice):
    """V5 3-wire Light Sensor: ambient light level.

    Args:
        port: "A".."H" or 1-8.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Example::

        ls = vex.LightSensor("F")
        print(ls.brightness())

    See: https://api.vex.com/v5/home/python/3-wire/light-sensor.html
    """
    def __init__(self, port: AdiPort, *, expander: Optional[int] = None) -> None: ...
    def brightness(self) -> float:
        """Ambient light, 0 (dark) .. 1 (bright)."""

class Accelerometer(AdiDevice):
    """One axis of the legacy 3-wire accelerometer (each axis uses its own port).

    Args:
        port: "A".."H" or 1-8 for this axis.
        high_sensitivity: Must match the sensor's jumper: True for the +/-2 g setting, False
            for +/-6 g (default).
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Example::

        ax = vex.Accelerometer("G", high_sensitivity=True)
        print(ax.acceleration())

    See: https://api.vex.com/v5/home/python/3-wire/accelerometer.html
    """
    def __init__(self, port: AdiPort, *, high_sensitivity: bool = False,
                 expander: Optional[int] = None) -> None: ...
    def acceleration(self) -> float:
        """Acceleration along this axis in g, centred on zero (range +/-2 g with high_sensitivity=True, +/-6 g otherwise)."""

class Gyro(AdiDevice):
    """Legacy 3-wire yaw-rate gyro. Calibrates on construction (keep still ~1.3 s).

    Args:
        port: "A".."H" or 1-8.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Notes:
        Reading heading() or calling reset() while it is still calibrating raises
        RuntimeError("gyro is calibrating"). Heading is relative to the last reset().
        For the Brain's smart Inertial Sensor use Imu instead.

    Example::

        g = vex.Gyro("H")
        # keep still ~1.3 s, then:
        print(g.heading())

    See: https://api.vex.com/v5/home/python/3-wire/gyro.html
    """
    def __init__(self, port: AdiPort, *, expander: Optional[int] = None) -> None: ...
    def heading(self) -> float:
        """Heading in degrees, 0..360; zero is the last reset().

        Raises:
            RuntimeError: still calibrating.
        """
    def reset(self) -> None:
        """Make the current heading zero (a software offset).

        Raises:
            RuntimeError: still calibrating.
        """

class Encoder(AdiDevice):
    """V5 3-wire Optical Shaft Encoder on two adjacent ports (top on an odd port: A/B, C/D, E/F, G/H).

    Args:
        top: Port of the "top" cable (the one nearest the mounting hole), an odd port.
        bottom: Port of the "bottom" cable, the next port up.
        reversed: Negate the counting direction (done in software).
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Notes:
        90 slots, counted in quadrature as 360 counts per revolution, so counts are degrees.
        Relative: it starts at zero at power-up and the count is lost when the Brain turns off.
        Reliable up to about 1100 rpm. With top on the lower port, clockwise counts positive.

    Raises:
        ValueError: ports not an odd/next-even pair.

    Example::

        enc = vex.Encoder("A", "B")
        enc.reset_position()
        print(enc.position())

    See: https://kb.vex.com/hc/en-us/articles/360039512851-Using-the-V5-3-Wire-Optical-Shaft-Encoder
    """
    def __init__(self, top: AdiPort, bottom: AdiPort, *, reversed: bool = False,
                 expander: Optional[int] = None) -> None: ...
    def position(self) -> float:
        """Rotation in degrees (360 counts per revolution), signed and unbounded."""
    def set_position(self, degrees: float) -> None:
        """Make the current position read ``degrees`` (rounded to whole counts)."""
    def reset_position(self) -> None:
        """Make the current position read 0."""

class RangeFinder(AdiDevice):
    """V5 3-wire Ultrasonic Range Finder: output (OUTPUT wire) on an odd port, input on the next one.

    Args:
        output: Port of the OUTPUT cable (black/red/orange), an odd port: A, C, E or G.
        input: Port of the INPUT cable (black/red/yellow), the next port up.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Notes:
        Usable range is about 3-300 cm. It works best on flat, hard surfaces facing the sensor;
        round, soft or angled objects give erratic readings.

    Raises:
        ValueError: ports not an odd/next-even pair.

    Example::

        rf = vex.RangeFinder("A", "B")
        cm = rf.distance()
        if cm is not None and cm < 30:
            ...

    See: https://kb.vex.com/hc/en-us/articles/360038608771-UltraSonic-Range-Finder-Sensors-for-VEX
    """
    def __init__(self, output: AdiPort, input: AdiPort, *, expander: Optional[int] = None) -> None: ...
    def distance(self) -> Optional[int]:
        """Distance in cm (whole centimetres), or None when nothing is in range."""

class AdiMotor(AdiDevice):
    """Legacy motor (e.g. 393) through a motor controller 29, or a 2-wire port's PWM.

    Args:
        port: "A".."H" or 1-8.
        slew: Enable VEXos's slew-rate limiter (smooths sudden changes of power).
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Example::

        m = vex.AdiMotor("A")
        m.output(0.5)       # half power forward
        m.stop()

    See: https://api.vex.com/v5/home/python/Motion/motor_393.html
    """
    def __init__(self, port: AdiPort, *, slew: bool = False, expander: Optional[int] = None) -> None: ...
    @overload
    def output(self) -> float:
        """Get, or set when given, the drive level as a fraction of full power.

        Args:
            value: -1..1 (clamped); negative is reverse. Sent to the port as -127..127.

        Returns:
            The level read back from the port, -1..1, when called without an argument, else None.
        """
    @overload
    def output(self, value: float) -> None: ...
    def stop(self) -> None:
        """Stop the motor (output 0)."""

class Servo(AdiDevice):
    """Legacy 3-wire servo.

    Args:
        port: "A".."H" or 1-8.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Example::

        s = vex.Servo("B")
        s.angle(-30)

    See: https://api.vex.com/v5/home/python/Motion/servo_motor.html
    """
    def __init__(self, port: AdiPort, *, expander: Optional[int] = None) -> None: ...
    @overload
    def angle(self) -> float:
        """Get the commanded angle, or set -50..50 degrees when given.

        Args:
            degrees: Target, -50..50 (clamped), 0 is centre.

        Returns:
            The last commanded angle (0 until one is set; the servo cannot be read back) when
            called without an argument, else None.
        """
    @overload
    def angle(self, degrees: float) -> None: ...

class Pwm(AdiDevice):
    """Raw PWM output for legacy motor controllers or servos.

    Args:
        port: "A".."H" or 1-8.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Example::

        p = vex.Pwm("C")
        p.output(128)       # neutral
    """
    def __init__(self, port: AdiPort, *, expander: Optional[int] = None) -> None: ...
    @overload
    def output(self) -> int:
        """Get the last value set, or set the raw PWM value (0..255, 128 = neutral) when given.

        Args:
            value: 0..255 (clamped).

        Returns:
            The last value set (0 until one is set) when called without an argument, else None.
        """
    @overload
    def output(self, value: int) -> None: ...

class AddressableLed(AdiDevice):
    """WS2812-style addressable LED strip on a 3-wire port (up to 64 LEDs).

    Args:
        port: "A".."H" or 1-8.
        length: Number of LEDs, 1-64.
        expander: Smart port of a 3-wire expander, or None for the Brain.

    Raises:
        ValueError: ``length`` outside 1-64.

    Example::

        strip = vex.AddressableLed("D", 30)
        strip.fill(0x000000)
        strip.set([0xFF0000, 0x00FF00, 0x0000FF], offset=5)

    See: https://api.vex.com/v5/home/python/3-wire/addressable_led.html
    """
    def __init__(self, port: AdiPort, length: int, *, expander: Optional[int] = None) -> None: ...
    def set(self, colors: Sequence[int], offset: int = 0) -> None:
        """Set LEDs from ``offset`` to 0xRRGGBB values.

        Args:
            colors: One 0xRRGGBB value per LED, starting at index ``offset``.
            offset: Index of the first LED to set (0-based).

        Raises:
            ValueError: the colors do not fit in the strip.
        """
    def fill(self, color: int) -> None:
        """Set every LED to ``color`` (0xRRGGBB); fill(0) turns the strip off."""
