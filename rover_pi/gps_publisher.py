import serial
import rclpy

from rclpy.node import Node
from std_msgs.msg import String, Float32

#GPS Configuration
PORT = '/dev/ttyUSB0'  # Replace with your GPS device port
BAUD_RATE = 57600 # specified for Columbus P-7 Pro GPS Receiver

# Convert NMEA latitude/longitude to decimal degrees
def nmea_to_decimal(value, hemisphere):
    degrees = int(float(value) // 100)
    minutes = float(value) - degrees * 100
    decimal = degrees + minutes / 60

    if hemisphere in ("S", "W"):
        decimal = -decimal

    return decimal

# GPS Publisher Node Class
class GPS_Publisher(Node):
    def __init__(self):
        super().__init__('gps_publisher')

        self.position_publisher = self.create_publisher(String, "/rover/position", 10)
        self.speed_publisher = self.create_publisher(Float32, "/rover/speed", 10)

        self.get_logger().info("GPS Publisher Node has been started.")


def main():
    # Initialize ROS 2 and create the GPS Publisher node
    rclpy.init()
    node = GPS_Publisher()

    # Open the serial port for GPS data
    gps = serial.Serial(PORT, BAUD_RATE, timeout=1)
    node.get_logger().info(f"reading GPS data from {PORT}")

    # Read and publish GPS data
    try:
        while rclpy.ok():
            line = gps.readline().decode("ascii", errors="ignore").strip()

            if not line.startswith("$"):
                continue

            fields = line.split(",")

            #check for RMC sentence
            if not fields[0].endswith("RMC"):
                continue

            #check if GPS fix is valid
            if len(fields) < 9 or fields[2] != "A":
                continue

            # Extract latitude, longitude, and speed from the RMC sentence
            try:
                latitude = nmea_to_decimal(fields[3], fields[4])
                longitude = nmea_to_decimal(fields[5], fields[6])

                #convert knots to m/s
                speed = float(fields[7]) * 0.514444

            except (ValueError, IndexError):
                continue

            # publish position
            position = String()
            position.data = f"{latitude},{longitude}"
            node.position_publisher.publish(position)

            # publish speed
            speed_msg = Float32()
            speed_msg.data = speed
            node.speed_publisher.publish(speed_msg)

    except KeyboardInterrupt:
        pass

    finally:
        gps.close()
        node.get_logger().info("GPS Publisher Node has been stopped.")
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
