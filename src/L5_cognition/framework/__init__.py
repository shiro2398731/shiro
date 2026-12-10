"""Six-layer cognitive framework skeleton."""

from .composition import Composition, compose
from .events import EVENT_TO_OPERATOR, CognitiveEvent, EventSource
from .exit import ExitKind, ExitLayer, ExitRequest
from .meta import MetaLayer
from .runtime import CognitiveRuntime
from .scheduler import Arbitration, Scheduler
from .state import Destination, InfoState, Structure, TimePosition

__all__ = [
    "Composition", "compose", "CognitiveEvent", "EventSource",
    "EVENT_TO_OPERATOR", "ExitKind", "ExitLayer", "ExitRequest",
    "MetaLayer", "CognitiveRuntime", "Arbitration", "Scheduler",
    "InfoState", "Destination", "Structure", "TimePosition",
]
