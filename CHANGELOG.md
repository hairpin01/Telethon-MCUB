# Telethon-MCUB Changelog

## v1.44.10 (2027-01-01)

- **Ephemeral callback replies**: added `CallbackQuery.Event.answer_ephemeral()` and `rich_answer_ephemeral()`.

- **Buttons on ephemeral messages**: `events.CallbackQuery` now handles `UpdateEphemeralBotCallbackQuery`. For these `event.is_ephemeral` is set, and `respond`, `reply`, `edit`, `edit_rich` and `delete` work ephemerally.

- **`send_ephemeral_message`**: added `query_id` and `rich_message`, and it now returns the sent `EphemeralMessage`. `edit_ephemeral_message` accepts `rich_message`.\n\n- **`EphemeralMessage` methods**: `respond`, `reply`, `rich_respond`, `rich_reply`, `edit`, `rich_edit` and `delete`, both on the object and on `events.EphemeralMessage`. Added `send_rich_ephemeral_message`.\n\n- **Fixed**: `respond()` to an incoming ephemeral message now addresses its sender.

## v1.44.9 (2026-12-17)

- **Guest replies without requests**: `GuestMessage.Event.get_reply_message()` now takes the replied-to message of a query from `reference_messages`. Added `reply_text`, `reply_file` and `get_context()`.

- **Guest shortcuts**: added `args` (text without the bot mention) and `answer_file(file, caption=None, ...)`.

- **Inline query helpers**: added `command`, `args`, `is_pm`, `is_group`, `is_channel` and `is_self_pm` to `InlineQuery.Event`.

- **`events.InlineSend`**: new event for a picked inline result (`UpdateBotInlineSend`), with `id`, `text`, `msg_id`, `edit()` and `edit_rich()`. Needs inline feedback enabled in BotFather; `msg_id` is only present for results with inline buttons.

## v1.44.8 (2026-12-17)

- **`pattern` in rich messages**: `events.NewMessage` and `events.MessageEdited` now match `pattern` against `raw_text`, so commands sent as rich messages are caught.

- **Copying rich messages**: `send_message(chat, message)` now re-sends `rich_message` with its formatting, photos, documents, maps and mentions. A partial one (`part`) is fetched in full first.

- **Rich buttons**: added `Message.rich_buttons` (clickable buttons from button rows and inline) and `Message.click_rich(i=None, *, text=None, filter=None, data=None, password=None, open_url=None)`.

- **Content helpers**: added `Message.links`, `Message.mentions`, `Message.custom_emojis` and `Message.code_blocks` for both plain and rich messages, `Message.tables` and `Message.get_rich_entities(cls=None)` for rich ones, and `Message.download_all(directory)`.

## v1.44.7 (2026-12-17)

- **Files in received rich messages**: `Message.media` of a rich message now wraps the first file of `rich_message` (in block order) in `MessageMediaPhoto` / `MessageMediaDocument`, so `file`, `photo`, `document` and the document-based properties (`audio`, `voice`, `video`, `sticker`, ...) are filled. Added `Message.files` (a `File` for every photo and document), `Message.is_file` and `Message.is_media`. Note that `send_message(chat, message)` with such a message sends the first file through `send_file`, without rich formatting.

- **Button aliases with attached files**: `<tg-pill>` / `<tg-badge>` no longer show up as plain text when rich HTML is sent with `files` / `rich_files`. They are rewritten to `<tg-button type="disabled">` before the HTML goes to the server (`richparser.normalize_button_aliases`); an explicit `type` is kept.

## v1.44.6 (2026-11-04)

- **Ephemeral message high-level API**: added seven new methods on `TelegramClient` covering the full `ephemeral.*` MTProto namespace:
  - `send_ephemeral_message(peer, receiver, message, ...)` — send a message visible only to `receiver` inside `peer`; supports `parse_mode`, `formatting_entities`, `reply_to`, `buttons`, `random_id`, `noforwards`, `invert_media`.
  - `edit_ephemeral_message(peer, receiver, message, text, ...)` — edit a previously sent ephemeral message.
  - `delete_ephemeral_message(peer, receiver, message)` — delete a single ephemeral message for a specific user.
  - `get_welcome_messages(peer, hash=0)` — fetch the welcome-message list of a chat; returns `ephemeral.WelcomeMessages` or `ephemeral.WelcomeMessagesNotModified`.
  - `delete_welcome_message(peer, message_id)` — remove one welcome message.
  - `delete_all_welcome_messages(peer)` — clear all welcome messages from a chat.
  - `get_ephemeral_callback_answer(peer, message_id, data=None)` — retrieve the callback-query answer for an inline button on an ephemeral message.
  - `report_ephemeral_message(peer, message_id, option, message='')` — report an ephemeral message; returns `ReportResult`.
  - All methods resolve entities the same way as their `messages.*` counterparts and delegate entity resolution of `receiver` to the generated `TLRequest.resolve()`.

