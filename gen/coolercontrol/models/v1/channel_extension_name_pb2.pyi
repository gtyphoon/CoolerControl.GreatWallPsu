from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from typing import ClassVar as _ClassVar

DESCRIPTOR: _descriptor.FileDescriptor

class ChannelExtensionName(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    CHANNEL_EXTENSION_NAME_UNSPECIFIED: _ClassVar[ChannelExtensionName]
    CHANNEL_EXTENSION_NAME_AUTO_HW_CURVE: _ClassVar[ChannelExtensionName]
    CHANNEL_EXTENSION_NAME_AMD_RDNA_GPU: _ClassVar[ChannelExtensionName]
CHANNEL_EXTENSION_NAME_UNSPECIFIED: ChannelExtensionName
CHANNEL_EXTENSION_NAME_AUTO_HW_CURVE: ChannelExtensionName
CHANNEL_EXTENSION_NAME_AMD_RDNA_GPU: ChannelExtensionName
