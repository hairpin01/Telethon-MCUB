from datetime import datetime

from telethon.tl import types


def _message(blocks, photos=(), documents=()):
    rich = types.RichMessage(blocks, list(photos), list(documents))
    return types.Message(1, types.PeerUser(1), datetime.now(), '', rich_message=rich)


def test_rich_message_files_fill_media_properties():
    photo = types.Photo(1, 2, b'', datetime.now(), [types.PhotoSize('x', 1, 1, 9)], 2)
    doc = types.Document(3, 4, b'', datetime.now(), 'text/plain', 5, 2,
                         [types.DocumentAttributeFilename('a.txt')])
    caption = types.PageCaption(types.TextEmpty(), types.TextEmpty())
    message = _message(
        [types.PageBlockDocument(3, caption), types.PageBlockPhoto(1, caption)],
        [photo], [doc])

    assert message.media.document is doc
    assert message.file.name == 'a.txt'
    assert (message.document, message.photo) == (doc, photo)
    assert [f.media for f in message.files] == [doc, photo]
    assert message.is_file and message.is_media


def test_rich_message_without_files():
    message = _message([types.PageBlockDivider()])
    assert message.media is None and message.file is None
    assert message.files == [] and not message.is_file and not message.is_media
