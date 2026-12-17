# Public copy: documentation-only IP address; replace with actual device IP before use.

import socket
import time
import math
import cv2
import subprocess
import RPi.GPIO as GPIO
from picamera2 import Picamera2

# Raspberry Pi #2 GPIO settings
PAN_PIN = 18
TILT_PIN = 17

# Network settings
PI1_IP = "192.0.2.1"
UDP_PORT = 5005

# Shutdown settings
TEST_MODE = False
SHUTDOWN_DELAY = 3.0

# Servo settings
CENTER = 90.0
MIN_ANGLE = 60.0
MAX_ANGLE = 120.0
SERVO_RANGE = 30.0
PWM_HOLD = 0.5

# Communication settings
SIGNAL_TIMEOUT = 1.0
READY_ACK_INTERVAL = 0.5

GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)

GPIO.setup(PAN_PIN, GPIO.OUT)
GPIO.setup(TILT_PIN, GPIO.OUT)

pan_pwm = GPIO.PWM(PAN_PIN, 50)
tilt_pwm = GPIO.PWM(TILT_PIN, 50)

pan_pwm.start(0)
tilt_pwm.start(0)

sock = socket.socket(
    socket.AF_INET,
    socket.SOCK_DGRAM
)

sock.bind(("0.0.0.0", UDP_PORT))
sock.setblocking(False)

camera = None

pan_angle = CENTER
tilt_angle = CENTER

last_pan_move = 0.0
last_tilt_move = 0.0
last_signal = 0.0
last_ready_ack = 0.0

pan_active = False
tilt_active = False

controller_address = None

shutdown_requested = False
shutdown_address = None


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def set_angle(pwm, angle):
    """Set servo position using PWM."""
    duty = 2.5 + angle / 18.0
    pwm.ChangeDutyCycle(duty)


