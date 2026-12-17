# Public copy: documentation-only IP address; replace with actual device IP before use.

from sense_hat import SenseHat
import socket
import time
import json
import os
import sys
import math
import subprocess

# Raspberry Pi #2 network settings
PI2_IP = "192.0.2.2"
UDP_PORT = 5005
WIFI_INTERFACE = "wlan0"

# Calibration file
CAL_FILE = os.path.expanduser("~/sense_calibration.json")

# Control settings
SEND_INTERVAL = 0.1
DEAD_ZONE = 0.12
SMOOTHING = 0.3

# Network check settings
WIFI_CHECK_INTERVAL = 1.0
READY_TIMEOUT = 2.0

# Shutdown settings
TEST_MODE = False
FLIP_THRESHOLD = -0.85
NORMAL_THRESHOLD = 0.5
FLIP_DURATION = 5.0
ACK_TIMEOUT = 10.0
RETRY_INTERVAL = 0.5

# LED colors
OFF = (0, 0, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
PURPLE = (128, 0, 255)
ORANGE = (255, 100, 0)

sense = SenseHat()
sense.low_light = True

sock = socket.socket(
    socket.AF_INET,
    socket.SOCK_DGRAM
)

sock.setblocking(False)

current_status = None


def show_status(status):
    """Display the current system status."""
    global current_status

    if status == current_status:
        return

    pixels = [OFF] * 64

    if status == "INIT":
        for i in [26, 28, 30]:
            pixels[i] = BLUE

    elif status == "WAIT":
        for i in [
            9, 10, 11, 12, 13, 14,
            16, 23,
            26, 27, 28, 29,
            35, 36,
            51, 52
        ]:
            pixels[i] = YELLOW

    elif status == "CAMERA_WAIT":
        for i in [
            10, 11, 12, 13,
            17, 18,
            25,
            33,
            41, 42,
            50, 51, 52, 53
        ]:
            pixels[i] = ORANGE

    elif status == "RUN":
        for i in [27, 28, 35, 36]:
            pixels[i] = GREEN

    elif status == "ERROR":
        for row in range(8):
            pixels[row * 8 + row] = RED
            pixels[row * 8 + (7 - row)] = RED

    elif status == "SHUTDOWN":
        for i in [
            3, 4,
            11, 12,
            17, 19, 20, 22,
            24, 27, 28, 31,
            32, 35, 36, 39,
            40, 47,
            49, 54,
            58, 59, 60, 61
        ]:
            pixels[i] = PURPLE

    sense.set_pixels(pixels)
    current_status = status

    print(f"\nSystem status: {status}")


def show_countdown(elapsed):
    """Display the shutdown countdown."""
    global current_status

    progress = min(
        8,
        int(elapsed / FLIP_DURATION * 8)
    )

    status = f"COUNTDOWN_{progress}"

    if status == current_status:
        return

    pixels = [OFF] * 64

    for row in range(8 - progress, 8):
        for col in range(8):
            pixels[row * 8 + col] = PURPLE

    sense.set_pixels(pixels)
    current_status = status


def wifi_connected():
    """Check Wi-Fi association and IPv4 address."""
    try:
        link = subprocess.run(
            ["iw", "dev", WIFI_INTERFACE, "link"],
            capture_output=True,
            text=True,
            timeout=2
        )

        if (
            link.returncode != 0 or
            "Connected to" not in link.stdout
        ):
            return False

        address = subprocess.run(
            [
                "ip", "-4", "-o", "addr",
                "show", "dev", WIFI_INTERFACE,
                "scope", "global"
            ],
            capture_output=True,
            text=True,
            timeout=2
        )

        return (
            address.returncode == 0 and
            bool(address.stdout.strip())
        )

    except (OSError, subprocess.SubprocessError):
        return False


def receive_ready_ack(last_ack):
    """Read camera readiness acknowledgments."""
    while True:
        try:
            data, address = sock.recvfrom(1024)

            if address != (PI2_IP, UDP_PORT):
                continue

            if data.strip() == b"READY_ACK":
                last_ack = time.monotonic()

        except BlockingIOError:
            break

        except OSError:
            break

    return last_ack


def clear_packets():
    """Discard old UDP packets."""
    while True:
        try:
            sock.recvfrom(1024)

        except BlockingIOError:
            break

        except OSError:
            break


def read_xy():
    """Read accelerometer X and Y values."""
    data = sense.get_accelerometer_raw()
    return [data["x"], data["y"]]


def measure(message):
    """Measure the average accelerometer values."""
    input(
        "\n" + message +
        "\nHold this position and press Enter..."
    )

    samples = []

    for _ in range(30):
        samples.append(read_xy())
        time.sleep(0.03)

    return [
        sum(sample[i] for sample in samples) / len(samples)
        for i in range(2)
    ]


def calibrate():
    print("=== Sense HAT Calibration ===")
    print("LAN port: RIGHT")
    print("Monitor side: FORWARD")
    print("Tilt approximately 20-30 degrees.")

    center = measure("1. Keep the Raspberry Pi flat")
    left = measure("2. Tilt the LEFT edge DOWN")
    right = measure("3. Tilt the RIGHT edge DOWN")
    front_down = measure("4. Tilt the MONITOR side DOWN")
    front_up = measure("5. Tilt the MONITOR side UP")

    # Build calibration vectors
    lr = [
        (left[i] - right[i]) / 2
        for i in range(2)
    ]

    fb = [
        (front_down[i] - front_up[i]) / 2
        for i in range(2)
    ]

    determinant = (
        lr[0] * fb[1] -
        lr[1] * fb[0]
    )

    if abs(determinant) < 0.01:
        raise ValueError(
            "Calibration failed. Please try again."
        )

    calibration = {
        "center": center,
        "lr": lr,
        "fb": fb
    }

    with open(CAL_FILE, "w") as file:
        json.dump(calibration, file)

    print("\nCalibration completed.")
    print("Saved to:", CAL_FILE)

    return calibration


def get_control(cal, x, y):
    """Convert accelerometer data to PAN/TILT controls."""
    dx = x - cal["center"][0]
    dy = y - cal["center"][1]

    lx, ly = cal["lr"]
    fx, fy = cal["fb"]

    determinant = lx * fy - ly * fx

    if abs(determinant) < 0.01:
        raise ValueError("Invalid calibration data.")

    # Positive PAN: left edge down
    # Positive TILT: monitor side down
    pan = (dx * fy - dy * fx) / determinant
    tilt = (lx * dy - ly * dx) / determinant

    pan = max(-1.0, min(1.0, pan))
    tilt = max(-1.0, min(1.0, tilt))

    return pan, tilt


def request_shutdown():
    """Send shutdown command and wait for acknowledgment."""
    show_status("SHUTDOWN")

    print("\nSending shutdown request...")

    # Clear old response packets
    clear_packets()

    deadline = time.monotonic() + ACK_TIMEOUT
    next_send = 0.0

    while time.monotonic() < deadline:
        now = time.monotonic()

        # Retry shutdown request
        if now >= next_send:
            try:
                sock.sendto(
                    b"SHUTDOWN",
                    (PI2_IP, UDP_PORT)
                )
            except OSError as error:
                print("Send error:", error)

            next_send = now + RETRY_INTERVAL

        try:
            data, address = sock.recvfrom(1024)

            if address != (PI2_IP, UDP_PORT):
                continue

            response = data.strip()

            # Ignore normal camera readiness messages
            if response == b"READY_ACK":
                continue

            if response == b"TEST_ACK":
                if TEST_MODE:
                    print("TEST_ACK received.")
                    print("TEST MODE: Shutdown simulated.")
                    return True

                print("Receiver is still in test mode.")
                return False

            if response == b"SHUTDOWN_ACK":
                if TEST_MODE:
                    print("Receiver is not in test mode.")
                    return False

                print("SHUTDOWN_ACK received.")

                result = subprocess.run(
                    [
                        "sudo", "-n",
                        "/usr/sbin/shutdown",
                        "-h", "now"
                    ],
                    capture_output=True,
                    text=True
                )

                if result.returncode == 0:
                    print("Local shutdown requested.")
                    return True

                print("Local shutdown failed.")
                print(result.stderr)
                return False

            if response == b"SHUTDOWN_ERROR":
                print("Remote shutdown failed.")
                return False

        except BlockingIOError:
            pass

        except OSError as error:
            print("Receive error:", error)

        time.sleep(0.05)

    print("Shutdown acknowledgment timeout.")
    return False


try:
    # Display initialization status
    show_status("INIT")
    time.sleep(2)

    # Load or create calibration data
    if "--calibrate" in sys.argv:
        calibration = calibrate()

    elif not os.path.exists(CAL_FILE):
        raise FileNotFoundError(
            "Calibration file not found. "
            "Run with --calibrate."
        )

    else:
        with open(CAL_FILE, "r") as file:
            calibration = json.load(file)

    print("\n=== Wireless Controller Started ===")
    print("Sending data to:", PI2_IP)
    print("READY_ACK enabled.")
    print("Shutdown test mode:", TEST_MODE)
    print("Flip the controller for 5 seconds to shut down.")
    print("Press Ctrl+C to stop.")

    smooth_pan = 0.0
    smooth_tilt = 0.0

    last_wifi_check = -WIFI_CHECK_INTERVAL
    last_ready_ack = 0.0

    connected = False

    flip_start = None
    shutdown_armed = False
    shutdown_failed = False

    while True:
        now = time.monotonic()

        # Check Wi-Fi periodically
        if now - last_wifi_check >= WIFI_CHECK_INTERVAL:
            connected = wifi_connected()
            last_wifi_check = time.monotonic()

        # Wait until Wi-Fi is connected
        if not connected:
            show_status("WAIT")

            smooth_pan = 0.0
            smooth_tilt = 0.0

            last_ready_ack = 0.0

            flip_start = None
            shutdown_armed = False

            clear_packets()

            time.sleep(SEND_INTERVAL)
            continue

        # Receive camera readiness acknowledgments
        last_ready_ack = receive_ready_ack(
            last_ready_ack
        )

        # Read accelerometer data
        data = sense.get_accelerometer_raw()

        x = data["x"]
        y = data["y"]
        z = data["z"]

        now = time.monotonic()

        # Require normal orientation before shutdown
        if z >= NORMAL_THRESHOLD:
            shutdown_armed = True
            shutdown_failed = False

        # Detect upside-down orientation
        if z <= FLIP_THRESHOLD:

            smooth_pan = 0.0
            smooth_tilt = 0.0

            if shutdown_failed:
                show_status("ERROR")
                time.sleep(SEND_INTERVAL)
                continue

            if not shutdown_armed:
                show_status("WAIT")
                time.sleep(SEND_INTERVAL)
                continue

            if flip_start is None:
                flip_start = now
                print("\nFlip detected.")

            elapsed = now - flip_start

            show_countdown(elapsed)

            print(
                f"Shutdown countdown: "
                f"{min(elapsed, FLIP_DURATION):.1f}"
                f"/{FLIP_DURATION:.1f}s",
                end="\r",
                flush=True
            )

            if elapsed >= FLIP_DURATION:

                success = request_shutdown()

                if success:
                    print("\nShutdown sequence completed.")
                    sense.clear()
                    break

                show_status("ERROR")

                shutdown_failed = True
                shutdown_armed = False
                flip_start = None
                last_ready_ack = 0.0

            time.sleep(SEND_INTERVAL)
            continue

        # Cancel shutdown when no longer upside down
        if flip_start is not None:
            print("\nShutdown canceled.")
            flip_start = None

        # Wait for normal orientation after an error
        if shutdown_failed:
            show_status("ERROR")
            time.sleep(SEND_INTERVAL)
            continue

        # Prevent control while inverted
        if z < 0.0:
            show_status("CAMERA_WAIT")
            time.sleep(SEND_INTERVAL)
            continue

        # Calculate PAN/TILT controls
        pan, tilt = get_control(
            calibration,
            x,
            y
        )

        # Ignore small movements
        if abs(pan) < DEAD_ZONE:
            pan = 0.0

        if abs(tilt) < DEAD_ZONE:
            tilt = 0.0

        # Smooth movement
        smooth_pan = (
            smooth_pan * (1 - SMOOTHING) +
            pan * SMOOTHING
        )

        smooth_tilt = (
            smooth_tilt * (1 - SMOOTHING) +
            tilt * SMOOTHING
        )

        message = (
            f"{smooth_pan:.3f},"
            f"{smooth_tilt:.3f}"
        )

        # Send control data
        try:
            sock.sendto(
                message.encode("utf-8"),
                (PI2_IP, UDP_PORT)
            )

        except OSError:
            connected = False
            last_ready_ack = 0.0

            show_status("WAIT")

            time.sleep(SEND_INTERVAL)
            continue

        # Check camera readiness
        last_ready_ack = receive_ready_ack(
            last_ready_ack
        )

        now = time.monotonic()

        camera_ready = (
            last_ready_ack > 0 and
            now - last_ready_ack < READY_TIMEOUT
        )

        # Display camera readiness status
        if camera_ready:
            show_status("RUN")
            camera_status = "READY"

        else:
            show_status("CAMERA_WAIT")
            camera_status = "NOT READY"

        print(
            f"PAN: {smooth_pan:+.2f} | "
            f"TILT: {smooth_tilt:+.2f} | "
            f"CAMERA: {camera_status}    ",
            end="\r",
            flush=True
        )

        time.sleep(SEND_INTERVAL)

except KeyboardInterrupt:
    print("\nController stopped.")
    sense.clear()

except Exception as error:
    show_status("ERROR")
    print(f"\nError: {error}")
    time.sleep(5)
    raise

finally:
    sock.close()
