import asyncio
from datetime import datetime
from unittest import mock

from telethon import TelegramClient, events
from telethon.extensions import richparser
from telethon.sessions import MemorySession
from telethon.tl import functions, types


def _message(html, client=None):
    blocks = richparser.html_to_input_rich_message(html).blocks
    message = types.Message(1, types.PeerUser(1), datetime.now(), '',
                            rich_message=types.RichMessage(blocks, [], []))
    message._client = client
    message._input_chat = types.InputPeerUser(1, 2)
    return message


HTML = (
    '<p>.cmd <a href="https://x.y">link</a> <tg-emoji emoji-id="5">x</tg-emoji></p>'
    '<pre><code class="language-python">print(1)</code></pre>'
    '<table><tr><td>a</td><td><b>b</b></td></tr></table>'
    '<p><tg-pill>v1</tg-pill><tg-button type="copy_text" text="hi">copy</tg-button></p>'
    '<tg-button-row><tg-button type="callback_data" data="d">go</tg-button></tg-button-row>'
)


def test_content_helpers():
    message = _message(HTML, client=mock.Mock())
    assert message.links == ['https://x.y']
    assert message.custom_emojis == [5]
    assert message.code_blocks == [('print(1)', 'python')]
    assert message.tables == [[['a', 'b']]]
    assert [b.text for b in message.rich_buttons] == ['copy', 'go']
    assert asyncio.run(message.click_rich(text='copy')) == 'hi'
    assert asyncio.run(message.click_rich(5)) is None


def test_pattern_matches_rich_message():
    builder = events.NewMessage(pattern=r'\.cmd')
    builder.resolved = True
    assert builder.filter(events.NewMessage.Event(_message(HTML))) is not None


def test_send_message_copies_rich_message():
    client = TelegramClient(MemorySession(), 1, 'x')
    sent = []

    async def call(self, request, *args, **kwargs):
        sent.append(request)
        return types.UpdateShortSentMessage(2, 0, 0, datetime.now())

    async def run():
        with mock.patch.object(TelegramClient, '__call__', call):
            await client.send_message(types.InputPeerUser(1, 2), _message(HTML))

    asyncio.run(run())
    request = sent[0]
    assert isinstance(request, functions.messages.SendMessageRequest)
    assert isinstance(request.rich_message, types.InputRichMessage)
    assert bytes(request)
