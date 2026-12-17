"""Inline rich buttons ("pills") and RichMessage -> HTML -> parse -> HTML stability."""
import pytest

from telethon.extensions import richparser
from telethon.tl import types as tl

P = tl.TextPlain


def button(text, button_type, style=None):
    return tl.TextButton(text, button_type, style=style)


def message(*blocks):
    return tl.RichMessage(list(blocks), [], [])


def copy_button(value):
    emoji = tl.TextCustomEmoji(6021445064096486884, '💾')
    return button(emoji, tl.InlineButtonTypeCopy(value))


def test_inline_button_in_paragraph_becomes_text_button():
    parsed = richparser.html_to_input_rich_message(
        '<p>Mod <tg-button type="disabled">v1.3.0</tg-button> '
        '<tg-button type="disabled" style="success">external</tg-button></p>'
    )
    texts = parsed.blocks[0].text.texts
    assert isinstance(texts[1], tl.TextButton)
    assert isinstance(texts[1].type, tl.InlineButtonTypeDisabled)
    assert texts[1].style is None
    assert texts[3].style.bg_success is True
    bytes(parsed)  # must serialize


def test_inline_button_keeps_nested_formatting_and_click_types():
    parsed = richparser.html_to_input_rich_message(
        '<p><tg-button type="copy_text" text=".cmd"><b>copy</b></tg-button>'
        '<tg-button type="callback_data" data="a:1" style="danger">go</tg-button></p>'
    )
    copy, callback = parsed.blocks[0].text.texts
    assert isinstance(copy.text, tl.TextBold)
    assert copy.type.copy_text == '.cmd'
    assert callback.type.data == b'a:1' and callback.style.bg_danger is True


def test_badge_and_pill_aliases_are_disabled_inline_buttons():
    html = '<p><tg-badge style="danger">new</tg-badge> <tg-pill>x</tg-pill></p>'
    blocks = richparser.parse_rich_html(html)
    assert richparser.render_rich_html(blocks) == (
        '<p><tg-button type="disabled" style="danger">new</tg-button> '
        '<tg-button type="disabled">x</tg-button></p>'
    )


def test_nested_buttons_keep_text_but_not_the_inner_button():
    html = richparser.render_rich_html(richparser.parse_rich_html(
        '<p><tg-button type="url" url="https://a.b">'
        '<tg-button type="disabled">in</tg-button> out</tg-button></p>'
    ))
    assert html == '<p><tg-button type="url" url="https://a.b">in out</tg-button></p>'


def test_button_attributes_are_canonical():
    html = richparser.render_rich_html(richparser.parse_rich_html(
        '<tg-button-row><tg-button style="PRIMARY" copy-text="x" type="copy_text">c</tg-button>'
        '<tg-button type="callback_data" data-base64="YTox" requires-password>p</tg-button>'
        '<tg-button type="login_url" fwd-text="F" url="https://l" button-id="2">l</tg-button>'
        '</tg-button-row>'
    ))
    assert html == (
        '<tg-button-row>'
        '<tg-button type="copy_text" text="x" style="primary">c</tg-button>'
        '<tg-button type="callback_data" data="a:1" requires-password="true">p</tg-button>'
        '<tg-button type="login_url" url="https://l" button-id="2" forward-text="F">l</tg-button>'
        '</tg-button-row>'
    )


def test_pretty_printed_html_does_not_leak_layout_whitespace():
    html = richparser.render_rich_html(richparser.parse_rich_html(
        '<details open>\n  <summary>S</summary>\n  <ul>\n    <li>a</li>\n  </ul>\n'
        '  <table>\n<tr><td>1</td></tr>\n</table>\n</details>'
    ))
    assert html == (
        '<details open><summary>S</summary><ul><li>a</li></ul>'
        '<table><tr><td>1</td></tr></table></details>'
    )


def test_collapsed_blockquote_maps_to_expandable():
    html = richparser.rich_message_to_html(
        message(tl.PageBlockBlockquote(P('q'), tl.TextEmpty(), collapsed=True))
    )
    assert html == '<blockquote expandable="true">q</blockquote>'
    parsed = richparser.html_to_input_rich_message(html)
    assert parsed.blocks[0].collapsed is True

