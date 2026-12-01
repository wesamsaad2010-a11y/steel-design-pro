import 'dart:math' as math;
import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:steel_design_pro/core/units.dart';
import 'package:steel_design_pro/data/models.dart';
import 'package:steel_design_pro/data/structural.dart';
import 'package:steel_design_pro/features/model/geometry_wizard_page.dart';
import 'package:steel_design_pro/features/model/model_edits.dart';
import 'package:steel_design_pro/features/model/view_projection.dart';

import '../support/fakes.dart';

void main() {
  late TemplateResult portal;

  setUp(() async {
    portal = await FakeApiClient().generateTemplate('frame-building', {});
  });

  group('units', () {
    test('length conversions are exact', () {
      expect(toDisplayLength(24000, 'SI'), 24);
      expect(toDisplayLength(304.8, 'US'), closeTo(1, 1e-12));
      expect(fromDisplayLength(10, 'US'), closeTo(3048, 1e-9));
      expect(fromDisplayDim(1, 'US'), 25.4);
    });

    test('section property formats convert mm to cm or in', () {
      const ix = PropertyFormat('Ix', 'Ix', 4);
      expect(ix.unit('SI'), 'cm⁴');
      expect(ix.convert(8356e4, 'SI'), closeTo(8356, 1e-9));
      expect(
        ix.convert(math.pow(25.4, 4).toDouble() * 510, 'US'),
        closeTo(510, 1e-9),
      );
      const w = PropertyFormat('weight_per_m', 'Weight', 0);
      expect(w.unit('US'), 'lb/ft');
      // 1 lb/ft = 1.48816 kg/m
      expect(w.convert(1.4881639, 'US'), closeTo(1, 1e-6));
    });

    test('number formatting keeps four significant figures', () {
      expect(formatNumber(8356.2), '8356');
      expect(formatNumber(3.3456), '3.346');
      expect(formatNumber(24.0), '24');
      expect(formatNumber(0), '0');
    });
  });

  group('model', () {
    test('reads nodes, members, supports and role counts', () {
      final m = StructuralModel(portal.model);
      expect(m.plane, 'XZ');
      expect(m.nodes, hasLength(5));
      expect(m.members, hasLength(4));
      expect(m.supports.map((s) => s.fixity), ['pinned', 'pinned']);
      expect(m.roleCounts, {'column': 2, 'rafter': 2});
      expect(StructuralModel(const {}).isEmpty, isTrue);
    });

    test('section labels', () {
      expect(sectionLabel({'kind': 'aisc', 'designation': 'W18X35'}), 'W18X35');
      expect(
        sectionLabel({
          'kind': 'built_up_i',
          'd': 600,
          'bf_top': 200,
          'tf_top': 12,
          'tw': 8,
        }),
        'BU 600x200x12/8',
      );
      expect(
        sectionLabel({
          'kind': 'cf_lipped_z',
          'D': 200,
          'B': 70,
          'lip': 20,
          't': 2.5,
        }),
        'Z 200x70x20x2.5',
      );
    });

    test('applyTemplate replaces geometry and keeps sections', () {
      final doc = ProjectDocument(sampleDocument());
      final before = {
        ...doc.model.json,
        'sections': [
          {'kind': 'aisc', 'id': 'S1', 'designation': 'W18X35'},
        ],
      };
      final out = applyTemplate(before, 'frame-building', {
        'width': 24000.0,
      }, portal);
      expect(out['template'], {
        'name': 'frame_building',
        'params': {'width': 24000.0},
      });
      expect((out['members'] as List), hasLength(4));
      expect((out['sections'] as List).single['id'], 'S1');
      expect(out['load_cases'], isEmpty);
      // the input map is not modified
      expect(before['members'], isEmpty);
    });

    test('assignRole reuses identical sections and numbers new ones', () {
      var model = applyTemplate({}, 'frame-building', {}, portal);
      model = assignRole(
        model,
        'column',
        section: {'kind': 'aisc', 'designation': 'W18X35'},
      );
      model = assignRole(
        model,
        'rafter',
        section: {'kind': 'aisc', 'designation': 'W18X35'},
      );
      expect((model['sections'] as List), hasLength(1));
      model = assignRole(
        model,
        'rafter',
        section: {'kind': 'aisc', 'designation': 'W21X44'},
      );
      expect((model['sections'] as List).map((s) => s['id']), ['S1', 'S2']);
      model = assignRole(model, 'column', materialId: 'S355');
      final m = StructuralModel(model);
      expect(roleAssignment(m, 'column'), ('S1', 'S355'));
      expect(roleAssignment(m, 'rafter'), ('S2', 'A992'));
      expect(roleAssignment(m, 'brace'), (null, null));
    });
  });

  group('load cases', () {
    test('upsert replaces by id, remove deletes, both clear combinations', () {
      var model = applyTemplate({}, 'frame-building', {}, portal);
      model = setCombinations(model, [
        {'id': 'L1'},
      ]);
      model = upsertLoadCase(model, {'id': 'D', 'type': 'D'});
      model = upsertLoadCase(model, {'id': 'Lr', 'type': 'Lr'});
      model = upsertLoadCase(model, {'id': 'D', 'type': 'D', 'name': 'new'});
      final m = StructuralModel(model);
      expect(m.loadCases.map((c) => c.id), ['Lr', 'D']);
      expect(m.loadCases.last.name, 'new');
      expect(m.combinations, isEmpty);
      model = setCombinations(model, [
        {
          'id': 'L1',
          'method': 'LRFD',
          'name': '1.4D',
          'status': 'NOT_VALIDATED',
        },
      ]);
      expect(StructuralModel(model).combinations.single.validated, isFalse);
      model = removeLoadCase(model, 'Lr');
      expect(StructuralModel(model).loadCases.map((c) => c.id), ['D']);
      expect(StructuralModel(model).combinations, isEmpty);
    });

    test('pressure units', () {
      expect(toDisplayPressure(0.9576052, 'US'), closeTo(20, 1e-5));
      expect(fromDisplayPressure(1, 'SI'), 1);
      expect(toDisplayForce(4448.2216152605, 'US'), closeTo(1, 1e-12));
    });
  });

  group('wizard parameters', () {
    test('lengths converted to mm, lists parsed, hidden fields left out', () {
      final p = buildTemplateParams('frame-building', {
        'roof': 'flat',
        'width': 80.0,
        'spans': '40, 40',
        'eave_height': 20.0,
        'ridge_height': 25.0,
        'base': 'fixed',
        'single_frame': true,
        'length': 100.0,
        'bays': 4,
        'bracing_bays': '1',
      }, 'US');
      expect(p['width'], closeTo(24384, 1e-9));
      expect(p['spans'], [closeTo(12192, 1e-9), closeTo(12192, 1e-9)]);
      expect(p.containsKey('ridge_height'), isFalse); // flat roof
      expect(p.containsKey('length'), isFalse); // single frame
      expect(p['base'], 'fixed');
    });

    test('slope percent becomes a ratio; bad lists are reported', () {
      final p = buildTemplateParams('canopy', {
        'column_height': 3.5,
        'cantilever_left': 2.0,
        'cantilever_right': 2.5,
        'slope': 5.0,
        'base': 'fixed',
        'single_frame': true,
      }, 'SI');
      expect(p['slope'], closeTo(0.05, 1e-12));
      expect(p['column_height'], 3500);
      expect(
        () => buildTemplateParams('frame-building', {
          'roof': 'flat',
          'width': 20.0,
          'spans': '10, x',
          'eave_height': 6.0,
          'base': 'pinned',
          'single_frame': true,
        }, 'SI'),
        throwsA(
          isA<FormatException>().having((e) => e.message, 'field', 'spans'),
        ),
      );
    });
  });

  group('projection', () {
    test('front view maps X right and Z up, fitted to the canvas', () {
      final m = StructuralModel(portal.model);
      final fit = FittedView(m, ViewProjection.front, const Size(500, 300));
      final base = fit.node(1)!, top = fit.node(2)!, right = fit.node(5)!;
      expect(top.dy, lessThan(base.dy)); // Z up is screen up
      expect(right.dx, greaterThan(base.dx));
      for (final n in m.nodes) {
        final p = fit.node(n.id)!;
        expect(p.dx, inInclusiveRange(0, 500));
        expect(p.dy, inInclusiveRange(0, 300));
      }
    });

    test('plan view looks down on Z', () {
      const v = ViewProjection.plan;
      expect(v.rotate(0, 1000, 0).dy, closeTo(1000, 1e-9));
      expect(v.rotate(0, 0, 1000).dy, closeTo(0, 1e-9));
    });

    test('picking finds the member under the pointer', () {
      final m = StructuralModel(portal.model);
      final fit = FittedView(m, ViewProjection.front, const Size(500, 300));
      final mid = (fit.node(1)! + fit.node(2)!) / 2;
      expect(fit.pick(mid)!.id, 1);
      expect(fit.pick(const Offset(250, 299)), isNull);
      expect(
        distanceToSegment(const Offset(0, 5), Offset.zero, const Offset(10, 0)),
        5,
      );
    });

    test('member length', () {
      final m = StructuralModel(portal.model);
      expect(
        memberLength(m, m.members[1]),
        closeTo(math.sqrt(12000 * 12000 + 1200 * 1200), 1e-6),
      );
    });
  });

  group('design lengths', () {
    final model = {
      'members': [
        {'id': 1, 'role': 'column'},
        {'id': 2, 'role': 'rafter'},
        {'id': 3, 'role': 'column'},
      ],
      'member_design': [
        {'member': 2, 'lb_pos': 1500.0},
      ],
    };

    test('set per role, keep other roles, clear when empty', () {
      final m = setRoleDesignLengths(model, 'column', {
        'lc_minor': 2000.0,
        'lb_pos': null,
      });
      expect(m['member_design'], [
        {'member': 2, 'lb_pos': 1500.0},
        {'member': 1, 'lc_minor': 2000.0},
        {'member': 3, 'lc_minor': 2000.0},
      ]);
      expect(roleDesignLengths(m, 'column'), {
        'lc_major': null,
        'lc_minor': 2000.0,
        'lb_pos': null,
        'lb_neg': null,
      });
      expect(roleDesignLengths(m, 'rafter')['lb_pos'], 1500.0);
      final cleared = setRoleDesignLengths(m, 'column', {});
      expect(cleared['member_design'], [
        {'member': 2, 'lb_pos': 1500.0},
      ]);
      // the input is not changed
      expect((model['member_design'] as List).length, 1);
    });

    test('lengths that differ within a role read as unset', () {
      final m = {
        ...model,
        'member_design': [
          {'member': 1, 'lb_pos': 1000.0},
          {'member': 3, 'lb_pos': 2000.0},
        ],
      };
      expect(roleDesignLengths(m, 'column')['lb_pos'], isNull);
    });
  });
}
