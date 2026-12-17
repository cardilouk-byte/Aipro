import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

/// GAYB AI — application mobile (phase 8).
///
/// Se connecte à GAYB CORE en HTTP local ou distant. Le code est fourni comme
/// base de développement : il doit être compilé avec le SDK Flutter sur une
/// machine de build (voir README.md — non compilé dans l'environnement de
/// développement du dépôt).
void main() => runApp(const GaybApp());

const String coreUrl = String.fromEnvironment(
  'GAYB_CORE_URL',
  defaultValue: 'http://10.0.2.2:8741',
);

class GaybApp extends StatelessWidget {
  const GaybApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'GAYB AI',
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF04070D),
        colorScheme: const ColorScheme.dark(primary: Color(0xFF00E5FF)),
      ),
      home: const AssistantScreen(),
    );
  }
}

class AssistantScreen extends StatefulWidget {
  const AssistantScreen({super.key});

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _Message {
  _Message(this.role, this.content);
  final String role;
  final String content;
}

class _AssistantScreenState extends State<AssistantScreen> {
  final List<_Message> _messages = [];
  final TextEditingController _controller = TextEditingController();
  final ScrollController _scroll = ScrollController();
  String? _conversationId;
  bool _busy = false;
  String? _error;

  Future<void> _send(String text) async {
    if (text.trim().isEmpty || _busy) return;
    setState(() {
      _messages.add(_Message('user', text));
      _busy = true;
      _error = null;
    });
    _controller.clear();
    _scrollToEnd();

    try {
      final request = http.Request(
        'POST',
        Uri.parse('$coreUrl/chat'),
      )
        ..headers['Content-Type'] = 'application/json'
        ..body(jsonEncode({
          if (_conversationId != null) 'conversation_id': _conversationId,
          'message': text,
        }));
      final response = await http.Client().send(request);
      if (response.statusCode != 200) {
        throw Exception('GAYB CORE ${response.statusCode}');
      }
      final assistantBuffer = StringBuffer();
      await for (final line in response.stream
          .transform(const Utf8Decoder())
          .transform(const LineSplitter())) {
        if (!line.startsWith('data: ') || line == 'data: [DONE]') continue;
        final event = jsonDecode(line.substring(6)) as Map<String, dynamic>;
        final type = event['type'] as String?;
        if (type == 'start') {
          _conversationId = event['conversation_id'] as String?;
        } else if (type == 'chunk') {
          assistantBuffer.write(event['text'] as String);
          setState(() {});
        } else if (type == 'error') {
          throw Exception(event['remedy'] ?? 'Aucun moteur IA disponible.');
        }
      }
      setState(() {
        _messages.add(_Message('assistant', assistantBuffer.toString()));
      });
    } catch (exc) {
      setState(() => _error = 'GAYB CORE injoignable : $exc');
    } finally {
      setState(() => _busy = false);
      _scrollToEnd();
    }
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.jumpTo(_scroll.position.maxScrollExtent);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        title: const Text('GAYB AI'),
        actions: [
          if (_busy) const Padding(
            padding: EdgeInsets.all(14),
            child: SizedBox(
              width: 18, height: 18,
              child: CircularProgressIndicator(strokeWidth: 2),
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          if (_error != null)
            Container(
              width: double.infinity,
              color: const Color(0x33FF4D5E),
              padding: const EdgeInsets.all(10),
              child: Text(_error!, style: const TextStyle(color: Color(0xFFFFC9CF))),
            ),
          Expanded(
            child: ListView.builder(
              controller: _scroll,
              padding: const EdgeInsets.all(12),
              itemCount: _messages.length,
              itemBuilder: (context, index) {
                final message = _messages[index];
                final isUser = message.role == 'user';
                return Align(
                  alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                  child: Container(
                    margin: const EdgeInsets.symmetric(vertical: 4),
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    constraints: const BoxConstraints(maxWidth: 320),
                    decoration: BoxDecoration(
                      color: isUser
                          ? const Color(0x331F6DFF)
                          : const Color(0x1600E5FF),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0x3300E5FF)),
                    ),
                    child: Text(message.content),
                  ),
                );
              },
            ),
          ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _controller,
                      decoration: const InputDecoration(
                        hintText: 'Écrivez à GAYB…',
                        border: OutlineInputBorder(),
                      ),
                      onSubmitted: _send,
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.send, color: Color(0xFF00E5FF)),
                    onPressed: () => _send(_controller.text),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
