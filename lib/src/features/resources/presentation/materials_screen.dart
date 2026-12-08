import 'package:flutter/material.dart';

import '../../../shared/widgets/library_scaffold.dart';
import '../../documents/presentation/open_resource.dart';

class MaterialsScreen extends StatelessWidget {
  const MaterialsScreen({super.key, required this.query});
  final Map<String, String> query;
  @override
  Widget build(BuildContext context) => LibraryScaffold(
    title: query['subject'] ?? 'Study Materials',
    subtitle: 'Study Materials & Resources',
    child: ListView(
      padding: const EdgeInsets.all(24),
      children: [
        if (query['driveFolder']?.isNotEmpty == true)
          FilledButton.icon(
            onPressed: () => openResource(
              context,
              query['driveFolder'],
              'Study materials',
              external: true,
            ),
            icon: const Icon(Icons.folder_open),
            label: const Text('Open Google Drive Folder'),
          ),
        const SizedBox(height: 24),
        const Text(
          'Individual materials are not available for this subject. Use the linked folder when available.',
          textAlign: TextAlign.center,
        ),
      ],
    ),
  );
}