- **`events.EphemeralMessage`**: new event builder that fires on `UpdateNewEphemeralMessage`. Filters: `chats`, `blacklist_chats`, `from_users`, `receivers`, `incoming`, `outgoing`, `pattern`. The inner `Event` exposes `text`/`raw_text`, `sender_id`, `receiver_id`, `is_out`, `is_welcome`, `id`, and three async helpers — `respond(text, ...)`, `edit(text, ...)`, `delete()` — that call the matching high-level methods above.

- **`events.EphemeralMessageEdited`**: sibling event builder that fires on `UpdateEditEphemeralMessage`. Identical interface to `EphemeralMessage`; `event.edited` is always `True`.

- **Ephemeral replies in `events.GuestMessage`**: added `ephemeral_reply(...)` (and `reply_ephemeral(...)`) to `GuestMessage.Event` to send an ephemeral reply bound to the triggering message via `client.send_ephemeral_message`. Also added `ephemeral=True` support to `GuestMessage.Event.reply(...)`. Receiver is automatically resolved from `guestchat_via_from` or message sender/from_id.

## v1.44.5 (2026-10-23)

- **Inline rich buttons**: `<tg-button>` inside text (`<p>`, headings, list items, table cells, ...) now parses to `TextButton` and renders back, so a rounded "pill" can be used like `<mark>`: `<tg-button type="disabled" style="success">v1.3.0</tg-button>`. `type="disabled"` makes a non-clickable badge; every other button type works inline too. `<tg-badge>` / `<tg-pill>` are shortcuts for a disabled inline button. Without `type`, it is inferred (`url` -> url, `data` -> callback_data, otherwise disabled). Nested buttons keep the text of the inner one.

- **Stable Rich HTML**: `rich_message_to_html(...)` now returns canonical HTML, so `render -> parse -> render` (and `html_to_tl_blocks` + render) gives the same string. Buttons use one attribute order (`type`, attributes, `style`) and canonical names (`forward-text`, `text`, `allow-*="true"`); readable callback data is emitted as `data`, other bytes as `data-base64`. Received `TextButton` is no longer dropped. `<code>`/`<pre>` hold plain text, `<pre>` without a language has no inner `<code>`, `<hr/>` is used everywhere, fallback blocks (`[photo]`, `[map]`, ...) are wrapped in `<p>`, `PageBlockBlockquoteBlocks` joins paragraphs with a newline, `TextDiff` keeps its new text.

- **Collapsed quotes**: `PageBlockBlockquote.collapsed` <-> `<blockquote expandable="true">`.

- **Parser whitespace**: indentation between child blocks of `<details>`, `<ul>`, `<table>` and `<tg-button-row>` no longer turns into stray text.

## v1.44.4 (2026-10-07)

- **Guest bots**: added `events.GuestMessage`, which can be used with `client.on` to handle guest mode updates from https://core.telegram.org/api/bots/guest-mode. It is built both from `updateBotGuestChatQuery` (received by bot accounts) and from messages posted by guest bots (`message.guestchat_via_from`), and supports the usual `chats`, `from_users` and `pattern` filters. The event exposes `query`, `query_id`, `qts`, `reference_messages`, `is_query`, `guestchat_via_from`, `builder`, plus `reply(...)` / `respond(...)` for text and `rich_reply(...)` / `rich_respond(...)` for rich messages, which post the result into the chat with `messages.setBotGuestChatResult` for queries and send a normal (rich) message for guest bot messages. `reply_rich()` is an alias of `rich_reply()`. `answer(result)` is also available for pre-built `InputBotInlineResult` values.

- **Guest result title**: `reply()`/`rich_reply()`/`answer()` derive the result title from the message text (HTML tags stripped, trimmed to 64 characters, `Guest message` as fallback) when none is given, since Telegram rejects empty titles for guest results with `ArticleTitleEmptyError`.

