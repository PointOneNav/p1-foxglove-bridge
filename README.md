# p1-foxglove-bridge

Visualize Point One Navigation FusionEngine pose data in [Foxglove](https://foxglove.dev), either live from a
device or from a recorded log.

- `p1-foxglove-live`: streams pose data from a device to Foxglove in real time over a WebSocket.
- `p1-foxglove-convert`: converts a recorded FusionEngine log to an MCAP file you can open in Foxglove.

## Installation

Requires Python 3.9 or newer.

```bash
git clone https://github.com/PointOneNav/p1-foxglove-bridge.git
cd p1-foxglove-bridge
pip install .
```

This installs [`fusion-engine-client`](https://github.com/PointOneNav/fusion-engine-client) and
[`foxglove-sdk`](https://pypi.org/project/foxglove-sdk/) as dependencies.

## Live streaming

Connect to your device using any transport supported by `fusion-engine-client`:

```bash
# TCP
p1-foxglove-live tcp://192.168.1.100:30200

# Serial
p1-foxglove-live /dev/ttyUSB0:460800

# Also record the session to an MCAP file
p1-foxglove-live tcp://192.168.1.100:30200 --mcap session.mcap
```

Then, in Foxglove, select **Open connection** > **Foxglove WebSocket** and enter `ws://localhost:8765`.

To view the stream from another computer, run with `--host 0.0.0.0` and connect to
`ws://<this-computer's-ip>:8765`. Run `p1-foxglove-live --help` for all options.

## Converting a recorded log

```bash
p1-foxglove-convert fusion_engine.p1log output.mcap
```

Open `output.mcap` in Foxglove (**Open local file**, or drag and drop it into the window).

## Topics

| Topic | Type | Contents |
| --- | --- | --- |
| `/pose/fix` | `foxglove.LocationFix` | Latitude, longitude, altitude, heading and ENU position covariance |
| `/pose/attitude` | JSON | `yaw_deg`, `pitch_deg`, `roll_deg` and their standard deviations (`*_std_deg`) |
| `/pose/status` | JSON | `solution_type`, `gps_time_s`, `p1_time_s`, body-frame velocity, ENU position standard deviation, protection levels |

Values that are not available (for example, attitude before the navigation engine has initialized) are published as
`null`. Poses with an invalid solution type are not published.

## Suggested Foxglove layout

| Panel | Message path | Shows |
| --- | --- | --- |
| Map | `/pose/fix` | Vehicle track, heading and position uncertainty |
| Plot | `/pose/attitude.yaw_deg`, `.pitch_deg`, `.roll_deg` | Attitude over time |
| Plot | `/pose/status.pos_std_enu_m[0]`, `[1]`, `[2]` | East, north and up position standard deviation |
| State Transitions | `/pose/status.solution_type` | Solution type changes (e.g., RTK fixed, RTK float) |
| Raw Messages | `/pose/status` | All values at the current time |

## Notes

- **Timestamps:** In live mode, messages are timestamped with the time they are received so the Foxglove timeline
  stays continuous. In converted logs, messages are timestamped with GPS time converted to UTC. In both modes, the
  device's GPS time is available in `/pose/fix` and `/pose/status`.
- **Heading:** FusionEngine reports yaw counter-clockwise from east. It is converted to heading clockwise from
  north for `/pose/fix`.
- **Velocity:** FusionEngine pose velocity is in the vehicle body frame, so it is published in `/pose/status`
  rather than in `LocationFix.velocity`, which expects an ENU frame.

## License

MIT. See [LICENSE](LICENSE).
