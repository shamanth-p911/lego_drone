import cv2
import time
import datetime # Imported to generate unique timestamps

def take_usb_photo():
    # Initialize the camera. '0' refers to the first USB video device found.
    print("Waking up USB camera...")
    cap = cv2.VideoCapture(0)

    # Verify the camera actually connected
    if not cap.isOpened():
        print("Error: Could not connect to the USB camera.")
        return

    # Allow the camera sensor to warm up and adjust its auto-exposure
    time.sleep(2)

    # Capture a single frame
    print("Snapping photo...")
    ret, frame = cap.read()

    if ret:
        # Generate a unique timestamp (e.g., "20260529_151714")
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Inject the timestamp into the filename
        filename = f"action_shot_{timestamp}.jpg"
        
        # Save the image data to a file
        cv2.imwrite(filename, frame)
        print(f"Success! Saved as {filename}")
    else:
        print("Error: Camera connected, but could not capture an image.")

    # CRITICAL: Release the camera when done.
    cap.release()

if __name__ == "__main__":
    take_usb_photo()
