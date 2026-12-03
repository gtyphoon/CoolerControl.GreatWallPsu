from coolercontrol.models.v1 import device_info_pb2 as _device_info_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Device(_message.Message):
    __slots__ = ("id", "name", "uid_info", "info")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    UID_INFO_FIELD_NUMBER: _ClassVar[int]
    INFO_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    uid_info: str
    info: _device_info_pb2.DeviceInfo
    def __init__(self, id: _Optional[str] = ..., name: _Optional[str] = ..., uid_info: _Optional[str] = ..., info: _Optional[_Union[_device_info_pb2.DeviceInfo, _Mapping]] = ...) -> None: ...
