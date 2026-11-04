"""Convert a recorded FusionEngine log (.p1log or raw capture) to an MCAP file for Foxglove."""
import argparse

import foxglove
from fusion_engine_client.messages import PoseMessage
from fusion_engine_client.parsers import FusionEngineDecoder

from .pose import PosePublisher, gps_to_unix_ns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='FusionEngine log file (e.g. fusion_engine.p1log).')
    parser.add_argument('output', help='Output MCAP file.')
    args = parser.parse_args()

    count = 0
    with foxglove.open_mcap(args.output, allow_overwrite=True):
        publisher = PosePublisher()
        decoder = FusionEngineDecoder(warn_on_unrecognized=False)
        with open(args.input, 'rb') as f:
            while chunk := f.read(1 << 20):
                for _, pose in decoder.on_data(chunk):
                    if not isinstance(pose, PoseMessage):
                        continue
                    # Use GPS time (as UTC) so the timeline shows wall-clock time. Before GPS time is known,
                    # fall back to device (P1) time, which appears near 1970 on the timeline.
                    log_time = gps_to_unix_ns(pose)
                    if log_time is None and pose.p1_time.is_valid():
                        log_time = int(pose.p1_time.seconds * 1e9)
                    if log_time is not None and publisher.publish(pose, log_time):
                        count += 1
    print(f'Wrote {count} poses to {args.output}')


if __name__ == '__main__':
    main()
