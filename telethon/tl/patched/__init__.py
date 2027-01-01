from .. import types, alltlobjects
from ..custom.message import Message as _Message
from ..custom.ephemeralmessage import EphemeralMessage as _EphemeralMessage


class MessageEmpty(_Message, types.MessageEmpty):
    pass


types.MessageEmpty = MessageEmpty
alltlobjects.tlobjects[MessageEmpty.CONSTRUCTOR_ID] = MessageEmpty


class MessageService(_Message, types.MessageService):
    pass


types.MessageService = MessageService
alltlobjects.tlobjects[MessageService.CONSTRUCTOR_ID] = MessageService


class Message(_Message, types.Message):
    pass


types.Message = Message
alltlobjects.tlobjects[Message.CONSTRUCTOR_ID] = Message


class EphemeralMessage(_EphemeralMessage, types.EphemeralMessage):
    pass


types.EphemeralMessage = EphemeralMessage
alltlobjects.tlobjects[EphemeralMessage.CONSTRUCTOR_ID] = EphemeralMessage
