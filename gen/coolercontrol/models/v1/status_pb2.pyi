from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Status(_message.Message):
    __slots__ = ("id", "temp", "speed", "mhz", "watts")
    class FanSpeed(_message.Message):
        __slots__ = ("duty", "rpm")
        DUTY_FIELD_NUMBER: _ClassVar[int]
        RPM_FIELD_NUMBER: _ClassVar[int]
        duty: float
        rpm: int
        def __init__(self, duty: _Optional[float] = ..., rpm: _Optional[int] = ...) -> None: ...
    ID_FIELD_NUMBER: _ClassVar[int]
    TEMP_FIELD_NUMBER: _ClassVar[int]
    SPEED_FIELD_NUMBER: _ClassVar[int]
    MHZ_FIELD_NUMBER: _ClassVar[int]
    WATTS_FIELD_NUMBER: _ClassVar[int]
    id: str
    temp: float
    speed: Status.FanSpeed
    mhz: int
    watts: float
    def __init__(self, id: _Optional[str] = ..., temp: _Optional[float] = ..., speed: _Optional[_Union[Status.FanSpeed, _Mapping]] = ..., mhz: _Optional[int] = ..., watts: _Optional[float] = ...) -> None: ...
