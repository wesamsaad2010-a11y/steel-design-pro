import 'package:go_router/go_router.dart';

import '../features/dashboard/dashboard_page.dart';
import '../features/modules/module_status_page.dart';
import '../features/projects/new_project_page.dart';
import '../features/projects/project_detail_page.dart';
import '../features/projects/projects_page.dart';
import '../features/settings/settings_page.dart';

GoRouter buildRouter() => GoRouter(
  routes: [
    GoRoute(
      path: '/',
      builder: (_, _) => const DashboardPage(),
      routes: [
        GoRoute(
          path: 'projects',
          builder: (_, _) => const ProjectsPage(),
          routes: [
            GoRoute(path: 'new', builder: (_, _) => const NewProjectPage()),
            GoRoute(
              path: ':id',
              builder: (_, state) =>
                  ProjectDetailPage(projectId: state.pathParameters['id']!),
            ),
          ],
        ),
        GoRoute(path: 'settings', builder: (_, _) => const SettingsPage()),
        GoRoute(
          path: 'module/:key',
          builder: (_, state) =>
              ModuleStatusPage(moduleKey: state.pathParameters['key']!),
        ),
      ],
    ),
  ],
);
