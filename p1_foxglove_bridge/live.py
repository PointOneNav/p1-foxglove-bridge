"""Stream live FusionEngine pose data from a device to Foxglove over WebSocket."""
import argparse
import select
import socket
import time

import foxglove
from fusion_engine_client.messages import PoseMessage
from fusion_engine_client.parsers import FusionEngineDecoder
from fusion_engine_client.utils.transport_utils import (TRANSPORT_HELP_STRING, SocketTransport, create_transport,
                                                        recv_from_transport)

from .pose import PosePublisher

READ_SIZE_BYTES = 4096


def read(transport) -> bytes:
    """Read available data, returning b'' on timeout. Raises ConnectionError if a TCP device disconnects."""
    if type(transport) is SocketTransport and transport.type == socket.SOCK_STREAM:
        ready, _, _ = select.select([transport], [], [], 1.0)
        if not ready:
            return b''
        data = transport.recv(READ_SIZE_BYTES)
        if not data:
            raise ConnectionError('The device closed the connection.')
        return data
    return recv_from_transport(transport, READ_SIZE_BYTES)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('transport', help=TRANSPORT_HELP_STRING)
    parser.add_argument('--mcap', help='Also record the session to this MCAP file.')
    parser.add_argument('--host', default='127.0.0.1',
                        help='WebSocket bind address. Use 0.0.0.0 to view from another machine.')
    parser.add_argument('--port', type=int, default=8765, help='WebSocket port.')
    args = parser.parse_args()

    server = foxglove.start_server(name='p1-foxglove-bridge', host=args.host, port=args.port)
    mcap = foxglove.open_mcap(args.mcap, allow_overwrite=True) if args.mcap else None
    publisher = PosePublisher()

    # Stamp messages with host receive time so the live timeline stays continuous.
    decoder = FusionEngineDecoder(warn_on_unrecognized=False)
    decoder.add_callback(PoseMessage.MESSAGE_TYPE, lambda header, pose: publisher.publish(pose, time.time_ns()))

    transport = create_transport(args.transport, timeout_sec=1.0, mode='input', print_func=print)
    print(f'In Foxglove: Open connection -> Foxglove WebSocket -> ws://{args.host}:{args.port}')
    try:
        while True:
            data = read(transport)
            if data:
                decoder.on_data(data)
    except KeyboardInterrupt:
        print('Stopping.')
    except ConnectionError as e:
        print(f'Device disconnected: {e}')
    finally:
        if mcap:
            mcap.close()
        server.stop()


if __name__ == '__main__':
    main()
