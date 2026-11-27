#!/usr/bin/env python3
"""Estado avanzado del dispositivo usando adbutils (portable)."""
import re
import sys

import adbutils


def main():
    client = adbutils.AdbClient()
    devices = client.device_list()
    if not devices:
        print("No hay dispositivos conectados (adbutils)")
        return 0

    for device in devices:
        print("Serial:", device.serial)
        for label, prop in (
            ("Modelo", "ro.product.model"),
            ("Fabricante", "ro.product.manufacturer"),
            ("Android", "ro.build.version.release"),
            ("SDK", "ro.build.version.sdk"),
        ):
            print(label + ":", str(device.shell(["getprop", prop])).strip())

        battery = str(device.shell(["dumpsys", "battery"]))
        level = re.search(r"level:\s*(\d+)", battery)
        temp = re.search(r"temperature:\s*(\d+)", battery)
        print("Batería:", (level.group(1) + " %") if level else "?")
        if temp:
            print("Temp. batería: {:.1f} °C".format(int(temp.group(1)) / 10))

        packages = str(device.shell(["pm", "list", "packages", "-3"]))
        print("Apps del usuario:", packages.count("package:"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
