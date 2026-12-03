from coolercontrol.models.v1 import lcd_info_pb2 as _lcd_info_pb2
from coolercontrol.models.v1 import lighting_modes_pb2 as _lighting_modes_pb2
from coolercontrol.models.v1 import speed_options_pb2 as _speed_options_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ChannelInfo(_message.Message):
    __slots__ = ("label", "speed_options", "lighting_modes", "lcd_info")
    LABEL_FIELD_NUMBER: _ClassVar[int]
    SPEED_OPTIONS_FIELD_NUMBER: _ClassVar[int]
    LIGHTING_MODES_FIELD_NUMBER: _ClassVar[int]
    LCD_INFO_FIELD_NUMBER: _ClassVar[int]
    label: str
    speed_options: _speed_options_pb2.SpeedOptions
    lighting_modes: _lighting_modes_pb2.LightingModes
    lcd_info: _lcd_info_pb2.LcdInfo
    def __init__(self, label: _Optional[str] = ..., speed_options: _Optional[_Union[_speed_options_pb2.SpeedOptions, _Mapping]] = ..., lighting_modes: _Optional[_Union[_lighting_modes_pb2.LightingModes, _Mapping]] = ..., lcd_info: _Optional[_Union[_lcd_info_pb2.LcdInfo, _Mapping]] = ...) -> None: ...
