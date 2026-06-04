import time
import json
import asyncio
import websockets
import threading

import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie

# ------------------------------------------------------------------------------
# URI Configuration: Change this to match your environment
# Simulation: 'udp://127.0.0.1:19850'
# Real Hardware (Radio): 'radio://0/80/2M/E7E7E7E7E7'
# ------------------------------------------------------------------------------
URI = 'radio://0/80/2M/E7E7E7E7E7' 

# Global state dictionary to share data between threads securely
drone_state = {
    "roll": 0.0,
    "pitch": 0.0,
    "yaw": 0.0
}

def log_callback(timestamp, data, logconf):
    """Callback triggered by cflib when new telemetry arrives."""
    drone_state["roll"] = data['stateEstimate.roll']
    drone_state["pitch"] = data['stateEstimate.pitch']
    drone_state["yaw"] = data['stateEstimate.yaw']

async def broadcast_telemetry(websocket):
    """
    Handles active frontend UI connections. 
    Note: Modern websockets handlers accept exactly ONE argument (websocket).
    """
    print("🚀 UI Client connected to telemetry stream.")
    try:
        while True:
            # Send data packet down to the browser at 10Hz (every 100ms)
            await websocket.send(json.dumps(drone_state))
            await asyncio.sleep(0.1) 
    except websockets.exceptions.ConnectionClosed:
        print("🔌 UI Client disconnected.")

def run_fc_thread():
    """Synchronous background thread managing the hardware link connection."""
    cflib.crtp.init_drivers()
    print(f"Connecting to Flight Controller via {URI}...")
    
    try:
        with SyncCrazyflie(URI, cf=Crazyflie(rw_cache='./cache')) as scf:
            print(" Connected to Flight Controller successfully!")
            cf = scf.cf
            
            # Setup logging block identical to your configuration
            lg = LogConfig(name="Attitude", period_in_ms=100)
            lg.add_variable("stateEstimate.roll", "float")
            lg.add_variable("stateEstimate.pitch", "float")
            lg.add_variable("stateEstimate.yaw", "float")

            cf.log.add_config(lg)
            lg.data_received_cb.add_callback(log_callback)
            lg.start()

            # Keep background thread alive while logging callbacks handle data
            while True:
                time.sleep(1)
                
    except Exception as e:
        print(f"\n❌ [Flight Controller Link Error]: {e}")
        print("Check hardware connections or update your URI scheme.\n")

async def main():
    """
    Main asynchronous entrypoint. 
    Guarantees an event loop is running before initializing the server.
    """
    print("Initializing WebSocket Server framework...")
    
    # Using an async context manager ensures clean startup and teardown
    async with websockets.serve(broadcast_telemetry, "localhost", 8765):
        print("📡 WebSocket Server listening on: ws://localhost:8765")
        await asyncio.Future()  # Keeps the async server context alive indefinitely

if __name__ == '__main__':
    # 1. Start the hardware handler thread as a daemon
    fc_thread = threading.Thread(target=run_fc_thread, daemon=True)
    fc_thread.start()

    # 2. Cleanly run the asynchronous engine
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopping telemetry pipeline gracefully.")
