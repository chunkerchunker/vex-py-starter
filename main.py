# Hello world for the VEX V5 Brain (vex-py MicroPython firmware).
#
#   mpremote connect /dev/cu.usbmodemXXXX run main.py
import vex

print("Hello, world!")

vex.screen_clear()
vex.screen_print(0, "Hello, world!")
vex.screen_print(1, "Battery: {:.0f}%".format(vex.battery().capacity))
