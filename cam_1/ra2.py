import cv2
import time
import os
import paho.mqtt.client as mqtt


def take_usb_photo():
    print("Waking up USB camera...")

    # Open the first USB camera
    cap = cv2.VideoCapture(0)

    # Verify camera connection
    if not cap.isOpened():
        print("Error: Could not connect to the USB camera.")
        return

    # Allow camera to adjust exposure
    time.sleep(2)

    print("Snapping photo...")

    # Capture a frame
    ret, frame = cap.read()

    if ret:
        # Create captures directory if it doesn't exist
        os.makedirs("captures", exist_ok=True)

        # Generate unique timestamped filename
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"captures/image_{timestamp}.jpg"

        # Save image
        cv2.imwrite(filename, frame)

        print(f"Success! Saved as {filename}")

    else:
        print("Error: Could not capture image.")

    # Release camera
    cap.release()


def on_message(client, userdata, msg):
    message = msg.payload.decode()

    print(f"Received: {message}")

    if message == "capture":
        print("Capture command received.")
        take_usb_photo()


# Create MQTT client
client = mqtt.Client()

# Register callback
client.on_message = on_message

# Connect to local MQTT broker
client.connect("localhost", 1883, 60)

# Subscribe to topic
client.subscribe("drone/camera")

print("Waiting for messages...")

# Keep listening forever
client.loop_forever()
