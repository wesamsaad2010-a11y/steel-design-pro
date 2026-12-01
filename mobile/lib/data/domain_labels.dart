// Display labels for engine enum values. Keys must match the engine's
// steel_engine.io.schema.BuildingType values.

const buildingTypes = <String>[
  'pemb',
  'industrial_factory',
  'warehouse',
  'workshop',
  'hangar',
  'shed',
  'portal_single_span',
  'portal_multi_span',
  'parking_shade',
  'carport',
  'entrance_canopy',
  'pedestrian_shade',
  'large_span_roof',
  'cantilever_canopy',
  'other',
];

const _en = <String, String>{
  'pemb': 'Pre-engineered metal building (PEMB)',
  'industrial_factory': 'Industrial factory',
  'warehouse': 'Steel warehouse',
  'workshop': 'Workshop',
  'hangar': 'Aircraft / equipment hangar',
  'shed': 'Steel shed',
  'portal_single_span': 'Single-span portal frame building',
  'portal_multi_span': 'Multi-span portal frame building',
  'parking_shade': 'Parking shade',
  'carport': 'Steel carport',
  'entrance_canopy': 'Entrance canopy',
  'pedestrian_shade': 'Pedestrian shade',
  'large_span_roof': 'Large-span steel roof',
  'cantilever_canopy': 'Cantilever steel canopy',
  'other': 'Other',
};

const _ar = <String, String>{
  'pemb': 'مبنى معدني سابق الهندسة (PEMB)',
  'industrial_factory': 'مصنع صناعي',
  'warehouse': 'مستودع معدني',
  'workshop': 'ورشة',
  'hangar': 'حظيرة طائرات / معدات',
  'shed': 'مظلة معدنية مغلقة (هنجر)',
  'portal_single_span': 'مبنى إطارات بوابية ببحر واحد',
  'portal_multi_span': 'مبنى إطارات بوابية متعدد البحور',
  'parking_shade': 'مظلة مواقف سيارات',
  'carport': 'مظلة سيارات معدنية',
  'entrance_canopy': 'مظلة مدخل',
  'pedestrian_shade': 'مظلة مشاة',
  'large_span_roof': 'سقف معدني كبير البحر',
  'cantilever_canopy': 'مظلة معدنية كابولية',
  'other': 'أخرى',
};

String buildingTypeLabel(String key, String languageCode) =>
    (languageCode == 'ar' ? _ar : _en)[key] ?? key;

const riskCategories = <String>['I', 'II', 'III', 'IV'];
const designMethods = <String>['LRFD', 'ASD'];
const unitSystems = <String>['SI', 'US'];
