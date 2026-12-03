// Display unit conversion. The engine works in mm, N, MPa and kg/m; the app
// converts only for display and input. Factors are exact by definition.

const mmPerInch = 25.4;
const mmPerFoot = 304.8;
const mpaPerKsi =
    6.894757293168361; // 1 ksi = 1000 lbf/in^2, lbf = 4.4482216152605 N
const kgPerMToLbPerFt = 0.3048 / 0.45359237;

bool isUs(String units) => units == 'US';

/// Geometry length unit for inputs: metres (SI) or feet (US).
String lengthUnit(String units) => isUs(units) ? 'ft' : 'm';

double toDisplayLength(double mm, String units) =>
    mm / (isUs(units) ? mmPerFoot : 1000.0);

double fromDisplayLength(double value, String units) =>
    value * (isUs(units) ? mmPerFoot : 1000.0);

/// Section dimension unit: mm (SI) or in (US).
String dimUnit(String units) => isUs(units) ? 'in' : 'mm';

double toDisplayDim(double mm, String units) =>
    isUs(units) ? mm / mmPerInch : mm;

double fromDisplayDim(double value, String units) =>
    isUs(units) ? value * mmPerInch : value;

/// Area load unit: kPa (SI) or psf (US). 1 psf = 0.047880259 kPa (exact
/// from 1 lbf = 4.4482216152605 N and 1 ft = 0.3048 m).
const kpaPerPsf = 4.4482216152605 / (0.3048 * 0.3048) / 1000;

String pressureUnit(String units) => isUs(units) ? 'psf' : 'kPa';

double toDisplayPressure(double kpa, String units) =>
    isUs(units) ? kpa / kpaPerPsf : kpa;

double fromDisplayPressure(double value, String units) =>
    isUs(units) ? value * kpaPerPsf : value;

/// Basic wind speed unit: m/s (SI) or mi/h (US); 1 mi/h = 0.44704 m/s exactly.
const mpsPerMph = 0.44704;

String speedUnit(String units) => isUs(units) ? 'mph' : 'm/s';

double fromDisplaySpeed(double value, String units) =>
    isUs(units) ? value * mpsPerMph : value;

double toDisplaySpeed(double mps, String units) =>
    isUs(units) ? mps / mpsPerMph : mps;

/// Force unit for results: kN (SI) or kip (US).
String forceUnit(String units) => isUs(units) ? 'kip' : 'kN';

double toDisplayForce(double newtons, String units) =>
    newtons / (isUs(units) ? 4448.2216152605 : 1000.0);

double fromDisplayForce(double value, String units) =>
    value * (isUs(units) ? 4448.2216152605 : 1000.0);

/// Moment unit for results: kN·m (SI) or kip·ft (US).
String momentUnit(String units) => isUs(units) ? 'kip·ft' : 'kN·m';

double toDisplayMoment(double nmm, String units) =>
    nmm / (isUs(units) ? 4448.2216152605 * mmPerFoot : 1e6);

double fromDisplayMoment(double value, String units) =>
    value * (isUs(units) ? 4448.2216152605 * mmPerFoot : 1e6);

/// Area: mm² (SI) or in² (US).
String areaUnit(String units) => isUs(units) ? 'in²' : 'mm²';

double toDisplayArea(double mm2, String units) =>
    isUs(units) ? mm2 / (mmPerInch * mmPerInch) : mm2;

double fromDisplayArea(double value, String units) =>
    isUs(units) ? value * mmPerInch * mmPerInch : value;

String stressUnit(String units) => isUs(units) ? 'ksi' : 'MPa';

double toDisplayStress(double mpa, String units) =>
    isUs(units) ? mpa / mpaPerKsi : mpa;

double fromDisplayStress(double value, String units) =>
    isUs(units) ? value * mpaPerKsi : value;

/// A section property shown with its unit. [power] is the length exponent
/// (1 for dimensions, 2 for area, 3 for moduli, 4 for inertia, 6 for warping).
class PropertyFormat {
  const PropertyFormat(this.key, this.label, this.power);

  final String key;
  final String label;
  final int power;

  String unit(String units) {
    if (power == 0) return isUs(units) ? 'lb/ft' : 'kg/m';
    final base = isUs(units) ? 'in' : (power == 1 ? 'mm' : 'cm');
    return power == 1 ? base : '$base${_sup[power]}';
  }

  double convert(double engineValue, String units) {
    if (power == 0) {
      return isUs(units) ? engineValue * kgPerMToLbPerFt : engineValue;
    }
    final f = isUs(units) ? mmPerInch : (power == 1 ? 1.0 : 10.0);
    var v = engineValue;
    for (var i = 0; i < power.abs(); i++) {
      v = power > 0 ? v / f : v * f;
    }
    return v;
  }

  static const _sup = {2: '²', 3: '³', 4: '⁴', 6: '⁶'};
}

const sectionPropertyFormats = <PropertyFormat>[
  PropertyFormat('weight_per_m', 'Weight', 0),
  PropertyFormat('A', 'A', 2),
  PropertyFormat('d', 'd', 1),
  PropertyFormat('bf', 'bf', 1),
  PropertyFormat('tw', 'tw', 1),
  PropertyFormat('tf', 'tf', 1),
  PropertyFormat('Ix', 'Ix', 4),
  PropertyFormat('Sx', 'Sx', 3),
  PropertyFormat('Zx', 'Zx', 3),
  PropertyFormat('rx', 'rx', 1),
  PropertyFormat('Iy', 'Iy', 4),
  PropertyFormat('Sy', 'Sy', 3),
  PropertyFormat('Zy', 'Zy', 3),
  PropertyFormat('ry', 'ry', 1),
  PropertyFormat('J', 'J', 4),
  PropertyFormat('Cw', 'Cw', 6),
  PropertyFormat('x0', 'x0 (shear centre)', 1),
];

/// Four significant figures (whole numbers from 1000 up), no trailing zeros.
String formatNumber(double v) {
  if (v == 0) return '0';
  if (v.abs() >= 1000) return v.round().toString();
  if (v.abs() < 1e-3) return v.toStringAsExponential(3);
  final s = v.toStringAsPrecision(4);
  return s.contains('.')
      ? s.replaceAll(RegExp(r'0+$'), '').replaceAll(RegExp(r'\.$'), '')
      : s;
}