- **Posted guest messages**: `reply()`/`rich_reply()`/`answer()` now return the posted `Message` built from the returned `InputBotInlineMessageID`, with `_inline_msg_id` set, so `edit()`, `edit_rich()` (and its new alias `rich_edit()`) work on it right away. `Message.edit_rich()`/`Message.rich_edit()` edit inline messages through their inline id instead of the chat, converting plain text to rich HTML when needed.

## v1.44.3 (2026-08-26)

- **Inline copy buttons**: added `Button.copy(...)` support for creating `KeyboardButtonCopy` inline buttons.

- **Unified Layer-229 keyboard buttons**: migrated custom button helpers, markup construction, and message-button inspection to the current inline/reply button wrappers.

- **Bidirectional Rich HTML**: added semantic layout, table, list, inline code, math, marked, spoiler, and nested-block Rich Message HTML round-tripping.

- **Layer-229 Rich buttons**: added `PageBlockButtonRow`/`PageButton` support with official `tg-button-row`/`tg-button` HTML, button styles and types, plus byte-safe callback data handling.

- **Rich fallbacks and builder**: added safe visible-text fallbacks for rich messages and `RichBuilder` table/button-row helpers.

## v1.44.2 (2026-07-31)

- **Inline rich articles**: `InlineBuilder.article(...)` now supports `rich_text`, `rich_parse_mode`, `rich_message`, `rich_rtl`, `rich_noautolink`, and `rich_files`, producing `InputBotInlineMessageRichMessage` results for inline mode. Added `InlineBuilder.rich_article(...)` as a shorter wrapper.

- **Inline query convenience helpers**: added `InlineQuery.Event.answer_article(...)` for one-result answers and `paginate(...)` / `answer_page(...)` for offset-based inline pagination without manual slicing.

- **Rich HTML block rendering**: extended `rich_message_to_html(...)` with media links (`tg://photo?id=...`, `tg://video?id=...`, `tg://audio?id=...`), spoiler media labels, `InputPageBlockMap`, `PageBlockUnsupported`, and checkbox list items.

- **Helper API pack**: added chainable `custom.RichText`/`custom.RichBuilder`, `rich_media` support for inline rich articles, inline aliases (`answer_text`, `answer_rich`, `answer_media`), message shortcuts (`safe_edit`, `react`, `unreact`), client shortcuts (`safe_send_message`, `send_album`), and topic shortcuts (`send_to_topic`, `reply_topic`).

- **Rich message text fallback**: `Message.text`, `Message.raw_text`, and `Message.html_text` now return rendered rich-message content when Telegram sends a `rich_message` with an empty regular `message` field.

## v1.44.1 (2026-06-08)

### Feature

- Added `client.convert_emoji` toggle — when enabled (`True`), `<tg-emoji emoji-id="ID">content</tg-emoji>` tags in HTML messages are automatically converted to `<a href="tg://emoji?id=ID">content</a>` links. This allows non-premium accounts to send messages with premium emoji references without triggering API errors. Manual activation only (`client.convert_emoji = True`), no automatic detection.

- **Auto-detect parse_mode**: when `parse_mode` is not explicitly passed, the client now scans the message content and automatically selects HTML if it finds known HTML formatting tags (`<b>`, `<i>`, `<a>`, `<code>`, etc.) or Markdown if it finds delimiters (`**bold**`, `` `code` ``, `~~strike~~`, etc.). If both are present, HTML wins. Falls back to `client.parse_mode` when neither is detected. No breaking changes — explicit `parse_mode` still takes full precedence.

- **Native message hook pipeline**: added `client.add_message_hook(hook, priority)` / `client.remove_message_hook(hook)` for registering pre-processing hooks that run **before** regular event handlers. Hooks receive the built event and return `True` to continue or `False` to stop propagation. Priority ordering (higher = sooner). This is the intended integration point for MCUB's command dispatcher and other pipeline consumers.

- **Updated TL layer for rich messages**: refreshed generated TL objects to include Telegram rich message constructors and request fields such as `InputRichMessageHTML`, `InputRichMessageMarkdown`, `InputBotInlineMessageRichMessage`, `Message.rich_message`, and `messages.SendMessage`/`EditMessage` rich message support.

- **Rich message helpers**: added high-level `client.send_rich_message(...)`, `client.edit_rich_message(...)`, and `Message.edit_rich(...)` helpers for HTML/Markdown rich messages with fallback to regular text edits when Telegram rejects `rich_message` for a peer.

### Bugfix

- Fixed `UnboundLocalError: cannot access local variable 'warnings'` in `TelegramBaseClient.__init__` when a proxy is configured and `python-socks` is not installed. The redundant local `import warnings` inside an `if isinstance(session, ...)` block shadowed the module-level import, causing Python to treat `warnings` as a local variable for the entire method. Removed the local import — the module-level import is sufficient. (MCUB userbot report)

