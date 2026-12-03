from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class EnableManualFanControlRequest(_message.Message):
    __slots__ = ("device_id", "channel_id")
    DEVICE_ID_FIELD_NUMBER: _ClassVar[int]
    CHANNEL_ID_FIELD_NUMBER: _ClassVar[int]
    device_id: str
    channel_id: str
    def __init__(self, device_id: _Optional[str] = ..., channel_id: _Optional[str] = ...) -> None: ...

class EnableManualFanControlResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
