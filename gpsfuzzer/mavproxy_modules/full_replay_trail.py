"""Keep MAVProxy map trails for the full GPSFuzzer replay review."""

import inspect
import math

from MAVProxy.modules.lib.mp_module import MPModule
from MAVProxy.modules.mavproxy_map import mp_slipmap_util


def _enable_unbounded_default_trails() -> None:
    trail_type = mp_slipmap_util.SlipTrail
    original_init = trail_type.__init__
    signature = inspect.signature(original_init)

    def init_with_unbounded_default(self, *args, **kwargs):
        bound = signature.bind(self, *args, **kwargs)
        bound.apply_defaults()
        if bound.arguments["count"] == 60:
            bound.arguments["count"] = math.inf
        if bound.arguments["points"] is signature.parameters["points"].default:
            # The installed MAVProxy version uses a shared mutable default;
            # map sources need independent point histories to remain distinct.
            bound.arguments["points"] = []
        original_init(*bound.args, **bound.kwargs)

    trail_type.__init__ = init_with_unbounded_default


class FullReplayTrailModule(MPModule):
    def __init__(self, mpstate):
        super().__init__(mpstate, "full_replay_trail")
        _enable_unbounded_default_trails()


def init(mpstate):
    return FullReplayTrailModule(mpstate)