- Fixed `TypeError: Invalid message type: <class 'telethon.tl.types.MessageReplyHeader'>` in `get_message_id` when `reply_to` is a `MessageReplyHeader` object (forum topic reply). The function now extracts the topic ID (`reply_to_top_id`) or replied-to message ID (`reply_to_msg_id`) from the header.

## v1.43.15 (2026-05-11)

### Event Dispatch / MCUB Reload Safety

- Fixed `UpdateMethods.add_event_handler()` so the event type dispatch cache is invalidated instead of being incrementally updated. This prevents reload/install flows from leaving `_event_builders_by_type` non-empty but incomplete after `remove_event_handler()`, which could skip surviving core `NewMessage` handlers.

### MCUB Compatibility

- Preserved existing MCUB compatibility changes for dict-style buttons, `invert_media` forwarding, and reply media aliases.

### Premium Emoji Support in Buttons

- Added `icon` parameter to all Button helper methods for custom emoji support.
- Supported methods: `Button.inline()`, `Button.switch_inline()`, `Button.url()`, `Button.auth()`, `Button.text()`, `Button.request_location()`, `Button.request_phone()`, `Button.request_poll()`, `Button.buy()`, `Button.game()`.
- The `icon` parameter accepts a Telegram custom emoji document_id (int).
- Requires Telegram Premium on the client side.

Usage:
```python
# Premium emoji on button
Button.inline("Buy 💎", b"buy", icon=1234567890123456789)

# Combination of color and emoji
Button.inline("Confirm ✅", b"confirm", style="success", icon=1234567890123456789)

# Works with reply keyboard too
Button.text("Menu", style="primary", icon=1234567890123456789)
```

### Packaging / Distribution

- Unified package metadata around `pyproject.toml` so `setup.py` no longer overrides the fork name, version, Python requirement, and project URLs with upstream Telethon values.
- Fixed requirement file typos in `optional-requirements.txt` and `dev-requirements.txt`.
- Reworked `README.rst` to document installation via `Telethon-MCUB` and the available optional extras.
- Updated issue template and package metadata to point to `Telethon-MCUB` instead of the upstream package.

### Security / Protection

- Added configurable protection profiles: `off`, `safe`, `strict`, and `custom`.
- Added `ProtectionPolicy` and `ProtectionViolation` primitives for request inspection and policy-driven blocking.
- Added client-side protection controls: `protection_mode`, `get_protection_policy()`, `set_protection_policy()`, `set_protection_mode()`, `on_blocked_request()`, and `clear_blocked_request_handler()`.
- Added `dry_run` and allowlist overrides so blocked requests can be observed without being rejected.

### Forum Topics

- Added high-level topic helpers: `iter_topics()`, `get_topics()`, `get_topic()`, `create_topic()`, `edit_topic()`, `close_topic()`, `reopen_topic()`, `delete_topic_history()`, `pin_topic()`, `reorder_topics()`, `iter_topic_messages()`, `send_to_topic()`, and `send_file_to_topic()`.
- Added topic-aware message sending via `topic=` in `send_message()` and `send_file()`.
- Added topic-aware history iteration: `iter_messages(..., topic=...)` now fetches a single forum thread, and topic-scoped search uses `messages.Search` with `top_msg_id`.

### History Export

- Added `iter_history_batches()` for grouped history processing on top of `iter_messages()`.
- Added `export_history()` to write JSONL exports with chronological mode by default, optional media downloading, and resumable state files.
- Added `HistoryExportResult` so export jobs can report exported message count, downloaded media count, and the last exported message ID.

### Middleware

- Added request middleware support around `TelegramClient.__call__()` via `add_request_middleware()`, `remove_request_middleware()`, and `request_middleware()`.
- Added `RequestContext` metadata for middleware chains, including `attempt`, `ordered`, `flood_sleep_threshold`, `started_at`, `sender`, and batch/original request information.
- Added explicit `add_event_middleware()` and `remove_event_middleware()` helpers while keeping `client.middleware(...)` as a backward-compatible decorator alias.

### Transfers

- Added resumable file downloads via `download_file(..., resume=True, resume_key=..., state_store=...)`.
- Added resumable `download_media()` support for Telegram-hosted document and photo downloads.
- Added `FileTransferState` and `JsonTransferStateStore` primitives for persisting transfer checkpoints between runs.
- Added resumable uploads via `upload_file(..., resume=True, resume_key=..., state_store=...)`.
- Added single-file `send_file()` / `send_message(file=...)` support for resumable uploads, with album uploads explicitly excluded from resume mode for now.

