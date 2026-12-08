import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../design_system/theme/library_theme.dart';
import '../../../design_system/widgets/library_card.dart';
import '../../../design_system/widgets/library_logo.dart';
import '../../../shared/providers/services.dart';
import '../../../shared/widgets/library_scaffold.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});
  @override
  ConsumerState<HomeScreen> createState() => _HomeState();
}

class _HomeState extends ConsumerState<HomeScreen> {
  String? regulation;
  static const universities = [
    ('JNTUA', 'JNTU Anantapur', ['R20', 'R23']),
    ('JNTUH', 'JNTU Hyderabad', ['R22']),
    ('JNTUK', 'JNTU Kakinada', ['R23']),
    ('JNTUGV', 'JNTU Gurajada Vizianagaram', ['R23']),
  ];
  @override
  Widget build(BuildContext context) {
    final user = ref.watch(userProvider);
    return LibraryScaffold(
      home: true,
      title: '',
      actions: [
        PopupMenuButton<String>(
          tooltip: 'Account menu',
          icon: const Icon(Icons.menu),
          onSelected: (value) async {
            if (value == 'logout') {
              await ref.read(supabaseProvider)?.auth.signOut();
            } else if (context.mounted) {
              context.push('/login');
            }
          },
          itemBuilder: (_) => [
            PopupMenuItem(
              value: user == null ? 'login' : 'logout',
              child: Text(user == null ? 'Log in' : 'Log out'),
            ),
          ],
        ),
      ],
      floatingActionButton: Container(
        width: 56,
        height: 56,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: const LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Color(0xff00bcd4), Color(0xff00e5ff)],
          ),
          boxShadow: [
            BoxShadow(
              color: const Color(0xff00bcd4).withValues(alpha: .45),
              blurRadius: 18,
              spreadRadius: 1,
            ),
          ],
        ),
        child: Material(
          color: Colors.transparent,
          shape: const CircleBorder(),
          child: InkWell(
            customBorder: const CircleBorder(),
            onTap: () => context.push('/chitti'),
            child: const Tooltip(
              message: 'Open Chitti AI Assistant',
              child: Center(
                child: Icon(
                  Icons.chat_bubble_outline,
                  color: Color(0xff0a0f1c),
                ),
              ),
            ),
          ),
        ),
      ),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 20, 16, 100),
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              const LibraryLogo(size: 44, framed: true),
              Semantics(
                button: true,
                label: 'Open Chitti AI Assistant',
                child: InkWell(
                  borderRadius: BorderRadius.circular(44),
                  onTap: () => context.push('/chitti'),
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 10,
                    ),
                    decoration: BoxDecoration(
                      gradient: RadialGradient(
                        colors: [
                          const Color(0xff00bcd4).withValues(alpha: .22),
                          Colors.black.withValues(alpha: .6),
                        ],
                      ),
                      borderRadius: BorderRadius.circular(28),
                      border: Border.all(
                        color: const Color(0xff00bcd4).withValues(alpha: .45),
                      ),
                    ),
                    child: const Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.smart_toy_outlined, color: cyan, size: 22),
                        SizedBox(width: 8),
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              'Chitti AI',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 13,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            Text(
                              'Ask anything',
                              style: TextStyle(color: paleCyan, fontSize: 11),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 18),
          ShaderMask(
            blendMode: BlendMode.srcIn,
            shaderCallback: (bounds) => const LinearGradient(
              colors: [Colors.white, paleCyan, cyan],
            ).createShader(bounds),
            child: const Text(
              'Digital Library',
              style: TextStyle(
                fontSize: 34,
                fontWeight: FontWeight.w700,
                height: 1.1,
                letterSpacing: -0.5,
                color: Colors.white,
              ),
            ),
          ),
          const SizedBox(height: 22),
          Text(
            'Access comprehensive study materials, syllabi, and resources for all JNTU universities. Your gateway to academic excellence.',
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          const SizedBox(height: 22),
          for (final feature in [
            'Complete syllabus coverage for all branches',
            'Unit-wise study materials and resources',
            'Updated content for latest regulations',
          ])
            Padding(
              padding: const EdgeInsets.only(bottom: 14),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Container(
                    width: 8,
                    height: 8,
                    margin: const EdgeInsets.only(right: 14),
                    decoration: const BoxDecoration(
                      shape: BoxShape.circle,
                      gradient: LinearGradient(
                        colors: [cyan, Color(0xff67e8f9)],
                      ),
                    ),
                  ),
                  Expanded(
                    child: Text(
                      feature,
                      style: const TextStyle(color: paleCyan, fontSize: 16),
                    ),
                  ),
                ],
              ),
            ),
          const SizedBox(height: 24),
          const _SectionHeading('Select Regulation'),
          const SizedBox(height: 16),
          Row(
            children: [
              for (var i = 0; i < 3; i++) ...[
                if (i > 0) const SizedBox(width: 10),
                Expanded(
                  child: LibraryCard(
                    selected: regulation == const ['R20', 'R22', 'R23'][i],
                    padding: const EdgeInsets.symmetric(vertical: 14),
                    onTap: () => setState(
                      () => regulation = const ['R20', 'R22', 'R23'][i],
                    ),
                    child: Text(
                      const ['R20', 'R22', 'R23'][i],
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w600,
                        fontSize: 16,
                      ),
                    ),
                  ),
                ),
              ],
            ],
          ),
          const SizedBox(height: 30),
          const _SectionHeading('JNTU Universities'),
          const SizedBox(height: 16),
          for (final university in universities)
            _UniversityCard(
              university: university,
              regulation: regulation,
              onTap: () {
                if (regulation == null || !university.$3.contains(regulation)) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(
                        regulation == null
                            ? 'Please select a regulation first'
                            : '$regulation is not available for ${university.$1}. Available: ${university.$3.join(', ')}',
                      ),
                    ),
                  );
                  return;
                }
                context.push(
                  Uri(
                    path: '/branches',
                    queryParameters: {
                      'regulation': regulation!,
                      'university': university.$1,
                    },
                  ).toString(),
                );
              },
            ),
        ],
      ),
    );
  }
}

