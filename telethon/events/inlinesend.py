import re

from .common import EventBuilder, EventCommon, name_inner_event, _into_id_set
from .. import utils
from ..tl import types
from ..tl.custom.sendergetter import SenderGetter


@name_inner_event
class InlineSend(EventBuilder):
    """
    Occurs when a user picks one of your inline results
    (:tl:`UpdateBotInlineSend`). Bots only, and *inline feedback* has to be
    enabled in BotFather.

    Args:
        users (`entity`, optional):
            Only handle results picked by these users.

        blacklist_users (`bool`, optional):
            Treat ``users`` as a blacklist instead.

        pattern (`str`, `callable`, `Pattern`, optional):
            Matched against the query text.

    Example
        .. code-block:: python

            @bot.on(events.InlineSend)
            async def handler(event):
                if event.msg_id:  # only results with inline buttons
                    await event.edit('Done!')
    """
    def __init__(self, users=None, *, blacklist_users=False, func=None, pattern=None):
        super().__init__(users, blacklist_chats=blacklist_users, func=func)

        if isinstance(pattern, str):
            self.pattern = re.compile(pattern).match
        elif not pattern or callable(pattern):
            self.pattern = pattern
        elif hasattr(pattern, 'match') and callable(pattern.match):
            self.pattern = pattern.match
        else:
            raise TypeError('Invalid pattern type given')

    @classmethod
    def build(cls, update, others=None, self_id=None):
        if isinstance(update, types.UpdateBotInlineSend):
            return cls.Event(update)

    def filter(self, event):
        if self.pattern:
            match = self.pattern(event.text)
            if not match:
                return
            event.pattern_match = match

        return super().filter(event)

    class Event(EventCommon, SenderGetter):
        """
        A picked inline result.

        Members:
            update (:tl:`UpdateBotInlineSend`):
                The original update.

            pattern_match (`obj`, optional):
                The result of ``pattern``.
        """
        def __init__(self, update):
            super().__init__(chat_peer=types.PeerUser(update.user_id))
            SenderGetter.__init__(self, update.user_id)
            self.update = update
            self.pattern_match = None

        def _set_client(self, client):
            super()._set_client(client)
            self._sender, self._input_sender = utils._get_entity_pair(
                self.sender_id, self._entities, client._mb_entity_cache
            )

        @property
        def id(self):
            """The ``id`` of the picked result."""
            return self.update.id

        @property
        def text(self):
            """The query the user had typed."""
            return self.update.query

        @property
        def geo(self):
            return self.update.geo

        @property
        def msg_id(self):
            """
            Inline ID of the sent message. Telegram only provides it if the
            result had inline buttons, otherwise it's `None`.
            """
            return self.update.msg_id

        def _require_msg_id(self):
            if self.msg_id is None:
                raise ValueError(
                    'No msg_id: the inline result needs inline buttons to be editable'
                )
            return self.msg_id

        async def edit(self, *args, **kwargs):
            """Edits the sent message, like `client.edit_message`."""
            msg_id = self._require_msg_id()
            return await self._client.edit_message(msg_id, *args, **kwargs)

        async def edit_rich(self, html=None, **kwargs):
            """Like `edit`, with a rich message."""
            msg_id = self._require_msg_id()
            return await self._client.edit_rich_message(msg_id, html=html, **kwargs)