## v1.42.12.post1 (2026-03-18)

### Fix protection

- Fixed `ScamModuleDetected` for `ImportBotAuthorizationRequest` (delete metods from `scam_modules` list)

## v1.42.11 (2026-03-15)

### New Features

#### Colored Inline Buttons (`telethon/tl/custom/button.py`, `telethon/tl/types/__init__.py`)
- Added `style` parameter to all `Button` helper methods supporting `KeyboardButtonStyle`
- Supported styles: `'primary'` (blue), `'success'` (green), `'danger'` (red)
- Requires Telegram 12.4+ on the client side

Methods updated:
- `Button.inline(text, data, *, style=None)`
- `Button.switch_inline(text, query, same_peer, *, style=None)`
- `Button.url(text, url, *, style=None)`
- `Button.auth(text, url, *, style=None, ...)`
- `Button.text(text, *, style=None, ...)`
- `Button.request_location(text, *, style=None, ...)`
- `Button.request_phone(text, *, style=None, ...)`
- `Button.request_poll(text, *, style=None, ...)`
- `Button.buy(text, *, style=None)`
- `Button.game(text, *, style=None)`

Usage:
```python
# Colored inline buttons
Button.inline("Confirm ✅", b"confirm", style="success")   # green
Button.inline("Cancel ❌",  b"cancel",  style="danger")    # red
Button.inline("Next →",     b"next",    style="primary")   # blue

# Works with switch_inline too
Button.switch_inline("Search", query="", style="primary")

# Under the hood maps to KeyboardButtonStyle TL object
# style="success" -> KeyboardButtonStyle(bg_success=True)
# style="danger"  -> KeyboardButtonStyle(bg_danger=True)
# style="primary" -> KeyboardButtonStyle(bg_primary=True)
```

---


## v1.42.10 (2026-03-07)

### Performance Improvements

#### TL Serialization Optimization (`telethon/extensions/binaryreader.py`)
- Added LRU cache (1024 entries) for constructor_id -> class lookup
- Optimized read() method with local variables
- Fast-path checks for bool/vector before dictionary lookup

#### Chunk Size Optimization (`telethon/client/telegrambaseclient.py`, `telethon/utils.py`, `telethon/client/downloads.py`, `telethon/client/uploads.py`)
- Added configurable `max_chunk_size` parameter to `TelegramClient` constructor (default: 512KB)
- Increased maximum chunk size to 1MB for upload/download operations
- New `get_appropriated_part_size()` now accepts `max_chunk_size` parameter
- Backward compatible: existing code works without changes

Usage:
```python
# Default 512KB (backward compatible)
client = TelegramClient(session, api_id, api_hash)

# Custom chunk size
client = TelegramClient(session, api_id, api_hash, max_chunk_size=1024*1024)  # 1MB

# Override per file
await client.download_file(media, part_size_kb=512)
await client.upload_file(file, part_size_kb=512)
```

#### uvloop Support (`telethon/__init__.py`)
- Added `install_uvloop()` function for easy uvloop integration
- Works on Unix-like systems (Linux, macOS)
- Returns `False` on Windows or if uvloop is not installed

Usage:
```python
import telethon
telethon.install_uvloop()
```

## v1.42.9.post6 (2026-03-04)

### Security / Protection

- Fixed masking for restricted system peers when `from_id` is missing (private/system dialogs may come with `from_id=None`).
- Added regression test for `peer_id=777000` + `from_id=None`.

### Documentation

- Added AntiScamModules usage example (blocked dangerous request and expected `ScamModuleDetected`):

```python
from telethon import functions
from telethon.client.protection import ScamModuleDetected

try:
    req = functions.InvokeWithoutUpdatesRequest(
        query=functions.InvokeWithTakeoutRequest(
            takeout_id=1,
            query=functions.account.DeleteAccountRequest(reason="test"),
        )
    )
    await client(req)
except ScamModuleDetected as e:
    print(e)  # Method 'DeleteAccountRequest' blocked!
```

## v1.42.9.post3 (2026-03-04)

### Release

- Post-release with inline media improvements and parser fixes.
- Fixed `invert_media` forwarding for inline message edits in `client.edit_message()`.
- No API-breaking changes.

## v1.42.8 (2026-03-04)

