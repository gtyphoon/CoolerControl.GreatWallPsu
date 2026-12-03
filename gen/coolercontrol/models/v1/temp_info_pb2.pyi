from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class TempInfo(_message.Message):
    __slots__ = ("label", "number")
    LABEL_FIELD_NUMBER: _ClassVar[int]
    NUMBER_FIELD_NUMBER: _ClassVar[int]
    label: str
    number: int
    def __init__(self, label: _Optional[str] = ..., number: _Optional[int] = ...) -> None: ...
