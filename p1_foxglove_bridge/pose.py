"""Convert FusionEngine PoseMessages into Foxglove messages."""
import math
import time
from typing import Optional

import foxglove
from foxglove.channels import LocationFixChannel
from foxglove.messages import LocationFix, LocationFixPositionCovarianceType, Timestamp
from fusion_engine_client.messages import PoseMessage, SolutionType

# Offset from the GPS epoch (1980-01-06) to the Unix epoch, minus the current GPS-UTC leap seconds.
GPS_TO_UNIX_S = 315964800 - 18


def _json(x):
    """Replace NaN with None so the output is valid JSON."""
    if hasattr(x, '__len__'):
        return [_json(v) for v in x]
    return None if math.isnan(x) else float(x)


def gps_to_unix_ns(pose: PoseMessage) -> Optional[int]:
    return int((pose.gps_time.seconds + GPS_TO_UNIX_S) * 1e9) if pose.gps_time.is_valid() else None


class PosePublisher:
    """Publishes each PoseMessage on three topics:

    - /pose/fix       foxglove.LocationFix (Map panel)
    - /pose/attitude  yaw/pitch/roll and standard deviations (deg)
    - /pose/status    solution type, velocity, position uncertainty, protection levels
    """

    def __init__(self, prefix: str = '/pose'):
        self.prefix = prefix
        self.fix_channel = LocationFixChannel(f'{prefix}/fix')

    def publish(self, pose: PoseMessage, log_time_ns: Optional[int] = None) -> bool:
        """Publish a pose. Returns False if the pose was skipped (invalid solution)."""
        if pose.solution_type == SolutionType.Invalid:
            return False

        gps_ns = gps_to_unix_ns(pose)
        if log_time_ns is None:
            log_time_ns = gps_ns if gps_ns is not None else time.time_ns()
        stamp_ns = gps_ns if gps_ns is not None else log_time_ns

        yaw, pitch, roll = pose.ypr_deg
        std_e, std_n, std_u = pose.position_std_enu_m
        self.fix_channel.log(LocationFix(
            timestamp=Timestamp(sec=stamp_ns // 10**9, nsec=stamp_ns % 10**9),
            frame_id='pose',
            latitude=pose.lla_deg[0], longitude=pose.lla_deg[1], altitude=pose.lla_deg[2],
            position_covariance=[std_e**2, 0, 0, 0, std_n**2, 0, 0, 0, std_u**2],
            position_covariance_type=LocationFixPositionCovarianceType.DiagonalKnown,
            # FusionEngine yaw is CCW from east; Foxglove heading is CW from north, in radians.
            heading=math.radians(90.0 - yaw) if math.isfinite(yaw) else None,
        ), log_time=log_time_ns)

        foxglove.log(f'{self.prefix}/attitude', {
            'yaw_deg': _json(yaw), 'pitch_deg': _json(pitch), 'roll_deg': _json(roll),
            'yaw_std_deg': _json(pose.ypr_std_deg[0]),
            'pitch_std_deg': _json(pose.ypr_std_deg[1]),
            'roll_std_deg': _json(pose.ypr_std_deg[2]),
        }, log_time=log_time_ns)

        foxglove.log(f'{self.prefix}/status', {
            'solution_type': pose.solution_type.name,
            'solution_type_id': int(pose.solution_type),
            'gps_time_s': _json(pose.gps_time.seconds),
            'p1_time_s': _json(pose.p1_time.seconds),
            'vel_body_mps': _json(pose.velocity_body_mps),
            'vel_std_body_mps': _json(pose.velocity_std_body_mps),
            'pos_std_enu_m': _json(pose.position_std_enu_m),
            'hpl_m': _json(pose.horizontal_protection_level_m),
            'vpl_m': _json(pose.vertical_protection_level_m),
        }, log_time=log_time_ns)
        return True
