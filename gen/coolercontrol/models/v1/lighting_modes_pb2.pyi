from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LightingModes(_message.Message):
    __slots__ = ("lighting_mode",)
    class LightingMode(_message.Message):
        __slots__ = ("name", "frontend_name", "min_colors", "max_colors", "speed_enabled", "backward_enabled")
        NAME_FIELD_NUMBER: _ClassVar[int]
        FRONTEND_NAME_FIELD_NUMBER: _ClassVar[int]
        MIN_COLORS_FIELD_NUMBER: _ClassVar[int]
        MAX_COLORS_FIELD_NUMBER: _ClassVar[int]
        SPEED_ENABLED_FIELD_NUMBER: _ClassVar[int]
        BACKWARD_ENABLED_FIELD_NUMBER: _ClassVar[int]
        name: str
        frontend_name: str
        min_colors: int
        max_colors: int
        speed_enabled: bool
        backward_enabled: bool
        def __init__(self, name: _Optional[str] = ..., frontend_name: _Optional[str] = ..., min_colors: _Optional[int] = ..., max_colors: _Optional[int] = ..., speed_enabled: _Optional[bool] = ..., backward_enabled: _Optional[bool] = ...) -> None: ...
    LIGHTING_MODE_FIELD_NUMBER: _ClassVar[int]
    lighting_mode: _containers.RepeatedCompositeFieldContainer[LightingModes.LightingMode]
    def __init__(self, lighting_mode: _Optional[_Iterable[_Union[LightingModes.LightingMode, _Mapping]]] = ...) -> None: ...
