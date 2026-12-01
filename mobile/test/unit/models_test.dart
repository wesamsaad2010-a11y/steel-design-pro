import 'package:flutter_test/flutter_test.dart';
import 'package:steel_design_pro/data/models.dart';

import '../support/fakes.dart';

void main() {
  test('document getters read the engine JSON', () {
    final doc = ProjectDocument(sampleDocument());
    expect(doc.name, 'Warehouse A');
    expect(doc.steelCode, 'AISC 360-22');
    expect(doc.loadCode, 'ASCE 7-22');
    expect(doc.method, 'LRFD');
    expect(doc.units, 'SI');
    expect(doc.updatedAt, DateTime.utc(2026, 12, 1, 10));
  });

  test('edits return copies and keep unknown fields', () {
    final raw = sampleDocument()..['future_field'] = {'a': 1};
    final doc = ProjectDocument(raw);
    final edited = doc
        .withProjectInfo({'name': 'B'})
        .withCodes(method: 'ASD')
        .withUnits('US');
    expect(doc.name, 'Warehouse A');
    expect(edited.name, 'B');
    expect(edited.method, 'ASD');
    expect(edited.units, 'US');
    expect(edited.json['future_field'], {'a': 1});
  });

  test('envelope JSON round trip', () {
    final env = envelopeOf(sampleDocument(), version: 3);
    final back = ProjectEnvelope.fromJson(env.toJson());
    expect(back.version, 3);
    expect(back.document.json, env.document.json);
  });
}