CASES = {
    'pasted_sample': message(
        tl.PageBlockPhoto(5878826560914132586, tl.PageCaption(tl.TextEmpty(), tl.TextEmpty()), spoiler=False),
        tl.PageBlockParagraph(tl.TextConcat([
            tl.TextCustomEmoji(6024065724291488135, '🧩'), P(' '),
            tl.TextBold(P('ComfyImageGen')), P(' '),
            button(P('v1.3.0'), tl.InlineButtonTypeDisabled()), P(' '),
            button(P('external'), tl.InlineButtonTypeDisabled(), tl.RichButtonStyle(bg_success=True)),
        ])),
        tl.PageBlockBlockquote(P('Image generation'), tl.TextEmpty(), collapsed=False),
        tl.PageBlockDetails([tl.PageBlockParagraph(tl.TextConcat([
            tl.TextFixed(P('.chelp')), P(' - help '), copy_button('.chelp'), P('\n'),
            tl.TextFixed(P('.comfy')), P(' '), tl.TextItalic(P('[prompt]')), P(' '), copy_button('.comfy'),
        ]))], P('Commands'), open=True),
    ),
    'button_kinds': message(tl.PageBlockParagraph(tl.TextConcat([
        button(P('a'), tl.InlineButtonTypeUrl('https://x.y/?a=1&b=2'), tl.RichButtonStyle(bg_primary=True)),
        button(tl.TextBold(P('b')), tl.InlineButtonTypeCallback(b'cb:1'), tl.RichButtonStyle(bg_danger=True)),
        button(P('c'), tl.InlineButtonTypeSwitchInline('q', same_peer=True), tl.RichButtonStyle(link=True)),
        button(P('d'), tl.InlineButtonTypeUserProfile(123)),
        button(P('e'), tl.InlineButtonTypeWebView('https://w.app')),
        button(P('<&>'), tl.InlineButtonTypeCopy('a"b<c>')),
        button(P('bytes'), tl.InlineButtonTypeCallback(b'\xff\x00', requires_password=True)),
        button(P('login'), tl.InlineButtonTypeUrlAuth(url='https://l.in', button_id=3, fwd_text='Fwd')),
        button(P('chosen'), tl.InlineButtonTypeSwitchInline(
            'q', peer_types=[tl.InlineQueryPeerTypePM(), tl.InlineQueryPeerTypeBroadcast()])),
        button(P('unsafe'), tl.InlineButtonTypeUrl('javascript:alert(1)')),
    ]))),
    'button_row': message(tl.PageBlockButtonRow(
        [tl.PageButton(P('Row'), tl.InlineButtonTypeCallback(b'row'), tl.RichButtonStyle(bg_danger=True))],
        align_right=True)),
    'media_and_captions': message(
        tl.PageBlockPhoto(1, tl.PageCaption(P('Cap'), P('credit')), spoiler=True),
        tl.PageBlockUnsupported()),
    'code': message(
        tl.PageBlockPreformatted(tl.TextBold(P('plain <x>')), ''),
        tl.PageBlockPreformatted(P('a<b'), 'python'),
        tl.PageBlockParagraph(tl.TextFixed(tl.TextBold(P('a'))))),
    'quotes_and_titles': message(
        tl.PageBlockBlockquoteBlocks(
            [tl.PageBlockParagraph(P('a')), tl.PageBlockParagraph(tl.TextBold(P('b')))], P('src')),
        tl.PageBlockDetails([tl.PageBlockParagraph(P('body'))], tl.TextBold(P('S'))),
        tl.PageBlockTable(tl.TextBold(P('Title')), [tl.PageTableRow([
            tl.PageTableCell(header=True, text=P('h'), align_center=True),
            tl.PageTableCell(text=tl.TextBold(P('c')), colspan=2, align_right=True)])], bordered=True)),
    'lists_dividers': message(
        tl.PageBlockOrderedList([tl.PageListOrderedItemText(P('one'), num='1')]),
        tl.PageBlockDivider(), tl.PageBlockAnchor('top'), tl.PageBlockHeading2(P('H')),
        tl.PageBlockFooter(P('f'))),
    'emoji_and_diff': message(tl.PageBlockParagraph(tl.TextConcat([
        tl.TextCustomEmoji(5, ''), tl.TextDiff(P('new'), P('old'))]))),
}


@pytest.mark.parametrize('name', sorted(CASES))
def test_rich_message_html_is_a_parser_fixpoint(name):
    html = richparser.rich_message_to_html(CASES[name])

    assert richparser.render_rich_html(richparser.parse_rich_html(html)) == html

    rebuilt = tl.RichMessage(richparser.html_to_tl_blocks(html), [], [])
    again = richparser.rich_message_to_html(rebuilt)
    assert again == html
    assert richparser.rich_message_to_html(
        tl.RichMessage(richparser.html_to_tl_blocks(again), [], [])
    ) == html


def test_rich_message_to_html_keeps_inline_buttons():
    html = richparser.rich_message_to_html(CASES['pasted_sample'])
    assert '<tg-button type="disabled">v1.3.0</tg-button>' in html
    assert '<tg-button type="disabled" style="success">external</tg-button>' in html
    assert '<tg-button type="copy_text" text=".chelp">' in html


