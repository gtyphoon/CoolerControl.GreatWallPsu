from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LcdInfo(_message.Message):
    __slots__ = ("lcd_modes", "screen_width", "screen_height", "max_image_size_bytes")
    class LcdModes(_message.Message):
        __slots__ = ("name", "frontend_name", "brightness", "orientation", "image")
        NAME_FIELD_NUMBER: _ClassVar[int]
        FRONTEND_NAME_FIELD_NUMBER: _ClassVar[int]
        BRIGHTNESS_FIELD_NUMBER: _ClassVar[int]
        ORIENTATION_FIELD_NUMBER: _ClassVar[int]
        IMAGE_FIELD_NUMBER: _ClassVar[int]
        name: str
        frontend_name: str
        brightness: bool
        orientation: bool
        image: bool
        def __init__(self, name: _Optional[str] = ..., frontend_name: _Optional[str] = ..., brightness: _Optional[bool] = ..., orientation: _Optional[bool] = ..., image: _Optional[bool] = ...) -> None: ...
    LCD_MODES_FIELD_NUMBER: _ClassVar[int]
    SCREEN_WIDTH_FIELD_NUMBER: _ClassVar[int]
    SCREEN_HEIGHT_FIELD_NUMBER: _ClassVar[int]
    MAX_IMAGE_SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    lcd_modes: _containers.RepeatedCompositeFieldContainer[LcdInfo.LcdModes]
    screen_width: int
    screen_height: int
    max_image_size_bytes: int
    def __init__(self, lcd_modes: _Optional[_Iterable[_Union[LcdInfo.LcdModes, _Mapping]]] = ..., screen_width: _Optional[int] = ..., screen_height: _Optional[int] = ..., max_image_size_bytes: _Optional[int] = ...) -> None: ...
