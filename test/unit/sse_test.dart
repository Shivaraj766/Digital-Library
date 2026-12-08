import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:digital_library/src/core/network/sse.dart';

void main() {
  test('UTF-8, CRLF, multiline data survive every byte boundary', () async {
    final bytes = utf8.encode(
      ': keepalive\r\nevent: token\r\ndata: {"text":\r\ndata: "తెలుగు 📚"}\r\n\r\nevent: done\ndata: {}\n\n',
    );
    for (var split = 0; split <= bytes.length; split++) {
      final events = await parseSse(
        Stream.fromIterable([bytes.sublist(0, split), bytes.sublist(split)]),
      ).toList();
      expect(events.map((e) => e.event), [
        'token',
        'done',
      ], reason: 'split $split');
      expect(jsonDecode(events.first.data)['text'], 'తెలుగు 📚');
    }
  });
  test('one byte chunks and CR-only separators', () async {
    final events = await parseSse(
      Stream.fromIterable(
        utf8
            .encode(
              'event: token\rdata: {"text":"é"}\r\revent: done\rdata: {}\r\r',
            )
            .map((b) => [b]),
      ),
    ).toList();
    expect(events.length, 2);
  });
  test('unterminated events are not reported complete', () async {
    expect(
      await parseSse(Stream.value(utf8.encode('event: done\ndata: {}')))
          .toList(),
      isEmpty,
    );
  });
  test('comments and unknown fields do not emit messages', () async {
    expect(
      await parseSse(Stream.value(utf8.encode(': hi\nid: 2\nretry: 1000\n\n')))
          .toList(),
      isEmpty,
    );
  });
}
