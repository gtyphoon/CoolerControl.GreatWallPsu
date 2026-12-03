from coolercontrol.models.v1 import channel_info_pb2 as _channel_info_pb2
from coolercontrol.models.v1 import driver_info_pb2 as _driver_info_pb2
from coolercontrol.models.v1 import temp_info_pb2 as _temp_info_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class DeviceInfo(_message.Message):
    __slots__ = ("channels", "temps", "lighting_speeds", "temp_min", "temp_max", "profile_min_length", "profile_max_length", "model", "driver_info")
    class ChannelsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _channel_info_pb2.ChannelInfo
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[_channel_info_pb2.ChannelInfo, _Mapping]] = ...) -> None: ...
    class TempsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _temp_info_pb2.TempInfo
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[_temp_info_pb2.TempInfo, _Mapping]] = ...) -> None: ...
    CHANNELS_FIELD_NUMBER: _ClassVar[int]
    TEMPS_FIELD_NUMBER: _ClassVar[int]
    LIGHTING_SPEEDS_FIELD_NUMBER: _ClassVar[int]
    TEMP_MIN_FIELD_NUMBER: _ClassVar[int]
    TEMP_MAX_FIELD_NUMBER: _ClassVar[int]
    PROFILE_MIN_LENGTH_FIELD_NUMBER: _ClassVar[int]
    PROFILE_MAX_LENGTH_FIELD_NUMBER: _ClassVar[int]
    MODEL_FIELD_NUMBER: _ClassVar[int]
    DRIVER_INFO_FIELD_NUMBER: _ClassVar[int]
    channels: _containers.MessageMap[str, _channel_info_pb2.ChannelInfo]
    temps: _containers.MessageMap[str, _temp_info_pb2.TempInfo]
    lighting_speeds: _containers.RepeatedScalarFieldContainer[str]
    temp_min: float
    temp_max: float
    profile_min_length: int
    profile_max_length: int
    model: str
    driver_info: _driver_info_pb2.DriverInfo
    def __init__(self, channels: _Optional[_Mapping[str, _channel_info_pb2.ChannelInfo]] = ..., temps: _Optional[_Mapping[str, _temp_info_pb2.TempInfo]] = ..., lighting_speeds: _Optional[_Iterable[str]] = ..., temp_min: _Optional[float] = ..., temp_max: _Optional[float] = ..., profile_min_length: _Optional[int] = ..., profile_max_length: _Optional[int] = ..., model: _Optional[str] = ..., driver_info: _Optional[_Union[_driver_info_pb2.DriverInfo, _Mapping]] = ...) -> None: ...
