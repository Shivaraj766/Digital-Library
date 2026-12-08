import 'dart:convert';

class SseEvent {
  const SseEvent(this.event, this.data);
  final String event, data;
}

/// Decoder and LineSplitter retain partial UTF-8 and CRLF across network chunks.
Stream<SseEvent> parseSse(Stream<List<int>> bytes) async* {
  var name = 'message';
  final data = <String>[];
  await for (final line
      in bytes
          .cast<List<int>>()
          .transform(utf8.decoder)
          .transform(const LineSplitter())) {
    if (line.isEmpty) {
      if (data.isNotEmpty) yield SseEvent(name, data.join('\n'));
      name = 'message';
      data.clear();
      continue;
    }
    if (line.startsWith(':')) continue;
    final colon = line.indexOf(':');
    final field = colon < 0 ? line : line.substring(0, colon);
    var value = colon < 0 ? '' : line.substring(colon + 1);
    if (value.startsWith(' ')) value = value.substring(1);
    if (field == 'event') name = value;
    if (field == 'data') data.add(value);
  }
  // An unterminated event is discarded; the chat consumer rejects premature EOF.
}
