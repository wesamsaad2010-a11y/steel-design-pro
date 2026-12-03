import 'package:go_router/go_router.dart';

import '../features/analysis/analysis_page.dart';
import '../features/coldformed/purlin_page.dart';
import '../features/connections/connections_page.dart';
import '../features/design/design_page.dart';
import '../features/drawings/drawings_page.dart';
import '../features/dashboard/dashboard_page.dart';
import '../features/loads/loads_page.dart';
import '../features/model/assign_page.dart';
import '../features/model/geometry_wizard_page.dart';
import '../features/model/model_page.dart';
import '../features/modules/module_status_page.dart';
import '../features/projects/new_project_page.dart';
import '../features/projects/project_detail_page.dart';
import '../features/projects/projects_page.dart';
import '../features/reports/reports_page.dart';
import '../features/sections/section_browser_page.dart';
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
              routes: [
                GoRoute(
                  path: 'connections',
                  builder: (_, state) =>
                      ConnectionsPage(projectId: state.pathParameters['id']!),
                ),
                GoRoute(
                  path: 'drawings',
                  builder: (_, state) =>
                      DrawingsPage(projectId: state.pathParameters['id']!),
                ),
                GoRoute(
                  path: 'reports',
                  builder: (_, state) =>
                      ReportsPage(projectId: state.pathParameters['id']!),
                ),
                GoRoute(
                  path: 'purlins',
                  builder: (_, state) =>
                      PurlinPage(projectId: state.pathParameters['id']!),
                ),
                GoRoute(
                  path: 'model',
                  builder: (_, state) =>
                      ModelPage(projectId: state.pathParameters['id']!),
                  routes: [
                    GoRoute(
                      path: 'geometry',
                      builder: (_, state) => GeometryWizardPage(
                        projectId: state.pathParameters['id']!,
                      ),
                    ),
                    GoRoute(
                      path: 'loads',
                      builder: (_, state) =>
                          LoadsPage(projectId: state.pathParameters['id']!),
                    ),
                    GoRoute(
                      path: 'analysis',
                      builder: (_, state) =>
                          AnalysisPage(projectId: state.pathParameters['id']!),
                    ),
                    GoRoute(
                      path: 'design',
                      builder: (_, state) =>
                          DesignPage(projectId: state.pathParameters['id']!),
                    ),
                    GoRoute(
                      path: 'assign',
                      builder: (_, state) =>
                          AssignPage(projectId: state.pathParameters['id']!),
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
        GoRoute(path: 'settings', builder: (_, _) => const SettingsPage()),
        GoRoute(
          path: 'sections',
          builder: (_, _) => const SectionBrowserPage(),
          routes: [
            GoRoute(
              path: 'pick',
              builder: (_, state) => SectionBrowserPage(
                pick: true,
                units: state.uri.queryParameters['units'],
              ),
            ),
          ],
        ),
        GoRoute(
          path: 'module/:key',
          builder: (_, state) =>
              ModuleStatusPage(moduleKey: state.pathParameters['key']!),
        ),
      ],
    ),
  ],
);
