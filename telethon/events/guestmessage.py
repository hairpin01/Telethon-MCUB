import datetime
import inspect
import re
from html import escape

from .common import EventBuilder, EventCommon, name_inner_event, _into_id_set
from .. import utils
from ..tl import types, functions, custom
from ..extensions import richparser


_HTML_TAG_RE = re.compile(r"<([a-zA-Z][\w-]*)(?:\s[^<>]*)?/?>")
_MD_PATTERN_RE = re.compile(
    r"(\*[^*\n]+\*|_[^_\n]+_|`[^`\n]+`|~~[^~\n]+~~|\[[^\]\n]+\]\([^)\n]+\))"
)


def _looks_like_html(text: str) -> bool:
    """`True` if the text contains anything that looks like a rich tag."""
    return bool(_HTML_TAG_RE.search(text))


def _looks_like_markdown(text: str) -> bool:
    """`True` if the text contains common Markdown delimiters."""
    return bool(_MD_PATTERN_RE.search(text))


# Telegram requires a non-empty title for the result of a guest chat query
# (`ArticleTitleEmptyError`), even though guest bots only post the message
# body, so we derive a title from the message text when none is given.
_DEFAULT_TITLE = "Guest message"
_TITLE_MAX_LENGTH = 64
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _default_title(*candidates) -> str:
    for candidate in candidates:
        if not candidate:
            continue

        if isinstance(candidate, str):
            title = candidate
        else:
            # Already-built rich message.
            title = richparser.rich_message_to_text(candidate) or ""

        title = " ".join(_HTML_TAG_RE.sub(" ", title).split())
        if title:
            return title[:_TITLE_MAX_LENGTH]

    return _DEFAULT_TITLE


