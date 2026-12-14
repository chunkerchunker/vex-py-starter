# Tank drive: the left stick drives the left side, the right stick the right side.
# Ports and reversal match ../robot.json (the simulator's robot); change both for your robot.
#
#   mpremote connect /dev/cu.usbmodemXXXX run examples/tank_drive.py
#   or in VS Code: VEX: Simulate Current File (W/S and I/K are the sticks)
import time

import vex

left = [vex.Motor(1), vex.Motor(2)]
right = [vex.Motor(9, reversed=True), vex.Motor(10, reversed=True)]
imu = vex.Imu(5)
controller = vex.Controller()

vex.screen_clear()
while True:
    a = controller.axes()
    for m in left:
        m.velocity(a.left_y * 200 // 127)  # -127..127 -> -200..200 rpm (GEARSET_18)
    for m in right:
        m.velocity(a.right_y * 200 // 127)
    vex.screen_print(0, "heading %6.1f" % imu.heading())
    vex.screen_print(1, "left %7.0f deg" % left[0].position())
    time.sleep_ms(20)
