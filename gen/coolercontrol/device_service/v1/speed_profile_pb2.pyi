from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SpeedProfilePoint(_message.Message):
    __slots__ = ("temp", "duty")
    TEMP_FIELD_NUMBER: _ClassVar[int]
    DUTY_FIELD_NUMBER: _ClassVar[int]
    temp: float
    duty: int
    def __init__(self, temp: _Optional[float] = ..., duty: _Optional[int] = ...) -> None: ...

class SpeedProfileRequest(_message.Message):
    __slots__ = ("device_id", "channel_id", "temp_source_id", "speed_profile")
    DEVICE_ID_FIELD_NUMBER: _ClassVar[int]
    CHANNEL_ID_FIELD_NUMBER: _ClassVar[int]
    TEMP_SOURCE_ID_FIELD_NUMBER: _ClassVar[int]
    SPEED_PROFILE_FIELD_NUMBER: _ClassVar[int]
    device_id: str
    channel_id: str
    temp_source_id: str
    speed_profile: _containers.RepeatedCompositeFieldContainer[SpeedProfilePoint]
    def __init__(self, device_id: _Optional[str] = ..., channel_id: _Optional[str] = ..., temp_source_id: _Optional[str] = ..., speed_profile: _Optional[_Iterable[_Union[SpeedProfilePoint, _Mapping]]] = ...) -> None: ...

class SpeedProfileResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