### New Features

#### Reactions (`telethon/client/reactions.py`)
- Added `iter_message_reactions()` - Async iterator over message reactions with pagination
- Added `clear_reaction()` - Remove own reaction from a message
- Added `get_message_read_participants()` - Get users who read a message
- Added `get_available_reactions()` - Get account-available reactions
- Added `get_available_effects()` - Get account-available message effects
- Added `send_story_reaction()` - Send reaction to a story
- Enhanced `get_message_reactions_list()` with `offset` support for pagination

### Security Improvements

#### Protection (`telethon/client/protection.py`, `telethon/client/users.py`)
- Added recursive detection of dangerous requests inside `Invoke*` wrappers
- Extended blocked request list with:
  - `auth.ResetAuthorizationsRequest`
  - `auth.LogOutRequest`
  - `account.InitTakeoutSessionRequest`
- Hardened batched request checking in `_call()`

### Bug Fixes

#### Core Client
- Fixed flood threshold forwarding in `UserMethods.__call__`
- Fixed `_dispatch_event()` dispatch for pre-built events (e.g. album hack flow)
- Fixed generator-based request handling in `_call()`

### Documentation
- Synced quick reference with all public `TelegramClient` methods

## v1.42.5 (2026-03-02)

### New Features

#### HTML Parser (`telethon/extensions/html.py`)
- Added support for `<tg-spoiler>` tag
- Added support for `<emoji document_id="...">` tag
- Added support for `<tg-emoji>` tag (already existed)
- Fixed blockquote expandable/collapsible quotes:
  - `<blockquote>` - regular quote
  - `<blockquote expandable>` - expandable quote (expanded by default)
  - `<blockquote expandable="false">` - collapsed quote

#### Payments (`telethon/client/payments.py`)
- Added `get_saved_gifts()` - Get saved star gifts
- Added `upgrade_gift()` - Upgrade star gift
- Added `_get_input_stargift()` - Helper for parsing gift IDs

#### Messages (`telethon/client/messages.py`)
- Added `translate()` - Translate message to specified language

#### Uploads (`telethon/client/uploads.py`)
- Added `upload_files()` - Batch file upload with parallel support

### Bug Fixes

#### Downloads (`telethon/client/downloads.py`)
- Fixed sender leak when `FileMigrateError` occurs (deadlock fix)

#### Network (`telethon/network/mtprotosender.py`)
- Fixed race condition in reconnection logic (deadlock fix)

#### Messages (`telethon/client/messages.py`)
- Fixed `delete_messages()` for inline messages

#### HTML Parser (`telethon/extensions/html.py`)
- Fixed AttributeError when blockquote has `expandable` attribute
- Fixed unparse for proper tag escaping

### Performance Improvements

#### Crypto (`telethon/crypto/aes.py`)
- Added LRU cache for AES objects

#### Entity Cache (`telethon/_updates/entitycache.py`)
- Added L1 access cache for frequently used entities

#### Message Packer (`telethon/extensions/messagepacker.py`)
- Added buffer reuse for efficiency

### Warnings

#### TelegramClient (`telethon/client/telegramclient.py`)
- Added warning if cryptg is not installed

---

## v1.42.4 (2026-03-01)

### New Features

#### Reaction Methods (`telethon/client/reactions.py`)
- `client.send_reaction(entity, message, reaction="👍", big=False, add_to_recent=True)` - Send reaction to message
- `client.get_message_reactions_list(entity, message, reaction=None, limit=100)` - Get list of users who reacted
- `client.set_default_reaction(reaction="👍")` - Set default reaction for new messages
- `client.set_chat_available_reactions(entity, reactions, reactions_limit=None, paid_enabled=None)` - Set available reactions for chat/channel
- `client.send_photo_as_private(entity, photo, caption=None, **kwargs)` - Send photo as private message

#### Message Methods (`telethon/tl/custom/message.py`)
- `message.answer(*args, **kwargs)` - Reply to message with quote (alias for `reply()`)

#### Events (`telethon/events/joinrequest.py`)
- `events.JoinRequest` - New event for chat join requests
  - `event.get_user()` - Get user who requested to join
  - `event.get_users()` - Get all users who requested to join
  - `event.approve()` - Approve join request
  - `event.reject()` - Reject join request
  - `event.approve_all()` - Approve all pending requests
  - `event.reject_all()` - Reject all pending requests

### Bug Fixes
- Fixed AttributeError in HTML parser when `blockquote` tag has `expandable` attribute with `None` value
