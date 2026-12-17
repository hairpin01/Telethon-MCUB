import asyncio
from datetime import datetime

from telethon import events
from telethon.tl import types


def _message(id, text, reply_to=None):
    return types.Message(
        id, types.PeerUser(1), datetime.now(), text,
        reply_to=types.MessageReplyHeader(reply_to_msg_id=reply_to) if reply_to else None)


def test_guest_reply_comes_from_reference_messages():
    update = types.UpdateBotGuestChatQuery(
        1, _message(3, '@my_bot do it', reply_to=2), 0,
        reference_messages=[_message(2, 'quoted'), _message(1, 'older')])
    event = events.GuestMessage.build(update)
    assert asyncio.run(event.get_reply_message()).id == 2
    assert event.reply_text == 'quoted' and event.reply_file is None
    assert [m.id for m in event.get_context()] == [1, 2]
    assert event.args == 'do it'


def test_inline_query_helpers():
    event = events.InlineQuery.build(types.UpdateBotInlineQuery(
        1, 2, 'cmd a b', '', peer_type=types.InlineQueryPeerTypeMegagroup()))
    assert (event.command, event.args) == ('cmd', 'a b')
    assert event.is_group and not event.is_pm and not event.is_channel


def test_inline_send_event():
    update = types.UpdateBotInlineSend(2, 'cmd', 'result')
    builder = events.InlineSend(pattern='cmd')
    builder.resolved = True
    event = events.InlineSend.build(update)
    assert builder.filter(event)
    assert (event.id, event.text, event.msg_id) == ('result', 'cmd', None)
    try:
        asyncio.run(event.edit('x'))
    except ValueError:
        pass
    else:
        raise AssertionError('expected ValueError')
