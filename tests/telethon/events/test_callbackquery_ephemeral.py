import asyncio
from unittest import mock

from telethon import TelegramClient, events
from telethon.tl import types, functions


def make_event(update, client):
    event = events.CallbackQuery.build(update)
    event._client = client
    event._chat = event._sender = None
    event._input_chat = types.InputPeerChannel(1, 2)
    event._input_sender = types.InputPeerUser(3, 4)
    return event


def make_client(result):
    client = mock.AsyncMock()
    client.return_value = result
    for name in ('send_ephemeral_message', 'send_rich_ephemeral_message', 'edit_ephemeral_message', 'delete_ephemeral_message'):
        setattr(client, name, getattr(TelegramClient, name).__get__(client))
    client.get_input_entity = mock.AsyncMock(side_effect=lambda x: x)
    client._parse_message_text = mock.AsyncMock(side_effect=lambda t, m: (t, []))
    client._rich_message_unsupported = TelegramClient._rich_message_unsupported
    client._build_input_rich_message = TelegramClient._build_input_rich_message
    client.build_reply_markup = mock.Mock(return_value=None)
    return client


def requests(client):
    return [c.args[0] for c in client.call_args_list]


def sent_result():
    message = types.EphemeralMessage(
        id=9, from_id=types.PeerUser(5), receiver_id=3, date=None, message='hi')
    return message, types.Updates(
        [types.UpdateNewEphemeralMessage(message)], [], [], None, 0)


def test_answer_ephemeral_sends_query_id_and_returns_message():
    message, result = sent_result()
    client = make_client(result)
    event = make_event(types.UpdateBotCallbackQuery(
        query_id=7, user_id=3, peer=types.PeerChannel(1), msg_id=8, chat_instance=1), client)

    assert asyncio.run(event.answer_ephemeral('hi')) is message
    send, answer = requests(client)
    assert send.query_id == 7
    assert isinstance(answer, functions.messages.SetBotCallbackAnswerRequest)


def test_rich_answer_ephemeral():
    client = make_client(sent_result()[1])
    event = make_event(types.UpdateBotCallbackQuery(
        query_id=7, user_id=3, peer=types.PeerChannel(1), msg_id=8, chat_instance=1), client)

    asyncio.run(event.rich_answer_ephemeral('<b>hi</b>'))
    assert isinstance(requests(client)[0].rich_message, types.InputRichMessage)


def test_ephemeral_button_click():
    client = make_client(sent_result()[1])
    event = make_event(types.UpdateEphemeralBotCallbackQuery(
        query_id=7, user_id=3, msg_id=8, data=b'x', message=sent_result()[0],
        peer=types.PeerChannel(1)), client)
    assert event.is_ephemeral

    async def run():
        client.loop = asyncio.get_running_loop()
        await event.reply('a')
        await event.edit('b', link_preview=False)
        await event.delete()
        await asyncio.sleep(0)

    asyncio.run(run())
    kinds = [type(r).__name__ for r in requests(client)]
    assert kinds.count('SendMessageRequest') == 1
    assert 'EditMessageRequest' in kinds and 'DeleteMessageRequest' in kinds
    assert isinstance(requests(client)[0].reply_to, types.InputReplyToEphemeralMessage)


def test_sent_message_methods():
    message, result = sent_result()
    client = make_client(result)

    async def run():
        sent = await client.send_ephemeral_message(types.InputPeerChannel(1, 2), 3, 'hi')
        await sent.edit('a')
        await sent.rich_edit('<b>b</b>')
        await sent.rich_reply('<b>c</b>')
        await sent.delete()

    message.out = True
    asyncio.run(run())
    sent = requests(client)
    assert [type(r).__name__ for r in sent[1:]] == [
        'EditMessageRequest', 'EditMessageRequest',
        'SendMessageRequest', 'DeleteMessageRequest']
    assert all(r.receiver_id == 3 for r in sent)
