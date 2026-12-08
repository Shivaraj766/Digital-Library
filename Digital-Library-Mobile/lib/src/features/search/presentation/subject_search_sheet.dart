import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../syllabus/data/syllabus_repository.dart';
import '../../documents/presentation/open_resource.dart';
import '../../../shared/widgets/library_scaffold.dart';
import '../../../core/network/api_client.dart';

class SubjectSearchSheet extends ConsumerStatefulWidget {
  const SubjectSearchSheet({super.key, required this.university});
  final String university;
  @override
  ConsumerState<SubjectSearchSheet> createState() => _SearchState();
}

class _SearchState extends ConsumerState<SubjectSearchSheet> {
  String search = '';
  @override
  Widget build(BuildContext context) {
    final result = ref.watch(subjectCatalogProvider(widget.university));
    return Container(
      height: MediaQuery.sizeOf(context).height * .85,
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xf20f172a), Color(0xf21e293b)],
        ),
        borderRadius: const BorderRadius.vertical(top: Radius.circular(16)),
        border: Border.all(
          color: const Color(0xff38bdf8).withValues(alpha: .3),
        ),
      ),
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          16,
          14,
          16,
          16 + MediaQuery.viewInsetsOf(context).bottom,
        ),
        child: Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'All Subjects ${widget.university}',
                    style: const TextStyle(
                      color: Color(0xff38bdf8),
                      fontSize: 20,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
                IconButton(
                  tooltip: 'Close',
                  onPressed: () => Navigator.pop(context),
                  icon: const Icon(Icons.close, color: Color(0xff94a3b8)),
                ),
              ],
            ),
            const Divider(color: Color(0x3338bdf8)),
            const SizedBox(height: 8),
            TextField(
              style: const TextStyle(color: Color(0xffe2e8f0)),
              decoration: InputDecoration(
                hintText: 'Search subjects...',
                hintStyle: const TextStyle(color: Color(0xff94a3b8)),
                prefixIcon: const Icon(Icons.search, color: Color(0xff94a3b8)),
                filled: true,
                fillColor: const Color(0x80334155),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                  borderSide: const BorderSide(color: Color(0x4d38bdf8)),
                ),
                enabledBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                  borderSide: const BorderSide(color: Color(0x4d38bdf8)),
                ),
              ),
              onChanged: (v) => setState(() => search = v),
            ),
            const SizedBox(height: 16),
            Expanded(
              child: result.when(
                loading: () => const Center(child: CircularProgressIndicator()),
                error: (e, _) => FailurePanel(
                  message: safeError(e),
                  onRetry: () =>
                      ref.invalidate(subjectCatalogProvider(widget.university)),
                ),
                data: (items) {
                  final filtered = items
                      .cast<Map>()
                      .where(
                        (s) => (s['name'] ?? '')
                            .toString()
                            .toLowerCase()
                            .contains(search.toLowerCase()),
                      )
                      .toList();
                  if (filtered.isEmpty) {
                    return const FailurePanel(
                      message: 'No subjects found matching your search.',
                    );
                  }
                  return ListView.separated(
                    itemCount: filtered.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 10),
                    itemBuilder: (context, i) => Container(
                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          colors: [Color(0x99334155), Color(0x99475569)],
                        ),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: const Color(0x3338bdf8)),
                      ),
                      child: ListTile(
                        title: Text(
                          filtered[i]['name'].toString(),
                          style: const TextStyle(
                            color: Color(0xffe2e8f0),
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                        subtitle: filtered[i]['driveFolder'] != null
                            ? const Padding(
                                padding: EdgeInsets.only(top: 6),
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(
                                      Icons.folder_outlined,
                                      size: 16,
                                      color: Color(0xff38bdf8),
                                    ),
                                    SizedBox(width: 6),
                                    Text(
                                      'Click Here',
                                      style: TextStyle(
                                        color: Color(0xff38bdf8),
                                        fontSize: 13,
                                      ),
                                    ),
                                  ],
                                ),
                              )
                            : null,
                        trailing: const Icon(
                          Icons.arrow_forward,
                          color: Color(0xff94a3b8),
                          size: 18,
                        ),
                        onTap: () => openResource(
                          context,
                          filtered[i]['driveFolder'],
                          filtered[i]['name'].toString(),
                          external: true,
                        ),
                      ),
                    ),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}