@name_inner_event
class GuestMessage(EventBuilder):
    """
    Occurs whenever a guest bot is invoked in a chat
    (:tl:`UpdateBotGuestChatQuery`), or whenever a message posted by a guest
    bot arrives (a message with ``guestchat_via_from`` set).

    Guest bots are bots that can be queried by ``@username`` from any
    non-secret chat, group or supergroup, even if they are not members of it.
    See https://core.telegram.org/api/bots/guest-mode for the details.

    The event can be built from two different updates, and both of them
    expose the same "triggering" message:

    - :tl:`UpdateBotGuestChatQuery` (what a bot account receives). The bot
      answers it with `messages.setBotGuestChatResult
      <telethon.tl.functions.messages.SetBotGuestChatResultRequest>`, which is
      what `Event.reply` and `Event.rich_reply` do for you. The query id,
      the ``qts`` and the ``reference_messages`` sent by Telegram are
      available in the event as well.

    - A new message posted by a guest bot (``message.guestchat_via_from`` is
      set). This is what userbots receive, and `Event.reply` /
      `Event.rich_reply` simply send a normal (rich) message to the chat.

    Args:
        chats (`entity`, optional):
            May be one or more entities (username/peer/etc.), preferably IDs.
            By default, only matching chats will be handled.

        blacklist_chats (`bool`, optional):
            Whether to treat the chats as a blacklist instead of
            as a whitelist (default).

        from_users (`entity`, optional):
            Filters by the *sender* of the message that triggered the guest
            bot (or of the message posted by it).

        pattern (`str`, `callable`, `Pattern`, optional):
            If set, only messages matching this pattern will be handled.
            You can specify a regex-like string which will be matched
            against the message text, a callable function that returns `True`
            if a message is acceptable, or a compiled regex pattern.

    Example
        .. code-block:: python

            from telethon import events

            @bot.on(events.GuestMessage)
            async def handler(event):
                # Answer the guest query, the bot posts this into the chat
                await event.reply(f'Hello, {event.text}!')

                # A rich message can be sent with rich_reply
                await event.rich_reply('<h1>Hello!</h1><p>Rich body</p>')

            @client.on(events.GuestMessage(pattern='(?i)guest'))
            async def userbot_handler(event):
                # Guest bot messages are regular messages, reply to them
                print(event.guestchat_via_from, event.text)
                await event.reply('Got it')
    """

    def __init__(
        self,
        chats=None,
        *,
        blacklist_chats=False,
        func=None,
        from_users=None,
        pattern=None,
    ):
        super().__init__(chats, blacklist_chats=blacklist_chats, func=func)
        self.from_users = from_users
        if isinstance(pattern, str):
            self.pattern = re.compile(pattern).match
        elif not pattern or callable(pattern):
            self.pattern = pattern
        elif hasattr(pattern, "match") and callable(pattern.match):
            self.pattern = pattern.match
        else:
            raise TypeError("Invalid pattern type given")

        # Should we short-circuit? E.g. perform no check at all
        self._no_check = all(
            x is None
            for x in (
                self.chats,
                self.from_users,
                self.pattern,
                self.func,
            )
        )

    async def _resolve(self, client):
        await super()._resolve(client)
        self.from_users = await _into_id_set(client, self.from_users)

    @classmethod
    def build(cls, update, others=None, self_id=None):
        if isinstance(update, types.UpdateBotGuestChatQuery):
            if not isinstance(update.message, types.Message):
                return  # Nothing to reply to
            return cls.Event(update.message, query=update)

        if isinstance(update, (types.UpdateNewMessage, types.UpdateNewChannelMessage)):
            if not isinstance(update.message, types.Message):
                return
            if not update.message.guestchat_via_from:
                return  # Not posted by a guest bot
            return cls.Event(update.message)

    def filter(self, event):
        if self._no_check:
            return event

        if self.from_users is not None:
            if event.message.sender_id not in self.from_users:
                return

        if self.pattern:
            match = self.pattern(event.message.raw_text or "")
            if not match:
                return
            event.pattern_match = match

        return super().filter(event)

    class Event(EventCommon):
        """
        Represents a guest bot query or a message posted by a guest bot.

        This event can be treated to all effects as a `Message
        <telethon.tl.custom.message.Message>`: any attribute the underlying
        message has (``text``, ``sender_id``, ``media``, …) is accessible
        directly on the event.

        Members:
            message (`Message <telethon.tl.custom.message.Message>`):
                The message that triggered the guest bot, or the message
                posted by the guest bot.

            query (:tl:`UpdateBotGuestChatQuery`, optional):
                The original update, when the event was built from a guest
                bot query. `None` for messages posted by a guest bot.

            reference_messages (`list`, optional):
                Extra context messages referenced by the triggering message
                (for example, replied-to messages), only sent with guest bot
                queries.

            pattern_match (`obj`):
                The resulting object from calling the passed ``pattern``
                function, when the event builder was given a ``pattern``.

            guestchat_via_from (:tl:`Peer`, optional):
                The peer that invoked the guest bot, as set by Telegram on
                the messages posted by guest bots. `None` for the message
                that triggered the query.
        """

        def __init__(self, message, query=None):
            self.__dict__["_init"] = False
            super().__init__(
                chat_peer=message.peer_id, msg_id=message.id, broadcast=bool(message.post)
            )

            self.message = message
            self.query = query
            self.reference_messages = list(query.reference_messages or ()) if query else []
            self.pattern_match = None
            self._answered = False

        def _set_client(self, client):
            super()._set_client(client)
            self.message._finish_init(client, self._entities, None)
            for reference in self.reference_messages:
                if hasattr(reference, "_finish_init"):
                    reference._finish_init(client, self._entities, None)
            self.__dict__["_init"] = True  # No new attributes can be set

        def __getattr__(self, item):
            # `message` and `_init` must never be delegated, otherwise
            # accessing them would recurse into this very method.
            if item in ("message", "_init"):
                raise AttributeError(item)
            return getattr(self.message, item)

        def __setattr__(self, name, value):
            if not self.__dict__["_init"] or name in self.__dict__:
                self.__dict__[name] = value
            else:
                setattr(self.message, name, value)

        @property
        def is_query(self):
            """
            `True` if this event was built from a guest bot query
            (:tl:`UpdateBotGuestChatQuery`), that is, if the event should be
            answered with `messages.setBotGuestChatResult`.
            """
            return self.query is not None

        @property
        def query_id(self):
            """
            The unique identifier of the guest bot query, to be passed back
            when answering it. `None` if this is not a query.
            """
            return self.query.query_id if self.query else None

        @property
        def qts(self):
            """
            The ``qts`` of the guest bot query, if any.
            """
            return self.query.qts if self.query else None

        @property
        def text(self):
            """
            The text of the message, formatted as markdown.
            """
            return self.message.text

        @property
        def guestchat_via_from(self):
            """
            The peer that invoked the guest bot, if Telegram set it on the
            message (messages *posted* by guest bots).
            """
            return self.message.guestchat_via_from

        def _referenced_reply(self):
            reply_to = self.message.reply_to
            reply_id = getattr(reply_to, "reply_to_msg_id", None)
            if reply_id is None:
                return None
            return next(
                (m for m in self.reference_messages if m.id == reply_id), None
            )

        async def get_reply_message(self):
            """
            The message being replied to, or `None`.

            For guest bot queries it is taken from ``reference_messages``,
            without requests (the bot may not be a member of the chat).
            """
            if self.is_query:
                return self._referenced_reply()
            return await self.message.get_reply_message()

        @property
        def reply_text(self):
            """
            Raw text of the replied-to message found in
            ``reference_messages``, or `None`.
            """
            reply = self._referenced_reply()
            return getattr(reply, "raw_text", None)

        @property
        def reply_file(self):
            """
            `File <telethon.tl.custom.file.File>` of the replied-to message
            found in ``reference_messages``, or `None`.
            """
            reply = self._referenced_reply()
            return getattr(reply, "file", None)

        def get_context(self):
            """All ``reference_messages``, oldest first."""
            return sorted(self.reference_messages, key=lambda m: m.id)

        @property
        def args(self):
            """
            The text without the bot's ``@username``: a leading mention, or
            otherwise the first mention of a ``...bot`` username.
            """
            text = self.message.raw_text or ""
            stripped, count = re.subn(r"^\s*@\w+", "", text)
            if not count:
                stripped = re.sub(r"(?i)(?<!\S)@\w*bot\b[ \t]*", "", text, count=1)
            return stripped.strip()

        async def answer_file(self, file, caption=None, *, title=None, **kwargs):
            """
            Replies with a file. Images are sent as photos, anything else as
            a document (pass ``force_document=True`` to force it).
            """
            if not self.is_query:
                return await self._reply_to_message(
                    caption or "", file=file, **kwargs
                )

            if utils.is_image(file) and not kwargs.get("force_document"):
                kwargs.pop("force_document", None)
                result = self.builder.photo(file, text=caption or "", **kwargs)
            else:
                result = self.builder.document(
                    file, title or _default_title(caption), text=caption or "", **kwargs
                )
            return await self.answer(result)

        @property
        def builder(self):
            """
            Returns a new `InlineBuilder
            <telethon.tl.custom.inlinebuilder.InlineBuilder>` instance, which
            you can use to create the :tl:`InputBotInlineResult` to answer a
            guest bot query with.
            """
            return custom.InlineBuilder(self._client)

        async def answer(self, result=None, *, title=None, **kwargs):
            """
            Answers the guest bot query, which makes the bot post the given
            message into the chat where it was invoked.

            Args:
                result (:tl:`InputBotInlineResult`, optional):
                    An already-built result to post. You can create one with
                    `builder`, and it may be a coroutine.

                title (`str`, optional):
                    The title of the result, if ``result`` was not given.
                    Telegram rejects empty titles
                    (`ArticleTitleEmptyError`), so when it's not given it is
                    derived from the message text (trimmed to 64
                    characters), falling back to ``'Guest message'``.

                kwargs:
                    Any other argument is forwarded to `InlineBuilder.article
                    <telethon.tl.custom.inlinebuilder.InlineBuilder.article>`,
                    for example ``text``, ``parse_mode``, ``buttons``,
                    ``rich_text`` or ``rich_message``.

            Returns:
                The posted `Message <telethon.tl.custom.message.Message>`
                (which knows its ``_inline_msg_id``, so ``edit`` and
                ``edit_rich`` work on it), the raw :tl:`InputBotInlineMessageID`
                if it could not be wrapped, or `None` if the query was
                already answered.

            Example
                .. code-block:: python

                    @bot.on(events.GuestMessage)
                    async def handler(event):
                        message = await event.answer(event.builder.photo('photo.jpg'))
                        await message.edit('New caption')
            """
            if not self.is_query:
                raise RuntimeError(
                    'This GuestMessage is a message posted by a guest bot, not a '
                    'query. Use reply()/rich_reply() to send a message instead.'
                )

            if self._answered:
                return

            if result is None:
                if title is None:
                    title = _default_title(
                        kwargs.get("text"),
                        kwargs.get("rich_text"),
                        kwargs.get("rich_message"),
                    )
                result = self.builder.article(title, **kwargs)
            if inspect.isawaitable(result):
                result = await result

            self._answered = True
            inline_id = await self._client(
                functions.messages.SetBotGuestChatResultRequest(
                    query_id=self.query_id,
                    result=result,
                )
            )
            return self._posted_message(inline_id, result)

        def _posted_message(self, inline_id, result):
            """
            Turns the :tl:`InputBotInlineMessageID` returned by
            `messages.setBotGuestChatResult` into a `Message
            <telethon.tl.custom.message.Message>`, so the posted message can be
            edited or deleted right away. Media is not resolved locally (Telegram
            sends it in a follow-up update), but the message text is.
            """
            if not isinstance(
                inline_id, (types.InputBotInlineMessageID, types.InputBotInlineMessageID64)
            ):
                return inline_id

            sent = getattr(result, "send_message", None)
            message = types.Message(
                id=inline_id.id,
                peer_id=self.message.peer_id,
                date=datetime.datetime.now(),
                message=getattr(sent, "message", None) or "",
                entities=getattr(sent, "entities", None) or [],
                reply_to=types.MessageReplyHeader(reply_to_msg_id=self.message.id),
                reply_markup=getattr(sent, "reply_markup", None),
            )
            # `Message.edit`/`Message.edit_rich` use it to know they must edit
            # the message through its inline id instead of the chat.
            message._inline_msg_id = inline_id
            message._finish_init(self._client, self._entities, self._input_chat)
            return message

        async def reply(self, text="", *, ephemeral=False, receiver=None, **kwargs):
            """
            Replies to the message.

            For guest bot queries, this makes the bot post ``text`` into the
            chat (the only thing a guest bot may do), by answering the query
            with `messages.setBotGuestChatResult
            <telethon.tl.functions.messages.SetBotGuestChatResultRequest>`.

            For messages posted by a guest bot, this is a normal reply to
            that message.

            Args:
                text (`str`):
                    The text of the message.

                ephemeral (`bool`, optional):
                    If ``True``, sends an ephemeral reply visible only to the
                    recipient (using `ephemeral_reply`).

                receiver (`entity`, optional):
                    Target recipient when ``ephemeral=True``.

                kwargs:
                    `parse_mode`, `buttons`, `link_preview`, `title` for
                    guest bot queries, or any argument accepted by
                    `client.send_message
                    <telethon.client.messages.MessageMethods.send_message>`
                    for messages posted by a guest bot.

                The result title defaults to the text of the message, since
                Telegram does not accept empty titles for guest results.

            Returns:
                For queries, the posted `Message
                <telethon.tl.custom.message.Message>` (so it can be edited or
                deleted right away), otherwise whatever `client.send_message`
                returned.

            Example
                .. code-block:: python

                    @bot.on(events.GuestMessage)
                    async def handler(event):
                        message = await event.reply(
                            'Hello!', buttons=Button.url('https://example.com')
                        )
                        await message.edit('Hello! (edited)')
            """
            if ephemeral:
                return await self.ephemeral_reply(text, receiver=receiver, **kwargs)

            if self.is_query:
                return await self.answer(text=text, **kwargs)

            return await self._reply_to_message(text, **kwargs)

        async def rich_reply(
            self,
            text=None,
            *,
            html=None,
            markdown=None,
            rich_message=None,
            parse_mode=None,
            title=None,
            buttons=None,
            rtl=None,
            noautolink=None,
            files=None,
            rich_media=None,
            **kwargs,
        ):
            """
            Replies to the message with a Telegram rich message.

            For guest bot queries, this answers the query with a result
            backed by :tl:`InputBotInlineMessageRichMessage`. For messages
            posted by a guest bot, this is a normal reply with
            `client.send_rich_message
            <telethon.client.messages.MessageMethods.send_rich_message>`.

            Args:
                text (`str`, optional):
                    The message content. The format is detected
                    automatically: Rich HTML tags are parsed as HTML,
                    Markdown delimiters as Markdown, and plain text is sent as
                    a single paragraph (Telegram rejects rich messages
                    without blocks, `RICH_MESSAGE_EMPTY`).

                html (`str`, optional):
                    The rich message source in HTML format.

                markdown (`str`, optional):
                    The rich message source in Markdown format.

                rich_message (:tl:`InputRichMessage`, optional):
                    An already-built rich message, if you need full control
                    over the rich blocks and their files.

                parse_mode (`str`, optional):
                    Force the format of ``text``: `'html'` or `'markdown'`.

                title (`str`, optional):
                    The title of the result, only used for guest bot queries.

                buttons:
                    The inline keyboard attached to the message.

                rtl (`bool`, optional):
                    Whether Telegram should render the rich message
                    right-to-left.

                noautolink (`bool`, optional):
                    Whether Telegram should avoid automatic link detection.

                files (:list`, optional):
                    :tl:`InputRichFile` items referenced by the rich message.

                rich_media (`dict` | `list`, optional):
                    Convenience mapping/list of media converted into
                    ``files``.

            Returns:
                For queries, the posted `Message
                <telethon.tl.custom.message.Message>` (so it can be edited or
                deleted right away), otherwise whatever
                `client.send_rich_message
                <telethon.client.messages.MessageMethods.send_rich_message>`
                returned.

            Example
                .. code-block:: python

                    @bot.on(events.GuestMessage)
                    async def handler(event):
                        # plain text, `**bold**`, or Rich HTML — all work
                        message = await event.rich_reply('Hello!')
                        await event.rich_reply('**Bold** body')
                        await event.rich_reply('<h1>Title</h1><p><b>Rich</b></p>')

                        await message.rich_edit('<h1>Updated</h1>')
            """
            if html is not None and markdown is not None:
                raise ValueError("Cannot set both html and markdown")

            if text is not None:
                if html is not None or markdown is not None or rich_message is not None:
                    raise ValueError(
                        "Cannot set both text and html/markdown/rich_message"
                    )

                html, markdown = self._detect_rich_format(text, parse_mode)

            if self.is_query:
                rich_text = html if html is not None else markdown
                parse_mode = "html" if html is not None else "markdown"

                return await self.answer(
                    title=title,
                    rich_text=rich_text,
                    rich_parse_mode=parse_mode,
                    rich_message=rich_message,
                    rich_rtl=rtl,
                    rich_noautolink=noautolink,
                    rich_files=files,
                    rich_media=rich_media,
                    buttons=buttons,
                    **kwargs,
                )

            return await self._rich_reply_to_message(
                html=html,
                markdown=markdown,
                rich_message=rich_message,
                rich_media=rich_media,
                buttons=buttons,
                rtl=rtl,
                noautolink=noautolink,
                files=files,
                **kwargs,
            )

        def _detect_rich_format(self, text, parse_mode=None):
            """
            Returns the ``(html, markdown)`` pair for a source string,
            detecting the format the same way `client.parse_mode` does.
            """
            if not isinstance(text, str):
                raise TypeError("Rich message text must be a string")

            if parse_mode is not None:
                mode = str(parse_mode).lower()
                if mode in ("html", "htm"):
                    return text, None
                if mode in ("markdown", "md"):
                    return None, text
                if mode in ("none", "text", ""):
                    return f"<p>{escape(text)}</p>", None
                raise ValueError("parse_mode must be 'html', 'markdown' or None")

            if _looks_like_html(text):
                return text, None

            if _looks_like_markdown(text):
                return None, text

            # Plain text: wrap it, Telegram rejects rich messages with no
            # blocks (`RICH_MESSAGE_EMPTY`).
            return f"<p>{escape(text)}</p>", None

        async def reply_rich(self, *args, **kwargs):
            """
            Alias for `rich_reply`.
            """
            return await self.rich_reply(*args, **kwargs)

        async def ephemeral_reply(self, text, *, receiver=None, **kwargs):
            """
            Replies to the event with an ephemeral message, visible only to
            ``receiver`` (by default, the user who invoked the guest bot or sent the message).

            Args:
                text (`str`):
                    Text of the ephemeral message.
                receiver (`entity`, optional):
                    The user who will see the message. Defaults to
                    ``self.guestchat_via_from`` or ``self.sender_id``.
                **kwargs:
                    Forwarded to `client.send_ephemeral_message
                    <telethon.client.messages.MessageMethods.send_ephemeral_message>`.

            Returns:
                The sent ephemeral `Message <telethon.tl.custom.message.Message>`.
            """
            target_receiver = receiver
            if target_receiver is None:
                if self.guestchat_via_from:
                    target_receiver = self.guestchat_via_from
                elif self.sender_id:
                    target_receiver = self.sender_id
                elif getattr(self.message, "from_id", None):
                    target_receiver = self.message.from_id

            kwargs.setdefault("reply_to", self.message.id)
            return await self._client.send_ephemeral_message(
                await self.get_input_chat(),
                target_receiver,
                text,
                **kwargs,
            )

        async def reply_ephemeral(self, *args, **kwargs):
            """
            Alias for `ephemeral_reply`.
            """
            return await self.ephemeral_reply(*args, **kwargs)

        async def respond(self, text="", **kwargs):
            """
            Same as `reply`, but the message is not sent as a reply to the
            message that triggered the guest bot.

            Only makes sense for messages posted by a guest bot; for guest
            bot queries the result is always posted as a reply.
            """
            if self.is_query:
                return await self.reply(text, **kwargs)

            return await self._reply_to_message(text, reply=False, **kwargs)

        async def rich_respond(
            self, text=None, *, html=None, markdown=None, rich_message=None, **kwargs
        ):
            """
            Same as `rich_reply`, but the rich message is not sent as a reply
            to the message that triggered the guest bot.
            """
            if text is not None:
                if html is not None or markdown is not None or rich_message is not None:
                    raise ValueError(
                        "Cannot set both text and html/markdown/rich_message"
                    )

                html, markdown = self._detect_rich_format(
                    text, kwargs.pop("parse_mode", None)
                )

            if self.is_query:
                return await self.rich_reply(
                    html=html,
                    markdown=markdown,
                    rich_message=rich_message,
                    **kwargs,
                )

            return await self._rich_reply_to_message(
                html=html,
                markdown=markdown,
                rich_message=rich_message,
                reply=False,
                **kwargs,
            )

        async def _reply_to_message(self, text, reply=True, **kwargs):
            """Normal message to the chat of a message posted by a guest bot."""
            kwargs.pop("title", None)
            if reply:
                kwargs.setdefault("reply_to", self.message.id)
            return await self._client.send_message(
                await self.get_input_chat(), text, **kwargs
            )

        async def _rich_reply_to_message(
            self,
            html=None,
            markdown=None,
            rich_message=None,
            rich_media=None,
            files=None,
            reply=True,
            **kwargs,
        ):
            """Normal rich message to the chat of a message posted by a guest bot."""
            kwargs.pop("title", None)

            if rich_media is not None:
                # `send_rich_message` only takes rich files, so reuse the
                # inline builder to turn `rich_media` into them.
                rich_text, files = await custom.InlineBuilder(
                    self._client
                )._normalize_rich_media_for_message(
                    rich_media=rich_media,
                    rich_files=files,
                    rich_text=html if html is not None else markdown,
                )
                if html is not None:
                    html = rich_text
                else:
                    markdown = rich_text

            if reply:
                kwargs.setdefault("reply_to", self.message.id)

            return await self._client.send_rich_message(
                await self.get_input_chat(),
                html=html,
                markdown=markdown,
                rich_message=rich_message,
                files=files,
                **kwargs,
            )