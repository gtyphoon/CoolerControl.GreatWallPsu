from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LcdRequest(_message.Message):
    __slots__ = ("device_id", "channel_id", "setting")
    DEVICE_ID_FIELD_NUMBER: _ClassVar[int]
    CHANNEL_ID_FIELD_NUMBER: _ClassVar[int]
    SETTING_FIELD_NUMBER: _ClassVar[int]
    device_id: str
    channel_id: str
    setting: LcdSetting
    def __init__(self, device_id: _Optional[str] = ..., channel_id: _Optional[str] = ..., setting: _Optional[_Union[LcdSetting, _Mapping]] = ...) -> None: ...

class LcdSetting(_message.Message):
    __slots__ = ("mode", "brightness", "orientation", "image_path")
    MODE_FIELD_NUMBER: _ClassVar[int]
    BRIGHTNESS_FIELD_NUMBER: _ClassVar[int]
    ORIENTATION_FIELD_NUMBER: _ClassVar[int]
    IMAGE_PATH_FIELD_NUMBER: _ClassVar[int]
    mode: str
    brightness: int
    orientation: int
    image_path: str
    def __init__(self, mode: _Optional[str] = ..., brightness: _Optional[int] = ..., orientation: _Optional[int] = ..., image_path: _Optional[str] = ...) -> None: ...

class LcdResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
