#!/usr/bin/env python3
"""Record /scan, /scan_360, the actuation command and /motion_stalled with wall-clock stamps, one JSON object per line.

Usage: scan_recorder.py <out.jsonl>   (stop with SIGINT/SIGTERM)
"""
import json, math, sys, time

if len(sys.argv) < 2:
    raise SystemExit(__doc__)

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool


class Recorder(Node):
    def __init__(self, path):
        super().__init__('stall_scan_recorder')
        self.f = open(path, 'w')
        self.create_subscription(LaserScan, '/scan', lambda m: self.scan('scan', m), 10)
        self.create_subscription(LaserScan, '/scan_360', lambda m: self.scan('scan_360', m), 10)
        self.create_subscription(Twist, '/model/ramp_robot/cmd_vel', lambda m: self.put(k='cmd', vx=m.linear.x, wz=m.angular.z), 10)
        self.create_subscription(Bool, '/motion_stalled', lambda m: self.put(k='stalled', v=m.data), 10)

    def put(self, **row):
        row['t'] = round(time.time(), 3)
        self.f.write(json.dumps(row) + '\n')

    def scan(self, key, msg):
        self.put(k=key, r=[round(x, 3) if math.isfinite(x) else None for x in msg.ranges])


def main():
    rclpy.init()
    node = Recorder(sys.argv[1])
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    node.f.close()


if __name__ == '__main__':
    main()
