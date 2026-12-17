"""
High-level access to the content of a :tl:`Message`, rich or plain.
"""
import os

from .messagebutton import MessageButton
from .. import TLObject, types


def _walk(node):
    """Yield every TL object inside ``node``, depth first, in order."""
    stack = [node]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(reversed(node))
        elif isinstance(node, TLObject):
            yield node
            stack.extend(reversed(list(vars(node).values())))


def _plain(text):
    return ''.join(
        getattr(x, 'text', None) if isinstance(getattr(x, 'text', None), str)
        else getattr(x, 'alt', None) or getattr(x, 'source', None) or ''
        for x in _walk(text)
    )


class RichContentMixin:
    """Helpers mixed into `Message`."""

    def _rich_nodes(self, *kinds):
        rich = getattr(self, 'rich_message', None)
        if rich:
            for node in _walk(rich.blocks):
                if not kinds or isinstance(node, kinds):
                    yield node

    def get_rich_entities(self, cls=None):
        """
        Like `get_entities_text`, but for ``rich_message``: a list of
        ``(RichText node, inner text)``, optionally only of type ``cls``.
        """
        skip = (types.TextPlain, types.TextConcat, types.TextEmpty)
        return [
            (node, _plain(node)) for node in self._rich_nodes()
            if type(node).__name__.startswith('Text') and not isinstance(node, skip)
            and (cls is None or isinstance(node, cls))
        ]

    @property
    def links(self):
        """List of URLs in the text of the message (buttons not included)."""
        if getattr(self, 'rich_message', None):
            return [
                node.url if isinstance(node, types.TextUrl) else text
                for node, text in self.get_rich_entities((types.TextUrl, types.TextAutoUrl))
            ]
        return [
            entity.url if isinstance(entity, types.MessageEntityTextUrl) else text
            for entity, text in self.get_entities_text() or []
            if isinstance(entity, (types.MessageEntityTextUrl, types.MessageEntityUrl))
        ]

    @property
    def mentions(self):
        """Mentions: ``'@name'`` strings, or user IDs for mentions by name."""
        if getattr(self, 'rich_message', None):
            found = self.get_rich_entities((types.TextMention, types.TextMentionName))
        else:
            found = self.get_entities_text() or []
        kinds = (types.TextMention, types.MessageEntityMention)
        by_id = (types.TextMentionName, types.MessageEntityMentionName)
        return [
            node.user_id if isinstance(node, by_id) else text
            for node, text in found if isinstance(node, kinds + by_id)
        ]

    @property
    def custom_emojis(self):
        """List of custom emoji document IDs, in order of appearance."""
        if getattr(self, 'rich_message', None):
            return [x.document_id for x in self._rich_nodes(types.TextCustomEmoji)]
        return [
            x.document_id for x in self.entities or []
            if isinstance(x, types.MessageEntityCustomEmoji)
        ]

    @property
    def code_blocks(self):
        """List of ``(code, language)`` for every preformatted block."""
        if getattr(self, 'rich_message', None):
            return [(_plain(x.text), x.language)
                    for x in self._rich_nodes(types.PageBlockPreformatted)]
        return [
            (text, entity.language)
            for entity, text in self.get_entities_text(types.MessageEntityPre) or []
        ]

    @property
    def tables(self):
        """Tables of a rich message, each a list of rows of cell strings."""
        return [
            [[_plain(cell.text) if cell.text else '' for cell in row.cells]
             for row in table.rows]
            for table in self._rich_nodes(types.PageBlockTable)
        ]

    @property
    def rich_buttons(self):
        """
        Clickable buttons of ``rich_message`` (button rows and inline ones)
        as a flat list of `MessageButton`. Disabled "pills" are skipped.

        Like `buttons`, needs the input chat; see `click_rich`.
        """
        if not self._client:
            return []
        return [
            MessageButton(
                self._client,
                types.KeyboardInlineButton(_plain(x.text), x.type),
                self.input_chat, self._rich_button_bot(x.type), self.id
            )
            for x in self._rich_nodes(types.PageButton, types.TextButton)
            if not isinstance(x.type, types.InlineButtonTypeDisabled)
        ]

    def _rich_button_bot(self, kind):
        if not isinstance(kind, types.InlineButtonTypeSwitchInline):
            return None
        if kind.same_peer or not self.via_bot_id:
            return self.input_sender
        return self._via_input_bot

    async def click_rich(self, i=None, *, text=None, filter=None, data=None,
                         password=None, open_url=None):
        """
        Like `click`, but for `rich_buttons`. Select one by index ``i``
        (default 0), ``text``, ``filter`` (both may take a button) or send
        callback ``data`` directly. Copy buttons return the text to copy.
        Returns `None` if there's no such button.
        """
        if not self._client:
            return None
        if data is not None:
            return await self.click(data=data, password=password)
        if sum(x is not None for x in (i, text, filter)) >= 2:
            raise ValueError('You can only set either of i, text or filter')

        await self.get_input_chat()
        buttons = self.rich_buttons
        if text is not None:
            match = text if callable(text) else text.__eq__
            button = next((b for b in buttons if match(b.text)), None)
        elif filter is not None:
            button = next((b for b in buttons if filter(b)), None)
        else:
            i = i or 0
            button = buttons[i] if -len(buttons) <= i < len(buttons) else None

        if button is None:
            return None
        if isinstance(button.button.type, types.InlineButtonTypeCopy):
            return button.button.type.copy_text
        return await button.click(password=password, open_url=open_url)

    async def download_all(self, directory='.'):
        """Download every file in `files` into ``directory``; returns paths."""
        os.makedirs(directory, exist_ok=True)
        return [
            await self._client.download_media(f.media, file=directory)
            for f in self.files
        ]