def test_details_roundtrip_preserves_nested_tl_blocks():
    empty = tl.TextEmpty()
    no_caption = tl.PageCaption(empty, empty)
    details = tl.PageBlockDetails([
        tl.PageBlockPhoto(10, tl.PageCaption(empty, tl.TextItalic(P("credit"))),
                          spoiler=True, url="https://example.org/?a=1&b=2", webpage_id=20),
        tl.PageBlockButtonRow([
            tl.PageButton(tl.TextBold(P("row")), tl.InlineButtonTypeCallback(b"row")),
        ], align_right=True),
        tl.PageBlockDetails([
            tl.PageBlockVideo(11, no_caption, autoplay=True, loop=True, spoiler=True),
            tl.PageBlockAudio(12, no_caption),
            tl.PageBlockDocument(13, tl.PageCaption(P("document"), empty)),
            tl.PageBlockMap(tl.GeoPoint(12.5, 41.5, 20, accuracy_radius=5),
                            10, 480, 320, no_caption),
            tl.PageBlockBlockquoteBlocks([
                tl.PageBlockParagraph(P("first")), tl.PageBlockParagraph(tl.TextBold(P("second"))),
            ], P("source")),
            tl.PageBlockTable(tl.TextItalic(P("Table")), [tl.PageTableRow([
                tl.PageTableCell(text=P("cell")),
            ])], compact=True),
            tl.PageBlockThinking(tl.TextBold(P("thinking"))),
            tl.PageBlockCollage([tl.PageBlockPhoto(14, no_caption),
                                 tl.PageBlockVideo(15, no_caption)],
                                tl.PageCaption(tl.TextBold(P("Gallery")), empty)),
            tl.PageBlockSlideshow([tl.PageBlockPhoto(16, no_caption)], no_caption),
        ], P("More")),
    ], tl.TextConcat([
        tl.TextBold(P("Commands")), P(" "),
        button(tl.TextItalic(P("Copy")), tl.InlineButtonTypeCopy(".help"),
               tl.RichButtonStyle(bg_success=True)),
    ]), open=True)

    html = richparser.rich_message_to_html(message(details))
    assert html.startswith(
        "<details open><summary><b>Commands</b> "
        "<tg-button type=\"copy_text\" text=\".help\" style=\"success\"><i>Copy</i></tg-button></summary>"
    )
    assert "<tg-button-row align=\"right\">" in html
    assert richparser.render_rich_html(richparser.parse_rich_html(html)) == html
    rebuilt = richparser.html_to_input_rich_message(html)
    assert [bytes(block) for block in rebuilt.blocks] == [bytes(details)]
    assert richparser.rich_message_to_html(rebuilt) == html
    assert bytes(rebuilt)


def test_malformed_details_keeps_blocks_and_inline_runs_in_order():
    block, = richparser.html_to_tl_blocks(
        "<details><summary><tg-pill><b>S</b></tg-pill></summary>"
        "<p>before<img src=\"tg://photo?id=10\">after</p>"
        "<tg-button-row align=\"center\"><tg-button type=\"disabled\">row"
    )
    assert isinstance(block.title, tl.TextButton)
    assert isinstance(block.title.text, tl.TextBold)
    before, photo, after, row = block.blocks
    assert before.text.text == "before"
    assert photo.photo_id == 10
    assert after.text.text == "after"
    assert row.align_center is True
    assert isinstance(row.buttons[0], tl.PageButton)


def test_details_ignores_invalid_urls_and_coordinates():
    block, = richparser.html_to_tl_blocks(
        "<details><summary><a href=\"http://[\">Title</a></summary>"
        "<img src=\"javascript:bad\"><tg-map lat=\"nan\" long=\"0\"/>"
        "<img src=\"tg://photo?id=2\" data-url=\"javascript:bad\" data-webpage-id=\"3\">"
        "<img src=\"tg://photo?id=9223372036854775808\">"
        "<img src=\"https://example.org/photo.jpg\"></details>"
    )
    photo, oversized, external = block.blocks
    assert block.title.text == "Title"
    assert photo.photo_id == 2 and photo.url is None and photo.webpage_id is None
    assert isinstance(oversized, tl.PageBlockUnsupported)
    assert isinstance(external, tl.PageBlockUnsupported)


def test_button_aliases_are_rewritten_for_server_side_html():
    source = (
        '<tg-document src="tg://document?id=f"/>'
        '<tg-pill style="success">a</tg-pill><TG-BADGE data-type="x">b</TG-BADGE>'
        '<tg-pill type="url" url="https://a.b/?q=>">c</tg-pill><tg-pill/>'
        '<!-- <tg-pill> --><a href="<tg-pill>">d</a>'
    )
    assert richparser.normalize_button_aliases(source) == (
        '<tg-document src="tg://document?id=f"/>'
        '<tg-button type="disabled" style="success">a</tg-button>'
        '<tg-button type="disabled" data-type="x">b</tg-button>'
        '<tg-button type="url" url="https://a.b/?q=>">c</tg-button>'
        '<tg-button type="disabled"></tg-button>'
        '<!-- <tg-pill> --><a href="<tg-pill>">d</a>'
    )
