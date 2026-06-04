import cflib.crtp
import time

def scan_radio_environment():
    print("Initializing Crazyradio drivers...")
    cflib.crtp.init_drivers()
    
    print("\nSweeping all 125 channels at 250K, 1M, and 2M speeds...")
    print("Please wait, this takes about 5 to 10 seconds...")
    
    # This function does the heavy lifting of checking every combination
    found_devices = cflib.crtp.scan_interfaces()
    
    print("\n" + "="*40)
    print("             SCAN RESULTS")
    print("="*40)
    
    if len(found_devices) == 0:
        print("\n❌ NO DEVICES FOUND.")
        print("\nTroubleshooting Checklist:")
        print("1. Is the Bolt 1.1 powered on (battery plugged in)?")
        print("2. Is the drone at least 5 feet (1.5m) away from the radio?")
        print("3. Are both antennas securely attached?")
    else:
        for device in found_devices:
            uri = device[0]
            info = device[1]
            print(f"\n✅ MATCH FOUND!")
            print(f"-> URI: {uri}")
            print(f"-> Info: {info}")
            print(f"\nACTION REQUIRED: Copy '{uri}' and paste it into your master_spin.py script!")

if __name__ == '__main__':
    scan_radio_environment()
