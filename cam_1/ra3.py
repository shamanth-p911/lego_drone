
import paho.mqtt.client as mqtt
import time

client = mqtt.Client()

client.connect("localhost", 1883, 60)

for i in range (4):
	client.publish("drone/camera", "capture")
	time.sleep(5)

print("Message sent")
