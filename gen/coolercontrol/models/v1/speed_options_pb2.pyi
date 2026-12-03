from coolercontrol.models.v1 import channel_extension_name_pb2 as _channel_extension_name_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SpeedOptions(_message.Message):
    __slots__ = ("min_duty", "max_duty", "fixed_enabled", "extension")
    MIN_DUTY_FIELD_NUMBER: _ClassVar[int]
    MAX_DUTY_FIELD_NUMBER: _ClassVar[int]
    FIXED_ENABLED_FIELD_NUMBER: _ClassVar[int]
    EXTENSION_FIELD_NUMBER: _ClassVar[int]
    min_duty: int
    max_duty: int
    fixed_enabled: bool
    extension: _channel_extension_name_pb2.ChannelExtensionName
    def __init__(self, min_duty: _Optional[int] = ..., max_duty: _Optional[int] = ..., fixed_enabled: _Optional[bool] = ..., extension: _Optional[_Union[_channel_extension_name_pb2.ChannelExtensionName, str]] = ...) -> None: ...
