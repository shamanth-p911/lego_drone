import time
import cflib.crtp

from cflib.crazyflie import Crazyflie
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie

URI = "radio://0/80/2M/E7E7E7E7E7"

cflib.crtp.init_drivers()

with SyncCrazyflie(URI, cf=Crazyflie()) as scf:
    cf = scf.cf

    print("Enabling motor test mode...")
    cf.param.set_value("motorPowerSet.enable", "1")

    print("\nTesting m4")

    # Ensure all motors are off
    cf.param.set_value("motorPowerSet.m1", "0")
    cf.param.set_value("motorPowerSet.m2", "0")
    cf.param.set_value("motorPowerSet.m3", "0")
    cf.param.set_value("motorPowerSet.m4", "0")

    time.sleep(2)

    # Turn on only motor 4
    cf.param.set_value("motorPowerSet.m4", "30000")

    print("m4 ON")
    time.sleep(5)

    cf.param.set_value("motorPowerSet.m4", "0")

    print("m4 OFF")
    time.sleep(2)

    print("\nDisabling motor test mode...")
    cf.param.set_value("motorPowerSet.enable", "0")

print("Done")
