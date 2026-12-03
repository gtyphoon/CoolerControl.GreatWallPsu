from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LightingRequest(_message.Message):
    __slots__ = ("device_id", "channel_id", "setting")
    DEVICE_ID_FIELD_NUMBER: _ClassVar[int]
    CHANNEL_ID_FIELD_NUMBER: _ClassVar[int]
    SETTING_FIELD_NUMBER: _ClassVar[int]
    device_id: str
    channel_id: str
    setting: LightingSetting
    def __init__(self, device_id: _Optional[str] = ..., channel_id: _Optional[str] = ..., setting: _Optional[_Union[LightingSetting, _Mapping]] = ...) -> None: ...

class LightingSetting(_message.Message):
    __slots__ = ("mode", "speed", "backward", "colors")
    MODE_FIELD_NUMBER: _ClassVar[int]
    SPEED_FIELD_NUMBER: _ClassVar[int]
    BACKWARD_FIELD_NUMBER: _ClassVar[int]
    COLORS_FIELD_NUMBER: _ClassVar[int]
    mode: str
    speed: str
    backward: bool
    colors: _containers.RepeatedCompositeFieldContainer[RGB]
    def __init__(self, mode: _Optional[str] = ..., speed: _Optional[str] = ..., backward: _Optional[bool] = ..., colors: _Optional[_Iterable[_Union[RGB, _Mapping]]] = ...) -> None: ...

class RGB(_message.Message):
    __slots__ = ("r", "g", "b")
    R_FIELD_NUMBER: _ClassVar[int]
    G_FIELD_NUMBER: _ClassVar[int]
    B_FIELD_NUMBER: _ClassVar[int]
    r: int
    g: int
    b: int
    def __init__(self, r: _Optional[int] = ..., g: _Optional[int] = ..., b: _Optional[int] = ...) -> None: ...

class LightingResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
