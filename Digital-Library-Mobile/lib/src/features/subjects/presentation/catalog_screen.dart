import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/network/api_client.dart';
import '../../../design_system/theme/library_theme.dart';
import '../../../design_system/widgets/library_card.dart';
import '../../../shared/widgets/library_scaffold.dart';
import '../../syllabus/data/syllabus_repository.dart';
import '../../documents/presentation/open_resource.dart';
import '../../search/presentation/subject_search_sheet.dart';

class CatalogScreen extends ConsumerWidget {
  const CatalogScreen({super.key, required this.stage, required this.query});
  final String stage;
  final Map<String, String> query;
  String location(String path, Map<String, String> changes) =>
      Uri(path: path, queryParameters: {...query, ...changes}).toString();

  static String _ordinalYear(String year) => switch (year) {
    '1' => '1st Year',
    '2' => '2nd Year',
    '3' => '3rd Year',
    '4' => '4th Year',
    _ => '$year Year',
  };

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final title = switch (stage) {
      'branches' => 'Select Branch',
      'years' => 'Select Academic Year',
      'semesters' => 'Select Semester',
      'subjects' => 'Subject List',
      _ => '${query['subject'] ?? 'Subject'} - Units',
    };
    final selection = Map<String, String>.from(query)
      ..removeWhere(
        (k, v) => ![
          'regulation',
          'university',
          'branch',
          'year',
          'semester',
          'subject',
        ].contains(k),
      );
    if (stage == 'semesters') {
      selection.remove('semester');
      selection.remove('subject');
    }
    if (stage == 'subjects') selection.remove('subject');
    final requiredKeys = switch (stage) {
      'semesters' => ['regulation', 'university', 'branch', 'year'],
      'subjects' => ['regulation', 'university', 'branch', 'year', 'semester'],
      'units' => [
        'regulation',
        'university',
        'branch',
        'year',
        'semester',
        'subject',
      ],
      _ => <String>[],
    };
    if (requiredKeys.any((key) => (selection[key] ?? '').isEmpty)) {
      return LibraryScaffold(
        title: title,
        child: const FailurePanel(
          message:
              'Choose a university, branch and semester to view this content.',
        ),
      );
    }
    final q = Uri(queryParameters: selection).query;
    Widget centeredCard(String label, String detail, VoidCallback onTap) =>
        Padding(
          padding: const EdgeInsets.only(bottom: 16),
          child: LibraryCard(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 28),
            onTap: onTap,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Text(
                  label,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: cyan,
                  ),
                ),
                if (detail.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Text(
                    detail,
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: muted, fontSize: 16),
                  ),
                ],
              ],
            ),
          ),
        );

    Widget content;
    if (stage == 'branches') {
      const branches = {
        'CSE': 'Computer Science & Engineering',
        'ECE': 'Electronics & Communication Engineering',
        'EEE': 'Electrical & Electronics Engineering',
        'MECH': 'Mechanical Engineering',
        'CE': 'Civil Engineering',
      };
      content = ListView(
        padding: const EdgeInsets.all(16),
        children: [
          for (final item in branches.entries)
            centeredCard(
              item.key,
              item.value,
              () => context.push(location('/years', {'branch': item.key})),
            ),
        ],
      );
    } else if (stage == 'years') {
      content = ListView(
        padding: const EdgeInsets.all(16),
        children: [
          for (final year in ['1', '2', '3', '4'])
            centeredCard(
              _ordinalYear(year),
              'Academic Year',
              () => context.push(location('/semesters', {'year': year})),
            ),
        ],
      );
    } else {
      final data = ref.watch(syllabusProvider(q));
      content = data.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => FailurePanel(
          message: safeError(e),
          onRetry: () {
            ref.read(syllabusRepositoryProvider).invalidate(Uri(query: q));
            ref.invalidate(syllabusProvider(q));
          },
        ),
        data: (raw) {
          // Existing remote syllabus providers may return the original nested tree.
          Map<String, dynamic> value = raw;
          if (!raw.containsKey('semesters') &&
              !raw.containsKey('subjects') &&
              !raw.containsKey('unitNames')) {
            dynamic node = raw;
            for (final key in ['regulation', 'university', 'branch', 'year']) {
              node = node is Map ? node[query[key]] : null;
            }
            if (stage == 'semesters') {
              value = {'semesters': node ?? {}};
            } else {
              node = node is Map ? node[query['semester']] : null;
              value = node is Map ? Map<String, dynamic>.from(node) : {};
              if (stage == 'units') {
                final subjects = value['subjects'] as List? ?? [];
                value = Map<String, dynamic>.from(
                  subjects.cast<Map>().firstWhere(
                    (s) => (s['name'] ?? s['subjectName']) == query['subject'],
                    orElse: () => {},
                  ),
                );
              }
            }
          }
          if (stage == 'semesters') {
            final semesters = value['semesters'] as Map? ?? {};
            return ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Row(
                  children: [
                    const Icon(Icons.description_outlined, color: cyan, size: 22),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Semester Syllabus',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                for (final sem in ['1', '2'])
                  Padding(
                    padding: const EdgeInsets.only(bottom: 14),
                    child: Material(
                      color: Colors.black.withValues(alpha: .4),
                      borderRadius: BorderRadius.circular(8),
                      child: InkWell(
                        borderRadius: BorderRadius.circular(8),
                        onTap: () => openResource(
                          context,
                          semesters[sem]?['semesterSyllabus'],
                          'Semester $sem Syllabus',
                        ),
                        child: Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 16,
                            vertical: 16,
                          ),
                          decoration: BoxDecoration(
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: const Color(0xff06b6d4)),
                          ),
                          child: Row(
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'Semester $sem Syllabus',
                                      style: const TextStyle(
                                        fontSize: 17,
                                        fontWeight: FontWeight.bold,
                                        color: Colors.white,
                                      ),
                                    ),
                                    const SizedBox(height: 4),
                                    Text(
                                      'Complete syllabus for semester $sem',
                                      style: const TextStyle(
                                        color: paleCyan,
                                        fontSize: 14,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 12),
                              Container(
                                padding: const EdgeInsets.all(6),
                                decoration: BoxDecoration(
                                  color: Colors.white.withValues(alpha: .15),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: const Icon(
                                  Icons.arrow_downward,
                                  color: cyan,
                                  size: 20,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                const SizedBox(height: 18),
                Row(
                  children: [
                    Container(
                      width: 24,
                      height: 3,
                      margin: const EdgeInsets.only(right: 10),
                      decoration: BoxDecoration(
                        color: cyan,
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                    Expanded(
                      child: Text(
                        'Choose Semester',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                for (final sem in ['1', '2'])
                  Padding(
                    padding: const EdgeInsets.only(bottom: 16),
                    child: LibraryCard(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 16,
                        vertical: 24,
                      ),
                      onTap: () => context.push(
                        location('/subjects', {'semester': sem}),
                      ),
                      child: Column(
                        children: [
                          Text(
                            'Semester $sem',
                            style: const TextStyle(
                              fontSize: 22,
                              fontWeight: FontWeight.bold,
                              color: cyan,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            '${query['year']} Year - Semester $sem',
                            style: const TextStyle(color: muted, fontSize: 15),
                          ),
                          const SizedBox(height: 14),
                          OutlinedButton(
                            onPressed: () => openResource(
                              context,
                              semesters[sem]?['semesterSyllabus'],
                              'Semester $sem Syllabus',
                            ),
                            style: OutlinedButton.styleFrom(
                              minimumSize: const Size(120, 40),
                              padding: const EdgeInsets.symmetric(
                                horizontal: 18,
                                vertical: 8,
                              ),
                            ),
                            child: const Text('View Syllabus'),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            );
          }
          if (stage == 'subjects') {
            final subjects = value['subjects'] as List? ?? [];
            if (subjects.isEmpty) {
              return const FailurePanel(
                message: 'No subjects available for this combination',
              );
            }
            return ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: subjects.length,
              itemBuilder: (context, index) {
                final subject = subjects[index] as Map;
                final name = (subject['name'] ?? subject['subjectName'] ?? '')
                    .toString();
                final unitList = subject['unitNames'] as List?;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 16),
                  child: LibraryCard(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 24,
                    ),
                    onTap: () => context.push(location('/units', {'subject': name})),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        SizedBox(
                          width: 44,
                          child: Text(
                            (index + 1).toString().padLeft(2, '0'),
                            style: const TextStyle(
                              fontSize: 30,
                              fontWeight: FontWeight.bold,
                              color: cyan,
                            ),
                          ),
                        ),
                        const SizedBox(width: 14),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 10,
                                  vertical: 4,
                                ),
                                decoration: BoxDecoration(
                                  gradient: const LinearGradient(
                                    colors: [Color(0xff0891b2), cyan],
                                  ),
                                  borderRadius: BorderRadius.circular(999),
                                ),
                                child: Text(
                                  name,
                                  style: const TextStyle(
                                    color: Colors.white,
                                    fontWeight: FontWeight.bold,
                                    fontSize: 15,
                                  ),
                                ),
                              ),
                              const SizedBox(height: 6),
                              Text(
                                unitList != null
                                    ? '${unitList.length} Units Available'
                                    : 'Coming Soon',
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 16,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                              const SizedBox(height: 4),
                              const Text(
                                'Click to view units',
                                style: TextStyle(color: paleCyan, fontSize: 14),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            );
          }
          final units = value['unitNames'] as List? ?? [];
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              _GradientButton(
                colors: const [cyan, Color(0xff0891b2)],
                foreground: const Color(0xff00121d),
                icon: Icons.description_outlined,
                label: 'View Subject Syllabus Overview',
                onPressed: () => openResource(
                  context,
                  value['subjectSyllabus'],
                  '${query['subject']} Syllabus',
                ),
              ),
              const SizedBox(height: 12),
              _GradientButton(
                colors: const [Color(0xff6366f1), Color(0xff8b5cf6)],
                foreground: Colors.white,
                icon: Icons.list,
                label: 'View All Subjects',
                onPressed: () => showModalBottomSheet(
                  context: context,
                  isScrollControlled: true,
                  useSafeArea: true,
                  builder: (_) =>
                      SubjectSearchSheet(university: query['university'] ?? ''),
                ),
              ),
              const SizedBox(height: 24),
              if (units.isEmpty)
                const FailurePanel(
                  message: 'No units available for this subject',
                ),
              for (var i = 0; i < units.length; i++)
                Padding(
                  padding: const EdgeInsets.only(bottom: 16),
                  child: LibraryCard(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 22,
                    ),
                    onTap: () => openResource(
                      context,
                      units[i] is Map ? units[i]['unitPdf'] : null,
                      '${query['subject']} - Unit ${i + 1}',
                    ),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        SizedBox(
                          width: 36,
                          child: Text(
                            '${i + 1}',
                            style: const TextStyle(
                              fontSize: 30,
                              fontWeight: FontWeight.bold,
                              color: cyan,
                            ),
                          ),
                        ),
                        const SizedBox(width: 14),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Unit ${i + 1}',
                                style: const TextStyle(
                                  fontSize: 17,
                                  fontWeight: FontWeight.bold,
                                  color: cyan,
                                ),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                units[i] is Map
                                    ? (units[i]['title'] ??
                                              units[i]['name'] ??
                                              '')
                                          .toString()
                                    : units[i].toString(),
                                style: const TextStyle(
                                  color: paleCyan,
                                  fontSize: 15,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
            ],
          );
        },
      );
    }
    final subtitleText = [
      if (query['regulation']?.isNotEmpty == true) query['regulation']!,
      if (query['university']?.isNotEmpty == true) query['university']!,
      if (query['branch']?.isNotEmpty == true && stage != 'branches')
        query['branch']!,
      if (query['year']?.isNotEmpty == true &&
          ['semesters', 'subjects', 'units'].contains(stage))
        '${query['year']} Year',
      if (query['semester']?.isNotEmpty == true &&
          ['subjects', 'units'].contains(stage))
        'Semester ${query['semester']}',
    ].join(' • ');
    return LibraryScaffold(
      title: title,
      subtitle: subtitleText.isEmpty ? null : subtitleText,
      child: content,
    );
  }
}

class _GradientButton extends StatelessWidget {
  const _GradientButton({
    required this.colors,
    required this.foreground,
    required this.icon,
    required this.label,
    required this.onPressed,
  });
  final List<Color> colors;
  final Color foreground;
  final IconData icon;
  final String label;
  final VoidCallback onPressed;
  @override
  Widget build(BuildContext context) => Container(
    decoration: BoxDecoration(
      gradient: LinearGradient(colors: colors),
      borderRadius: BorderRadius.circular(10),
    ),
    child: Material(
      color: Colors.transparent,
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: onPressed,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 48),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(icon, color: foreground, size: 20),
                const SizedBox(width: 8),
                Flexible(
                  child: Text(
                    label,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: foreground,
                      fontWeight: FontWeight.w600,
                      fontSize: 15,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}
