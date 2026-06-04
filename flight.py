import logging
import threading
import time
from flask import Flask, jsonify
from flask_cors import CORS

import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie

# --- CONFIGURATION ---
URI = 'radio://0/80/2M/E7E7E7E7E7'
logging.basicConfig(level=logging.ERROR)

# --- GLOBAL STATE CACHE ---
telemetry_data = {
    "roll": 0.0,
    "pitch": 0.0,
    "yaw": 0.0,
    "accelZ": 1.0,
    "connected": False
}

motor_power_target = 0
cf_handle = None
scf_handle = None
connection_trigger = threading.Event()
last_packet_time = 0  # Global heartbeat tracker for hardware power validation

# --- HTTP API REST ENDPOINT ---
app = Flask(__name__)
CORS(app)

@app.route('/api/telemetry', methods=['GET'])
def get_telemetry():
    return jsonify(telemetry_data)

@app.route('/api/connect', methods=['POST'])
def connect_hardware():
    global telemetry_data, cf_handle
    
    if telemetry_data["connected"] and cf_handle is not None and cf_handle.is_connected:
        return jsonify({"status": "already_connected"})
    
    telemetry_data["connected"] = False
    
    print("[API] Connection request received. Triggering Radio Engine...")
    connection_trigger.set() 
    
    timeout = 4.0
    start_time = time.time()
    while time.time() - start_time < timeout:
        if telemetry_data["connected"]:
            return jsonify({"status": "success", "message": "Connected to Crazyflie"})
        time.sleep(0.1)
        
    return jsonify({"status": "failed", "message": "Connection timed out"}), 500

@app.route('/api/disconnect', methods=['POST'])
def disconnect_hardware():
    global cf_handle, telemetry_data
    print("[API] Explicit disconnect request received from UI.")
    
    telemetry_data["connected"] = False 
    
    if cf_handle is not None:
        try:
            cf_handle.close_link() 
        except Exception as e:
            print(f"[Radio Engine] Error safely closing link: {e}")
            
    return jsonify({"status": "success", "message": "Radio link closed and reset"})

@app.route('/api/motors/arm', methods=['POST'])
def arm_motors():
    global motor_power_target, telemetry_data
    
    if not telemetry_data["connected"]:
        print("[API] Arm request REJECTED. Hardware link is inactive.")
        return jsonify({"status": "error", "message": "Hardware offline"}), 400
        
    motor_power_target = 30000
    print(f"[API] Arm request received. Target thrust: {motor_power_target}")
    return jsonify({"status": "arming", "thrust": motor_power_target})

@app.route('/api/motors/disarm', methods=['POST'])
def disarm_motors():
    global motor_power_target
    motor_power_target = 0
    print("[API] Disarm request received. Killing motors.")
    return jsonify({"status": "disarmed", "thrust": motor_power_target})

# --- CRAZYFLIE HARDWARE INTERACTION LOOP ---
def log_data_callback(timestamp, data, logconf):
    global telemetry_data, last_packet_time
    last_packet_time = time.time()  # Feed the watchdog every time a real hardware packet lands
    
    telemetry_data["roll"] = data['stateEstimate.roll']
    telemetry_data["pitch"] = data['stateEstimate.pitch']
    telemetry_data["yaw"] = data['stateEstimate.yaw']
    
    if 'extrx.accelz' in data:
        telemetry_data["accelZ"] = data['extrx.accelz']
    else:
        telemetry_data["accelZ"] = 1.0

def crazyflie_worker():
    global motor_power_target, telemetry_data, cf_handle, scf_handle, last_packet_time
    
    cflib.crtp.init_drivers()
    
    while True:
        print("[Radio Engine] Idle. Waiting for UI 'Connect Now' trigger...")
        connection_trigger.wait() 
        connection_trigger.clear()
        
        if telemetry_data["connected"]:
            continue
            
        print(f"[Radio Engine] Spawning connection to path: {URI}...")
        try:
            cf_handle = Crazyflie(rw_cache='./cache')
            with SyncCrazyflie(URI, cf=cf_handle) as scf:
                scf_handle = scf
                print("[Radio Engine] Connected! Initiating high-fidelity log channels...")
                
                # Seed heartbeat baseline timestamp directly upon successful link entry
                last_packet_time = time.time()
                telemetry_data["connected"] = True
                
                log_config = LogConfig(name='StateEstimate', period_in_ms=20)
                log_config.add_variable('stateEstimate.roll', 'float')
                log_config.add_variable('stateEstimate.pitch', 'float')
                log_config.add_variable('stateEstimate.yaw', 'float')
                
                log_config.data_received_cb.add_callback(log_data_callback)
                scf.cf.log.add_config(log_config)
                log_config.start()
                
                current_motor_power = 0
                
                while cf_handle.is_connected and telemetry_data["connected"]:
                    # CRITICAL FIX: Heartbeat Watchdog verification loop
                    # If log_data_callback stops firing for over 1.0 second, the FC has lost power.
                    if time.time() - last_packet_time > 1.0:
                        print("[Hardware Watchdog] Telemetry stream frozen! Flight Controller unpowered.")
                        telemetry_data["connected"] = False
                        break  # Break loop to force safe clean closure in finally block
                    
                    if current_motor_power != motor_power_target:
                        if motor_power_target > 0:
                            print("[Hardware] Initiating ESC Zero-Throttle Arming Sequence...")
                            cf_handle.param.set_value("motorPowerSet.enable", "1")
                            cf_handle.param.set_value("motorPowerSet.m1", "0")
                            cf_handle.param.set_value("motorPowerSet.m2", "0")
                            cf_handle.param.set_value("motorPowerSet.m3", "0")
                            cf_handle.param.set_value("motorPowerSet.m4", "0")
                            
                            time.sleep(2)
                            
                            power_str = str(motor_power_target)
                            print(f"[Hardware] ESCs Armed. Spooling all motors to {power_str}")
                            cf_handle.param.set_value("motorPowerSet.m1", power_str)
                            cf_handle.param.set_value("motorPowerSet.m2", power_str)
                            cf_handle.param.set_value("motorPowerSet.m3", power_str)
                            cf_handle.param.set_value("motorPowerSet.m4", power_str)
                        else:
                            print("[Hardware] Shutting down motors...")
                            cf_handle.param.set_value("motorPowerSet.m1", "0")
                            cf_handle.param.set_value("motorPowerSet.m2", "0")
                            cf_handle.param.set_value("motorPowerSet.m3", "0")
                            cf_handle.param.set_value("motorPowerSet.m4", "0")
                            time.sleep(0.5)
                            cf_handle.param.set_value("motorPowerSet.enable", "0")
                            print("[Hardware] Direct overrides disabled.")
                            
                        current_motor_power = motor_power_target
                    
                    cf_handle.commander.send_setpoint(0, 0, 0, 0)
                    time.sleep(0.1)
                    
        except Exception as e:
            print(f"[Radio Engine Exception] Driver error: {e}.")
        finally:
            telemetry_data["connected"] = False
            motor_power_target = 0
            print("[Radio Engine] Disconnected from hardware link. Returning to sleep states.")

if __name__ == '__main__':
    hardware_thread = threading.Thread(target=crazyflie_worker, daemon=True)
    hardware_thread.start()
    
    print("[Web Gateway] Exposing streaming server on http://0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