class _SectionHeading extends StatelessWidget {
  const _SectionHeading(this.text);
  final String text;
  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(text, style: Theme.of(context).textTheme.titleLarge),
      const SizedBox(height: 4),
      Container(
        width: 40,
        height: 2,
        decoration: const BoxDecoration(
          gradient: LinearGradient(colors: [cyan, Colors.transparent]),
        ),
      ),
    ],
  );
}

class _UniversityCard extends StatelessWidget {
  const _UniversityCard({
    required this.university,
    required this.regulation,
    required this.onTap,
  });
  final (String, String, List<String>) university;
  final String? regulation;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) {
    final unavailable =
        regulation != null && !university.$3.contains(regulation);
    final showBadge = regulation == null || unavailable;
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Opacity(
        opacity: unavailable ? 0.45 : 1,
        child: LibraryCard(
          onTap: onTap,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SizedBox(
                width: double.infinity,
                child: Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 8,
                  runSpacing: 6,
                  children: [
                    Text(
                      university.$1,
                      style: const TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: Colors.white,
                      ),
                    ),
                    if (showBadge)
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: unavailable
                              ? const Color(0xe6ef4444)
                              : const Color(0xe62085b4),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          regulation == null
                              ? 'Select regulation first'
                              : '$regulation not available',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 12,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 6),
              Text(
                university.$2,
                style: const TextStyle(color: paleCyan, fontSize: 14),
              ),
              const SizedBox(height: 12),
              Text.rich(
                TextSpan(
                  children: [
                    const TextSpan(
                      text: 'Available: ',
                      style: TextStyle(color: Color(0xff9ca3af), fontSize: 13),
                    ),
                    for (var i = 0; i < university.$3.length; i++) ...[
                      TextSpan(
                        text: university.$3[i],
                        style: TextStyle(
                          color: regulation == university.$3[i]
                              ? cyan
                              : paleCyan,
                          fontWeight: FontWeight.w600,
                          fontSize: 13,
                        ),
                      ),
                      if (i < university.$3.length - 1)
                        const TextSpan(
                          text: ', ',
                          style: TextStyle(color: paleCyan, fontSize: 13),
                        ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