try:
    # Initialize camera
    camera = Picamera2()

    config = camera.create_preview_configuration(
        main={
            "size": (640, 480),
            "format": "RGB888"
        }
    )

    camera.configure(config)
    camera.start()

    time.sleep(1.0)

    # Move servos to center
    set_angle(pan_pwm, CENTER)
    set_angle(tilt_pwm, CENTER)

    now = time.monotonic()

    last_pan_move = now
    last_tilt_move = now

    pan_active = True
    tilt_active = True

    print("=== Wireless Pan-Tilt Camera ===")
    print("Camera started.")
    print("Waiting for Sense HAT controller...")
    print("READY_ACK enabled.")
    print("Press Q or ESC to quit.")
    print("Shutdown test mode:", TEST_MODE)

    cv2.namedWindow(
        "Wireless Pan-Tilt Camera",
        cv2.WINDOW_NORMAL
    )

    while True:
        now = time.monotonic()

        latest = None
        latest_address = None

        # Read newest UDP control packet
        while True:
            try:
                data, address = sock.recvfrom(1024)

                # Accept packets only from Pi #1
                if address[0] != PI1_IP:
                    continue

                # Check shutdown command
                if data.strip() == b"SHUTDOWN":
                    shutdown_requested = True
                    shutdown_address = address

                    print("\nShutdown request received.")
                    break

                latest = data
                latest_address = address

            except BlockingIOError:
                break

        # Exit main loop for safe shutdown
        if shutdown_requested:
            break

        if latest is not None:
            try:
                values = latest.decode("utf-8").strip().split(",")

                if len(values) != 2:
                    raise ValueError("Invalid packet")

                pan = float(values[0])
                tilt = float(values[1])

                if not (
                    math.isfinite(pan) and
                    math.isfinite(tilt)
                ):
                    raise ValueError("Invalid control values")

                if not (
                    -1.0 <= pan <= 1.0 and
                    -1.0 <= tilt <= 1.0
                ):
                    raise ValueError("Out of range")

                # Positive PAN: camera left
                # Positive TILT: camera down
                target_pan = CENTER + SERVO_RANGE * pan
                target_tilt = CENTER + SERVO_RANGE * tilt

                target_pan = clamp(
                    target_pan,
                    MIN_ANGLE,
                    MAX_ANGLE
                )

                target_tilt = clamp(
                    target_tilt,
                    MIN_ANGLE,
                    MAX_ANGLE
                )

                if abs(target_pan - pan_angle) >= 1.0:
                    pan_angle = target_pan

                    set_angle(
                        pan_pwm,
                        pan_angle
                    )

                    last_pan_move = now
                    pan_active = True

                if abs(target_tilt - tilt_angle) >= 1.0:
                    tilt_angle = target_tilt

                    set_angle(
                        tilt_pwm,
                        tilt_angle
                    )

                    last_tilt_move = now
                    tilt_active = True

                # Save valid controller address
                if controller_address != latest_address:
                    last_ready_ack = 0.0

                controller_address = latest_address
                last_signal = time.monotonic()

            except (ValueError, UnicodeDecodeError):
                pass

        # Disable PWM after movement
        now = time.monotonic()

        if (
            pan_active and
            now - last_pan_move >= PWM_HOLD
        ):
            pan_pwm.ChangeDutyCycle(0)
            pan_active = False

        if (
            tilt_active and
            now - last_tilt_move >= PWM_HOLD
        ):
            tilt_pwm.ChangeDutyCycle(0)
            tilt_active = False

        # Capture camera frame
        frame = camera.capture_array()

        if frame is None or frame.size == 0:
            raise RuntimeError("Invalid camera frame.")

        # Display current servo positions
        cv2.putText(
            frame,
            f"PAN: {pan_angle:.1f}  TILT: {tilt_angle:.1f}",
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        # Display communication status
        now = time.monotonic()

        connected = (
            last_signal > 0 and
            now - last_signal < SIGNAL_TIMEOUT
        )

        status = (
            "Controller: CONNECTED"
            if connected else
            "Controller: WAITING"
        )

        cv2.putText(
            frame,
            status,
            (15, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.imshow(
            "Wireless Pan-Tilt Camera",
            frame
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q") or key == 27:
            break

        # Send READY_ACK after successful frame processing
        now = time.monotonic()

        if (
            controller_address is not None and
            last_signal > 0 and
            now - last_signal < SIGNAL_TIMEOUT and
            now - last_ready_ack >= READY_ACK_INTERVAL
        ):
            try:
                sock.sendto(
                    b"READY_ACK",
                    controller_address
                )

                last_ready_ack = now

            except OSError as error:
                print("READY_ACK send error:", error)

except KeyboardInterrupt:
    print("\nProgram stopped.")

finally:
    try:
        # Stop servos and release GPIO
        pan_pwm.stop()
        tilt_pwm.stop()
        GPIO.cleanup()

        # Stop camera
        if camera is not None:
            camera.stop()
            camera.close()

        cv2.destroyAllWindows()

        print("Camera and GPIO cleanup completed.")

        # Process shutdown request
        if shutdown_requested:

            if TEST_MODE:
                print("TEST MODE: Shutdown simulated.")
                response = b"TEST_ACK"

            else:
                response = b"SHUTDOWN_ACK"

            # Send response multiple times
            for _ in range(5):
                try:
                    sock.sendto(
                        response,
                        shutdown_address
                    )
                except OSError as error:
                    print("Shutdown ACK error:", error)

                time.sleep(0.1)

            print("Shutdown response transmission completed.")

            # Shut down after 3 seconds
            if not TEST_MODE:
                print("Shutting down in 3 seconds.")
                time.sleep(SHUTDOWN_DELAY)

                result = subprocess.run(
                    [
                        "sudo",
                        "-n",
                        "/usr/sbin/shutdown",
                        "-h",
                        "now"
                    ],
                    capture_output=True,
                    text=True
                )

                if result.returncode != 0:
                    print("Shutdown command failed.")
                    print(result.stderr)

    finally:
        sock.close()
