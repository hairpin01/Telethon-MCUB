from .. import types
from ... import utils


class EphemeralMessage:
    """
    Methods added to :tl:`EphemeralMessage`. They work on messages which
    are bound to a client: those returned by the ephemeral send methods
    or received through events.
    """

    _client = None
    _input_chat = None
    _input_receiver = None

    def _finish_init(self, client, input_chat=None, input_receiver=None):
        self._client = client
        self._input_chat = input_chat or self._input_chat
        self._input_receiver = input_receiver or self._input_receiver

    @property
    def client(self):
        return self._client

    @property
    def raw_text(self):
        return self.message or ''

    @property
    def text(self):
        return self.raw_text

    @property
    def chat_id(self):
        peer = self.peer_id or self.from_id
        return utils.get_peer_id(peer) if peer else None

    @property
    def sender_id(self):
        return utils.get_peer_id(self.from_id) if self.from_id else None

    def _bound_client(self):
        if self._client is None:
            raise ValueError('This EphemeralMessage is not bound to a client')
        return self._client

    async def get_input_chat(self):
        """The chat of the message, or ``None`` if it has no ``peer_id``."""
        if self._input_chat is None and self.peer_id is not None:
            self._input_chat = await self._bound_client().get_input_entity(self.peer_id)
        return self._input_chat

    def _receiver(self):
        return self._input_receiver or types.PeerUser(self.receiver_id)

    def _other_party(self):
        # Answers to our own message go to the same receiver,
        # answers to an incoming one go to whoever sent it.
        return self._receiver() if self.out else self.from_id

    async def respond(self, message='', **kwargs):
        """Sends a new ephemeral message to the same user."""
        return await self._bound_client().send_ephemeral_message(
            await self.get_input_chat(), self._other_party(), message, **kwargs)

    async def reply(self, message='', **kwargs):
        """Like `respond`, but as a reply to this message."""
        kwargs['reply_to'] = types.InputReplyToEphemeralMessage(self.id)
        return await self.respond(message, **kwargs)

    async def rich_respond(self, html=None, **kwargs):
        """Like `respond`, but with a rich message."""
        return await self._bound_client().send_rich_ephemeral_message(
            await self.get_input_chat(), self._other_party(), html, **kwargs)

    async def rich_reply(self, html=None, **kwargs):
        """Like `rich_respond`, but as a reply to this message."""
        kwargs['reply_to'] = types.InputReplyToEphemeralMessage(self.id)
        return await self.rich_respond(html, **kwargs)

    async def edit(self, text=None, *, link_preview=None, **kwargs):
        """
        Edits the message. Returns the edited :tl:`EphemeralMessage`,
        or ``None`` if the server did not include it in the result.
        """
        # Ephemeral edits have no link preview option
        client = self._bound_client()
        result = await client.edit_ephemeral_message(
            await self.get_input_chat(), self._receiver(), self.id, text, **kwargs)
        for update in getattr(result, 'updates', None) or [getattr(result, 'update', None)]:
            if isinstance(update, types.UpdateEditEphemeralMessage):
                update.message._finish_init(client, self._input_chat, self._input_receiver)
                return update.message

    async def rich_edit(self, html=None, *, markdown=None, rich_message=None,
                        rtl=None, noautolink=None, files=None, **kwargs):
        """Replaces the content of the message with a rich one."""
        rich = self._bound_client()._build_input_rich_message(
            rich_message=rich_message, html=html, markdown=markdown,
            rtl=rtl, noautolink=noautolink, files=files)
        return await self.edit(rich_message=rich, **kwargs)

    edit_rich = rich_edit

    async def delete(self):
        """Deletes the message."""
        return await self._bound_client().delete_ephemeral_message(
            await self.get_input_chat(), self._receiver(), self.id)
