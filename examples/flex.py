import time

from vex import *

left = Motor(Ports.PORT1)
right = Motor(Ports.PORT9, True)
controller = Controller()

IGNORE_THRESHOLD = 5 # ignore joystick movements this % from center

while True:
    lr = controller.axis1.position() # joystick 2 left/right (-100 to 100)
    fb = controller.axis3.position() # joystick 1 forward/backward (100 to -100)

    if abs(fb) < IGNORE_THRESHOLD:
        if abs(lr) > IGNORE_THRESHOLD:
            left.spin(FORWARD, lr)
            right.spin(FORWARD, -lr)
        else:
            left.stop()
            right.stop()
    else:
        left.spin(FORWARD, fb + lr)
        right.spin(FORWARD, fb - lr)

    # sleep a little in between updating motors
    time.sleep_ms(20)
