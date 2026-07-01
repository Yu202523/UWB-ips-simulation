import argparse
import json
import math
import random
import socket
import time

import numpy as np


ANCHOR_POSITIONS = {
    "A1": np.array([15.0, 5.0]),
    "A2": np.array([290.0, 5.0]),
    "A3": np.array([165.0, 625.0]),
}


class CircuitDigestTagSimulator:
    def __init__(self, host, port, tag_id=10, noise_cm=3.0):
        self.host = host
        self.port = port
        self.tag_id = tag_id
        self.noise_cm = noise_cm
        self.angle = 0.0
        self.center = np.array([155.0, 300.0])
        self.radius = np.array([90.0, 180.0])

    def current_position(self):
        self.angle += 0.08
        x = self.center[0] + math.cos(self.angle) * self.radius[0]
        y = self.center[1] + math.sin(self.angle) * self.radius[1]
        return np.array([x, y])

    def make_packet(self, position):
        payload = {"tag_id": self.tag_id, "anchors": {}}
        for anchor_id, anchor_pos in ANCHOR_POSITIONS.items():
            true_distance = float(np.linalg.norm(position - anchor_pos))
            measured_distance = max(
                1.0, true_distance + random.gauss(0.0, self.noise_cm)
            )
            rssi = -55.0 - measured_distance / 20.0 + random.uniform(-2.0, 2.0)
            fp_rssi = rssi - random.uniform(1.0, 4.0)
            payload["anchors"][anchor_id] = {
                "distance": round(measured_distance, 2),
                "raw": round(measured_distance + random.uniform(-2.0, 2.0), 2),
                "rssi": round(rssi, 2),
                "fp_rssi": round(fp_rssi, 2),
                "round_time": random.randint(60000000, 80000000),
                "reply_time": random.randint(70000000, 80000000),
                "clock_offset": round(random.uniform(-0.000005, 0.000005), 6),
            }
        return payload

    def run(self, interval):
        while True:
            try:
                with socket.create_connection((self.host, self.port), timeout=5) as sock:
                    print(f"Connected to viewer at {self.host}:{self.port}")
                    while True:
                        position = self.current_position()
                        packet = self.make_packet(position)
                        sock.sendall((json.dumps(packet) + "\n").encode("utf-8"))
                        print(
                            f"\rSimulated tag at x={position[0]:.1f} cm, y={position[1]:.1f} cm",
                            end="",
                        )
                        time.sleep(interval)
            except (ConnectionRefusedError, OSError) as exc:
                print(f"\nWaiting for viewer on {self.host}:{self.port} ({exc})")
                time.sleep(1.0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Send simulated Circuit-Digest UWB tag data to floor_view.py."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Viewer host/IP")
    parser.add_argument("--port", type=int, default=7007, help="Viewer TCP port")
    parser.add_argument(
        "--interval",
        type=float,
        default=0.1,
        help="Seconds between simulated packets",
    )
    parser.add_argument("--tag-id", type=int, default=10, help="Simulated tag ID")
    parser.add_argument(
        "--noise-cm", type=float, default=3.0, help="Gaussian distance noise in cm"
    )
    args = parser.parse_args()

    simulator = CircuitDigestTagSimulator(
        host=args.host, port=args.port, tag_id=args.tag_id, noise_cm=args.noise_cm
    )
    simulator.run(interval=args.interval)
