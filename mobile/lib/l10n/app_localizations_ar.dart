// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Arabic (`ar`).
class AppLocalizationsAr extends AppLocalizations {
  AppLocalizationsAr([String locale = 'ar']) : super(locale);

  @override
  String get appTitle => 'ستيل ديزاين برو';

  @override
  String get dashboard => 'لوحة التحكم';

  @override
  String get newProject => 'مشروع جديد';

  @override
  String get openProject => 'فتح مشروع';

  @override
  String get recentProjects => 'المشاريع الأخيرة';

  @override
  String get structuralTemplates => 'النماذج الإنشائية';

  @override
  String get sectionDatabase => 'قاعدة بيانات المقاطع';

  @override
  String get loadCalculator => 'حاسبة الأحمال';

  @override
  String get structuralAnalysis => 'التحليل الإنشائي';

  @override
  String get steelDesign => 'تصميم المنشآت المعدنية';

  @override
  String get connectionDesign => 'تصميم الوصلات';

  @override
  String get drawings => 'المخططات';

  @override
  String get reports => 'التقارير';

  @override
  String get settings => 'الإعدادات';

  @override
  String serverOnline(String version) {
    return 'محرك الحساب متصل · الإصدار $version';
  }

  @override
  String get serverOffline => 'محرك الحساب غير متصل';

  @override
  String get serverChecking => 'جارٍ فحص محرك الحساب…';

  @override
  String codesInUse(String codes) {
    return 'الكودات: $codes';
  }

  @override
  String get notImplemented => 'غير منفذ بعد';

  @override
  String plannedForPhase(int phase) {
    return 'مخطط في المرحلة $phase';
  }

  @override
  String get notImplementedBody =>
      'لا توجد حسابات في هذه الوحدة بعد. لن تصدر عنها أي نتائج هندسية حتى يتم تنفيذها والتحقق منها.';

  @override
  String get noProjects => 'لا توجد مشاريع بعد';

  @override
  String get showArchived => 'إظهار المؤرشفة';

  @override
  String get projectName => 'اسم المشروع';

  @override
  String get location => 'الموقع';

  @override
  String get client => 'العميل';

  @override
  String get engineer => 'المهندس';

  @override
  String get description => 'الوصف';

  @override
  String get buildingType => 'نوع المبنى';

  @override
  String get riskCategory => 'فئة الخطورة (ASCE 7-22 جدول 1.5-1)';

  @override
  String get designMethod => 'طريقة التصميم';

  @override
  String get unitSystem => 'نظام الوحدات';

  @override
  String get unitsSI => 'متري (SI)';

  @override
  String get unitsUS => 'إمبراطوري (US)';

  @override
  String get designCodes => 'كودات التصميم';

  @override
  String get create => 'إنشاء';

  @override
  String get save => 'حفظ';

  @override
  String get cancel => 'إلغاء';

  @override
  String get retry => 'إعادة المحاولة';

  @override
  String get duplicate => 'نسخ';

  @override
  String get archive => 'أرشفة';

  @override
  String get unarchive => 'استعادة';

  @override
  String get export => 'تصدير';

  @override
  String get import => 'استيراد';

  @override
  String get requiredField => 'حقل مطلوب';

  @override
  String tooLong(int max) {
    return 'الحد الأقصى $max حرفًا';
  }

  @override
  String get projectSaved => 'تم حفظ المشروع';

  @override
  String get projectCreated => 'تم إنشاء المشروع';

  @override
  String get projectImported => 'تم استيراد المشروع';

  @override
  String get projectExported => 'تم تصدير المشروع';

  @override
  String get projectDuplicated => 'تم نسخ المشروع';

  @override
  String get projectArchived => 'تمت أرشفة المشروع';

  @override
  String get projectRestored => 'تمت استعادة المشروع';

  @override
  String migrated(String steps) {
    return 'تمت الترقية من صيغة ملف أقدم: $steps';
  }

  @override
  String get conflict =>
      'تم تعديل هذا المشروع من مكان آخر. أعد تحميله قبل الحفظ.';

  @override
  String get offlineCached =>
      'محرك الحساب غير متصل. يتم عرض آخر نسخة محفوظة على هذا الجهاز.';

  @override
  String errorPrefix(String message) {
    return 'خطأ: $message';
  }

  @override
  String get workflow => 'مراحل العمل';

  @override
  String get archived => 'مؤرشف';

  @override
  String get revision => 'المراجعة';

  @override
  String get updated => 'آخر تحديث';

  @override
  String get theme => 'المظهر';

  @override
  String get themeSystem => 'حسب النظام';

  @override
  String get themeLight => 'فاتح';

  @override
  String get themeDark => 'داكن';

  @override
  String get language => 'اللغة';

  @override
  String get serverUrl => 'عنوان خادم محرك الحساب';

  @override
  String get serverUrlHelp =>
      'محاكي أندرويد: http://10.0.2.2:8000 · نفس الجهاز: http://localhost:8000';

  @override
  String get defaultUnits => 'الوحدات الافتراضية للمشاريع الجديدة';

  @override
  String get about => 'حول التطبيق';

  @override
  String get disclaimer =>
      'ستيل ديزاين برو أداة مساعدة هندسية. يجب مراجعة النتائج من قبل مهندس مؤهل. التقارير غير مختومة أو معتمدة من مهندس مرخص.';

  @override
  String get step1 => 'إنشاء المشروع';

  @override
  String get step2 => 'اختيار النظام الإنشائي';

  @override
  String get step3 => 'تحديد الأبعاد الهندسية';

  @override
  String get step4 => 'المواد والمقاطع';

  @override
  String get step5 => 'الركائز والوصلات';

  @override
  String get step6 => 'تحديد الأحمال';

  @override
  String get step7 => 'تراكيب الأحمال';

  @override
  String get step8 => 'تشغيل التحليل';

  @override
  String get step9 => 'مراجعة نتائج التحليل';

  @override
  String get step10 => 'تصميم العناصر المعدنية';

  @override
  String get step11 => 'تصميم الوصلات';

  @override
  String get step12 => 'إنشاء المخططات';

  @override
  String get step13 => 'تقرير PDF';

  @override
  String get done => 'مكتمل';

  @override
  String get edit => 'تعديل';

  @override
  String andMore(int count) {
    return '…و$count أخرى';
  }

  @override
  String get assignHelp =>
      'اختر قطاعًا ومادة لكل نوع من العناصر. كل عناصر هذا النوع تأخذ نفس الاختيار. المحرك يراجع القطاعات عند الحفظ.';

  @override
  String get assignmentsSaved => 'تم حفظ القطاعات والمواد';

  @override
  String get baseFixed => 'موثوق (ثابت)';

  @override
  String get basePinned => 'مفصلي';

  @override
  String get calculateProperties => 'احسب الخواص';

  @override
  String get choose => 'اختيار';

  @override
  String get chooseSection => 'اختر قطاعًا';

  @override
  String get coldFormedNote =>
      'الأبعاد من الخارج للخارج مع سمك المعدن t ونصف قطر الثني الداخلي R. هذه خواص القطاع الكامل فقط؛ العروض الفعالة (AISI S100) تُحسب ضمن تصميم العناصر في المرحلة 5.';

  @override
  String get dashedUnassigned => 'متقطع: بدون قطاع بعد';

  @override
  String get dimBottomFlangeThickness => 'سمك الشفة السفلية';

  @override
  String get dimBottomFlangeWidth => 'عرض الشفة السفلية';

  @override
  String get dimDepth => 'العمق';

  @override
  String get dimFlangeWidth => 'عرض الشفة';

  @override
  String get dimInsideRadius => 'نصف قطر الثني الداخلي R';

  @override
  String get dimLip => 'الشفة الطرفية (Lip)';

  @override
  String get dimThickness => 'السمك t';

  @override
  String get dimTopFlangeThickness => 'سمك الشفة العلوية';

  @override
  String get dimTopFlangeWidth => 'عرض الشفة العلوية';

  @override
  String get dimWebThickness => 'سمك الجذع';

  @override
  String get elementFrame => 'عنصر إطاري';

  @override
  String get elementTruss => 'عنصر جمالون (محوري فقط)';

  @override
  String get fieldBase => 'قواعد الأعمدة';

  @override
  String get fieldBays => 'عدد البواكي';

  @override
  String get fieldBracingBays => 'البواكي المربوطة (Bracing)';

  @override
  String get fieldCantileverLeft => 'الكابولي يسار';

  @override
  String get fieldCantileverRight => 'الكابولي يمين';

  @override
  String get fieldColumnHeight => 'ارتفاع العمود';

  @override
  String get fieldDepth => 'عمق الجمالون';

  @override
  String get fieldEaveHeight => 'ارتفاع الحافة (Eave)';

  @override
  String get fieldLength => 'طول المبنى';

  @override
  String get fieldPanels => 'عدد الألواح (Panels)';

  @override
  String get fieldPattern => 'نوع الجمالون';

  @override
  String get fieldRidgeHeight => 'ارتفاع القمة (Ridge)';

  @override
  String get fieldRoof => 'شكل السقف';

  @override
  String get fieldSingleFrame => 'إطار ثنائي الأبعاد واحد فقط';

  @override
  String get fieldSlope => 'ميل السقف';

  @override
  String get fieldSpan => 'البحر';

  @override
  String get fieldSpans => 'البحور على العرض';

  @override
  String get fieldWidth => 'عرض المبنى';

  @override
  String get generateGeometry => 'إنشاء الشكل الهندسي';

  @override
  String get generatePreview => 'معاينة';

  @override
  String get geometrySaved => 'تم حفظ الشكل الهندسي في المشروع';

  @override
  String get geometryWizard => 'قوالب الشكل الهندسي';

  @override
  String get helpBracingBays =>
      'أرقام البواكي التي بها تربيط X للسقف والحوائط، مثل 1, 8';

  @override
  String get helpRidgeHeight => 'للسقف أحادي الميل: الحافة العالية';

  @override
  String get helpSlope => 'الارتفاع لكل مسافة أفقية باتجاه +X، مثل 5 = 5 %';

  @override
  String get helpSpans => 'اتركه فارغًا لبحر واحد، أو اكتب العروض مثل 12, 12';

  @override
  String invalidList(String field) {
    return 'راجع القائمة في “$field”';
  }

  @override
  String get invalidNumber => 'أدخل رقمًا';

  @override
  String issueCount(String code, int count) {
    return '$code · $count';
  }

  @override
  String get lengthLabel => 'الطول';

  @override
  String get material => 'المادة';

  @override
  String get member => 'العنصر';

  @override
  String memberCount(int count) {
    return '$count عنصر';
  }

  @override
  String get mixed => 'مختلط';

  @override
  String get modelCheck => 'فحص النموذج';

  @override
  String get modelCheckOffline => 'فحص النموذج يحتاج خادم المحرك.';

  @override
  String get modelCheckPassed => 'لا توجد مشاكل في النموذج';

  @override
  String modelCheckSummary(int errors, int warnings) {
    return '$errors أخطاء · $warnings تحذيرات';
  }

  @override
  String modelCounts(int nodes, int members, int supports) {
    return '$nodes عقدة · $members عنصر · $supports ركيزة';
  }

  @override
  String get mustBePositive => 'يجب أن يكون أكبر من صفر';

  @override
  String get noGeometry => 'لا يوجد شكل هندسي بعد';

  @override
  String get noGeometryHelp => 'أنشئ مبنى إطارات أو مظلة أو جمالون من قالب.';

  @override
  String get noSectionSources => 'لا توجد مصادر قطاعات متاحة على خادم المحرك.';

  @override
  String get noSectionsFound => 'لا توجد قطاعات مطابقة';

  @override
  String get nodes => 'العقد';

  @override
  String get notAssigned => 'غير محدد';

  @override
  String get notImported => 'غير مستورد';

  @override
  String get notValidated => 'غير متحقق منه';

  @override
  String get plane2d => 'إطار ثنائي الأبعاد (XZ)';

  @override
  String get plane3d => 'نموذج ثلاثي الأبعاد';

  @override
  String get preview => 'معاينة';

  @override
  String get regenerateGeometry => 'تغيير الشكل الهندسي';

  @override
  String get replace => 'استبدال';

  @override
  String replaceGeometryBody(int count) {
    return 'المشروع به $count عنصر بالفعل. الحفظ يستبدل العقد والعناصر والركائز ومعها اختيارات القطاعات. تعريفات القطاعات تبقى كما هي.';
  }

  @override
  String get replaceGeometryTitle => 'استبدال الشكل الهندسي الحالي؟';

  @override
  String get resetView => 'إعادة ضبط العرض';

  @override
  String get roleBeam => 'الكمرات';

  @override
  String get roleBrace => 'التربيط';

  @override
  String get roleColumn => 'الأعمدة';

  @override
  String get roleEaveStrut => 'مدادات الحافة';

  @override
  String get roleOther => 'أخرى';

  @override
  String get roleRafter => 'الرافترات';

  @override
  String get roleStrut => 'المدادات';

  @override
  String get roleTrussChord => 'أوتار الجمالون';

  @override
  String get roleTrussWeb => 'أعضاء جذع الجمالون';

  @override
  String get roofFlat => 'مسطح';

  @override
  String get roofGable => 'جمالوني (ميلين)';

  @override
  String get roofMonoSlope => 'أحادي الميل';

  @override
  String get saveToProject => 'حفظ في المشروع';

  @override
  String get searchSections => 'ابحث، مثل W18 أو IPE 300';

  @override
  String get section => 'القطاع';

  @override
  String get sectionFamily => 'نوع القطاع';

  @override
  String get sectionsAndMaterials => 'القطاعات والمواد';

  @override
  String get sourceLabel => 'المصدر';

  @override
  String get structuralModel => 'النموذج الإنشائي';

  @override
  String get sumFrameSpacing => 'المسافة بين الإطارات';

  @override
  String get sumFrames => 'الإطارات';

  @override
  String get sumPanelLength => 'طول اللوح';

  @override
  String get sumRoofSlope => 'ميل السقف';

  @override
  String get sumRoofSlopeLeft => 'ميل السقف الأيسر';

  @override
  String get sumRoofSlopeRight => 'ميل السقف الأيمن';

  @override
  String get sumSpans => 'البحور';

  @override
  String get templateCanopy => 'مظلة';

  @override
  String get templateFrameBuilding => 'مبنى إطارات';

  @override
  String get templateNote =>
      'القوالب تنشئ العقد والعناصر والركائز فقط. القطاعات والأحمال والتحليل تأتي بعد ذلك؛ لا شيء هنا نتيجة تصميم.';

  @override
  String get templateTruss => 'جمالون';

  @override
  String get useSection => 'استخدم هذا القطاع';

  @override
  String get view3d => 'عرض ثلاثي الأبعاد';

  @override
  String get viewFront => 'واجهة أمامية (XZ)';

  @override
  String get viewHint2d =>
      'اسحب للتحريك · قرّب بإصبعين أو بالعجلة · المس عنصرًا';

  @override
  String get viewHint3d =>
      'اسحب للتدوير · إصبعان للتحريك · قرّب بإصبعين أو بالعجلة · المس عنصرًا';

  @override
  String get viewPlan => 'مسقط أفقي (XY)';

  @override
  String get viewSide => 'واجهة جانبية (YZ)';

  @override
  String get addAreaLoad => 'حمل مساحي (ميت / حي)';

  @override
  String get addRoofLive => 'الحمل الحي للسقف';

  @override
  String get addSeismic => 'الزلازل (القوة الجانبية المكافئة)';

  @override
  String get applyReduction => 'تطبيق التخفيض حسب البند 4.8 (R1, R2)';

  @override
  String get areaLoad => 'الحمل المساحي';

  @override
  String get areaLoadHelp =>
      'حمل لأسفل على السقف، مثل الصاج والمدادات أو الأحمال الإضافية (Collateral)';

  @override
  String get combinationsHelp =>
      'التركيبات حسب ASCE 7-22 البند 2.3 (LRFD) أو 2.4 (ASD) حسب طريقة التصميم في المشروع. أحمال الثلج والمطر مؤجلة.';

  @override
  String combinationsSaved(int count) {
    return 'تم حفظ $count تركيبة';
  }

  @override
  String combinationsTitle(String method) {
    return 'تركيبات الأحمال ($method)';
  }

  @override
  String get delete => 'حذف';

  @override
  String get deleteLoadCaseBody =>
      'ستُحذف أحماله، ويجب إعادة إنشاء تركيبات الأحمال.';

  @override
  String deleteLoadCaseTitle(String id) {
    return 'حذف حالة التحميل $id؟';
  }

  @override
  String get generateCombinations => 'إنشاء التركيبات';

  @override
  String get includeSelfWeight => 'تضمين الوزن الذاتي للعناصر';

  @override
  String get invalidCaseId => 'استخدم من 1 إلى 20 حرفًا أو رقمًا أو _ . + -';

  @override
  String get liveFactorReduced => 'استخدام 0.5L في التركيبات 3a و4a و6';

  @override
  String get liveFactorReducedHelp =>
      'ASCE 7-22 البند 2.3.1 الاستثناء 1: فقط إذا كان Lo ≤ 100 psf، وليس للجراجات أو أماكن التجمعات';

  @override
  String get loadCaseDeleted => 'تم حذف حالة التحميل';

  @override
  String get loadCaseId => 'اسم حالة التحميل (ID)';

  @override
  String get loadCaseName => 'الوصف';

  @override
  String get loadCaseNameHelp => 'مثل: الصاج والمدادات، الأحمال الإضافية';

  @override
  String get loadCaseSaved => 'تم حفظ حالة التحميل';

  @override
  String get loadCases => 'حالات التحميل';

  @override
  String loadCounts(int members, int nodes) {
    return '$members حمل على العناصر · $nodes حمل على العقد';
  }

  @override
  String loadDiagram(String id) {
    return 'أحمال الحالة $id';
  }

  @override
  String get loadType => 'نوع الحمل (ASCE 7-22 البند 2.2)';

  @override
  String get loads => 'الأحمال';

  @override
  String loadsCount(int count) {
    return 'الأحمال ($count)';
  }

  @override
  String get loadsIntro =>
      'كل أداة تنشئ حالات تحميل من مدخلاتك وتسجل المدخلات ومعادلات الكود المستخدمة. القيم المعلّمة \"غير متحقق منه\" ما زالت تحتاج مراجعة على الكود. اضغط على العين لرسم الحالة على النموذج.';

  @override
  String get loadsNeedGeometry => 'أنشئ الشكل الهندسي أولًا.';

  @override
  String get noCombinations => 'لا توجد تركيبات بعد';

  @override
  String get noLoadCases => 'لا توجد حالات تحميل بعد';

  @override
  String get perHorizontalArea => 'لكل مساحة أفقية (مسقط)';

  @override
  String get perHorizontalAreaHelp =>
      'مغلق: لكل مساحة السقف المائل (الأحمال الميتة). مفتوح: لكل مساحة المسقط (الحي، المطر).';

  @override
  String get periodEbf => 'إطار مربوط لا مركزي أو مقيد الانبعاج (فولاذ)';

  @override
  String get periodMomentFrame => 'إطار مقاوم للعزوم (فولاذ)';

  @override
  String get periodOther => 'كل الأنظمة الأخرى (مثل التربيط المركزي)';

  @override
  String get periodType => 'نوع المنشأ لحساب Ta (جدول 12.8-2)';

  @override
  String get redundancyFactor => 'معامل الوفرة ρ (البند 12.3.4)';

  @override
  String get replaceLoadCaseBody =>
      'ستُستبدل أحمال هذه الحالة، ويجب إعادة إنشاء التركيبات.';

  @override
  String replaceLoadCaseTitle(String id) {
    return 'استبدال حالة التحميل $id؟';
  }

  @override
  String get responseFactor => 'معامل تعديل الاستجابة R';

  @override
  String get responseFactorHelp =>
      'من جدول 12.2-1 لنظام مقاومة الزلازل (مثل 3.5 للإطارات العادية المقاومة للعزوم؛ راجع حدود الارتفاع)';

  @override
  String riskCategoryUsed(String cat) {
    return 'معامل الأهمية Ie من فئة المخاطر للمشروع $cat (جدول 1.5-2)';
  }

  @override
  String get roofLiveHelp =>
      'Lo = 20 psf (0.96 kPa) للأسقف العادية المسطحة أو المائلة أو المنحنية (جدول 4.3-1)، لكل مساحة المسقط.';

  @override
  String get seismicHelp =>
      'أدخل SDS وSD1 وS1 وTL للموقع من أداة ASCE Hazard Tool أو الكود المحلي. البرنامج لا يفترضها أبدًا. الزمن الدوري يُحسب من Ta وCu (لا يوجد تحليل بعد).';

  @override
  String get seismicWeight => 'الوزن الزلزالي الفعال W';

  @override
  String get showOnModel => 'عرض على النموذج';

  @override
  String get tributaryWidth => 'عرض التحميل';

  @override
  String get tributaryWidthHelp => 'إطار واحد: المسافة بين الإطارات المجاورة';

  @override
  String get typeDead => 'ميت (D)';

  @override
  String get typeLive => 'حي (L)';

  @override
  String get typeRain => 'مطر (R)';

  @override
  String get typeRoofLive => 'حي للسقف (Lr)';

  @override
  String get typeSeismic => 'زلازل (E)';

  @override
  String get typeSnow => 'ثلج (S)';

  @override
  String get typeWind => 'رياح (W)';

  @override
  String get addWind => 'الرياح (مبانٍ منخفضة، الفصل 28)';

  @override
  String get windHelp =>
      'طريقة الغلاف (Envelope) في الفصل 28 من ASCE 7-22 للإطارات: كل حالات التحميل الأساسية في الشكل 28.3-1 مع +GCpi و-GCpi. أدخل V وفئة التعرض من بيانات موقعك (مثل SBC 301 أو ASCE Hazard Tool)، والبرنامج لا يفترضها أبدًا.';

  @override
  String windSpeed(String unit) {
    return 'سرعة الرياح الأساسية V ($unit)';
  }

  @override
  String get exposure => 'فئة التعرض (البند 26.7)';

  @override
  String get enclosure => 'تصنيف الانغلاق (البند 26.12)';

  @override
  String get enclosed => 'مغلق (GCpi ±0.18)';

  @override
  String get partiallyEnclosed => 'مغلق جزئيًا (GCpi ±0.55)';

  @override
  String get partiallyOpen => 'مفتوح جزئيًا (GCpi ±0.18)';

  @override
  String get kzt => 'معامل الطبوغرافيا Kzt (البند 26.8)';

  @override
  String get groundElevation => 'منسوب الأرض فوق سطح البحر (م)، اختياري';

  @override
  String get groundElevationHelp =>
      'إذا تُرك فارغًا يكون Ke = 1.0 (البند 26.9)';

  @override
  String get buildingLength => 'طول المبنى';

  @override
  String get endFrame => 'إطار طرفي (بجوار الحائط الطرفي)';

  @override
  String get includeMinimumWind => 'إضافة الحد الأدنى للحمل حسب البند 28.3.6';

  @override
  String windCasesSaved(int count) {
    return 'تم حفظ $count حالة تحميل للرياح';
  }

  @override
  String get replaceWindTitle => 'استبدال حالات تحميل الرياح؟';

  @override
  String get replaceWindBody =>
      'سيتم استبدال حالات تحميل الرياح الحالية، ويجب إعادة إنشاء تركيبات الأحمال.';

  @override
  String get includeMemberSelfWeight => 'تضمين الوزن الذاتي للعناصر';

  @override
  String get includeMemberSelfWeightHelp =>
      'يضيف التحليل وزن كل عنصر له قطاع ومادة إلى حالة الحمل الميت هذه.';

  @override
  String get analysis => 'التحليل';

  @override
  String get analysisIntro =>
      'تحليل مرن خطي لحالات الأحمال وتوافيقها. تُحسب النتائج عند الطلب ولا تُحفظ في ملف المشروع.';

  @override
  String get analysisNeedsLoads =>
      'أضف حالات الأحمال (والتوافيق) قبل تشغيل التحليل.';

  @override
  String get secondOrder => 'تحليل من الدرجة الثانية (P-Δ و P-δ)';

  @override
  String get secondOrderHelp =>
      'يحل كل توفيقة على حدة، لذلك هو أبطأ. تخفيضات الجساءة والأحمال الافتراضية لطريقة التحليل المباشر في AISC غير مطبقة بعد (المرحلة 5).';

  @override
  String get runAnalysis => 'تشغيل التحليل';

  @override
  String get analysisRunning => 'جارٍ التحليل…';

  @override
  String get resultSet => 'مجموعة النتائج';

  @override
  String get combinationsGroup => 'توفيقة';

  @override
  String get caseGroup => 'حالة حمل';

  @override
  String get modeDeformed => 'الشكل المشوه';

  @override
  String maxDisplacementAt(String value, int node) {
    return 'أقصى إزاحة $value عند العقدة $node';
  }

  @override
  String equilibriumOk(String ratio) {
    return 'فحص الاتزان ناجح (المتبقي $ratio)';
  }

  @override
  String equilibriumFailed(String ratio) {
    return 'فحص الاتزان فشل (المتبقي $ratio)';
  }

  @override
  String secondOrderInfo(int iterations, String amp) {
    return 'الدرجة الثانية: $iterations تكرار، تكبير الإزاحة $amp';
  }

  @override
  String get reactions => 'ردود الأفعال';

  @override
  String get node => 'العقدة';

  @override
  String memberValues(int id) {
    return 'العنصر $id: القوى الداخلية';
  }

  @override
  String get tapMemberForValues =>
      'اضغط على عنصر في النموذج لعرض قواه الداخلية.';

  @override
  String get resultSigns =>
      'N > 0 شد. القوى في المحاور المحلية للعنصر، ومخططات العزوم مرسومة في جهة الشد. الشكل المشوه مكبَّر.';

  @override
  String stationX(String unit) {
    return 'x ($unit)';
  }

  @override
  String resultsUseUnvalidated(String cases) {
    return 'بعض حالات الأحمال المستخدمة هنا غير معتمدة (NOT VALIDATED)، لذا هذه النتائج غير معتمدة أيضًا: $cases';
  }

  @override
  String get design => 'التصميم';

  @override
  String get designIntro =>
      'تصميم العناصر حسب AISC 360-22 بطريقة التحليل المباشر: كل توفيقة تُحلَّل من الدرجة الثانية بجساءة مخفضة وأحمال افتراضية، وكل عنصر يُفحص عند كل نقطة نتائج.';

  @override
  String designNeedsCombos(String method) {
    return 'ولّد توافيق الأحمال بطريقة $method أولاً (صفحة الأحمال).';
  }

  @override
  String get designLengths => 'أطوال الانبعاج والأطوال غير المدعومة';

  @override
  String get designLengthsHelp =>
      'اترك الحقل فارغًا لاستخدام طول العنصر. K = 1 في طريقة التحليل المباشر. تُعتبر الدعامات الجانبية متساوية التباعد.';

  @override
  String lcMajor(String unit) {
    return 'Lc حول x-x، في المستوى ($unit)';
  }

  @override
  String lcMinor(String unit) {
    return 'Lc حول y-y، خارج المستوى ($unit)';
  }

  @override
  String lbPos(String unit) {
    return 'Lb، الشفة في اتجاه +z المحلي: أعلى الكمرات والروافد ($unit)';
  }

  @override
  String lbNeg(String unit) {
    return 'Lb، الشفة في اتجاه −z المحلي: أسفل الكمرات والروافد ($unit)';
  }

  @override
  String get memberLength => 'طول العنصر';

  @override
  String get serviceabilityLimits => 'حدود حالة الاستخدام (معايير المشروع)';

  @override
  String get serviceabilityHelp =>
      'لا تحدد AISC 360-22 ولا ASCE 7-22 قيمًا رقمية لهذه الفحوص: أدخل معايير مشروعك.';

  @override
  String get verticalRatio => 'الترخيم الرأسي تحت L وLr وS: الطول / ';

  @override
  String get driftRatio => 'إزاحة الأعمدة تحت W: الارتفاع / ';

  @override
  String get windFactor => 'معامل على حالات W لفحص الإزاحة';

  @override
  String get runDesign => 'تشغيل التصميم';

  @override
  String get designRunning => 'جارٍ تحليل كل التوافيق وفحص العناصر…';

  @override
  String designSummary(int pass, int fail, int other) {
    return '$pass ناجح · $fail فاشل · $other غير مفحوص';
  }

  @override
  String get checkTension => 'شد';

  @override
  String get checkCompression => 'ضغط';

  @override
  String get checkFlexureMajor => 'انحناء x-x';

  @override
  String get checkFlexureMinor => 'انحناء y-y';

  @override
  String get checkShearMajor => 'قص، العصب';

  @override
  String get checkShearMinor => 'قص، الشفتان';

  @override
  String get checkCombined => 'محوري + انحناء';

  @override
  String get statusPass => 'ناجح';

  @override
  String get statusFail => 'فاشل';

  @override
  String get statusNotChecked => 'غير مفحوص';

  @override
  String get statusError => 'خطأ';

  @override
  String checkAt(String combination, String x) {
    return '$combination، x = $x';
  }

  @override
  String get serviceability => 'حالة الاستخدام';

  @override
  String get deflectionVertical => 'رأسي';

  @override
  String get deflectionDrift => 'إزاحة جانبية';

  @override
  String get designLegend =>
      'أخضر ≤ 0.9 · برتقالي 0.9–1.0 · أحمر > 1.0 أو خطأ · رمادي غير مفحوص';

  @override
  String designRuns(int count) {
    return '$count تحليل من الدرجة الثانية';
  }

  @override
  String get designLengthsSaved => 'تم حفظ أطوال التصميم';

  @override
  String get purlins => 'مدادات السقف والجدران';

  @override
  String get purlinsSubtitle => 'قطاعات C و Z مشكّلة على البارد، AISI S100-16';

  @override
  String get purlinsIntro =>
      'تصميم مداد سقف أو مداد جدار مشكّل على البارد، بسيط الارتكاز، حسب AISI S100-16 (2020) بطريقة المقاومة المباشرة (DSM). الانبعاج الموضعي والتشوّهي يُحسبان بطريقة الشرائح المحدودة. قيم الرياح للموقع تدخلها أنت.';

  @override
  String get purlinRoof => 'مداد سقف';

  @override
  String get purlinWall => 'مداد جدار';

  @override
  String get cfLippedC => 'C بحافة مقواة';

  @override
  String get cfLippedZ => 'Z بحافة مقواة';

  @override
  String get cfDepth => 'العمق D';

  @override
  String get cfFlange => 'عرض الشفة B';

  @override
  String get cfLip => 'الحافة المقواة';

  @override
  String get cfThickness => 'السُمك t';

  @override
  String get cfRadius => 'نصف قطر الثني الداخلي R';

  @override
  String get purlinSpacing => 'التباعد (العرض المحمَّل)';

  @override
  String get bridgingLines => 'خطوط التربيط في البحر الواحد';

  @override
  String get loadsUnfactored => 'الأحمال (غير مصعّدة، على سطح التغطية)';

  @override
  String get deadCladding => 'الحمل الميت: التغطية والخدمات بدون الوزن الذاتي';

  @override
  String get roofLive => 'الحمل الحي للسقف Lr';

  @override
  String get windToward => 'الرياح باتجاه التغطية (صفر أو أكثر)';

  @override
  String get windAway => 'الرياح بعيدًا عن التغطية (صفر أو أقل)';

  @override
  String get windCcHelper => 'ضغوط الرياح من ASCE 7-22 الفصل 30';

  @override
  String get windCcHelp =>
      'المكونات والتغطية، الجزء 1 (h حتى 18.3 م). مساحة الرياح الفعالة = البحر × الأكبر من التباعد و البحر/3. اختر المنطقة التي يقع فيها العنصر لملء ضغطي الرياح.';

  @override
  String get calculatePressures => 'احسب الضغوط';

  @override
  String windZone(String zone) {
    return 'المنطقة $zone';
  }

  @override
  String get rMethod => 'الرفع بطريقة R (البند I6.2.1)';

  @override
  String get rMethodHelp =>
      'تُستخدم فقط إذا تحققت شروط الألواح والمسامير في البند I6.2.1. غير ذلك يُفحص الرفع للانبعاج الجانبي الالتوائي بين خطوط التربيط.';

  @override
  String get insulationThickness => 'سُمك العزل';

  @override
  String get deflectionLimitLive => 'حد الترخيم تحت Lr: البحر /';

  @override
  String get deflectionLimitWind => 'حد الترخيم تحت الرياح: البحر /';

  @override
  String get purlinSaved => 'تم حفظ مدخلات المداد';

  @override
  String get checkSection => 'افحص القطاع';

  @override
  String get purlinScope =>
      'غير مشمول: البحور المستمرة أو المتداخلة، تكسّر العصب عند الركائز (G5)، رياح الأسقف الأكثر ميلًا من 27°، وتقييد الدوران من ألواح التغطية.';

  @override
  String get checkFlexureIn => 'الانحناء، الحمل باتجاه التغطية';

  @override
  String get checkFlexureOut => 'الانحناء، الحمل بعيدًا عن التغطية';

  @override
  String get checkShear => 'القص';

  @override
  String get checkBendingShear => 'الانحناء مع القص';

  @override
  String get checkDeflection => 'الترخيم';

  @override
  String get elasticBuckling => 'الانبعاج المرن (طريقة الشرائح المحدودة)';

  @override
  String get statusNotApplicable => 'غير قابل للتطبيق';

  @override
  String get notesTitle => 'ملاحظات';

  @override
  String get mustBeNonNegative => 'يجب أن تكون صفرًا أو أكثر';

  @override
  String get mustBeNonPositive => 'يجب أن تكون صفرًا أو أقل';

  @override
  String get roofAngle => 'زاوية السقف (°)';

  @override
  String get windDeflectionFactor => 'معامل الرياح للترخيم (0 إلى 1)';

  @override
  String get mustBeAtMostOne => 'يجب أن تكون 1 أو أقل';

  @override
  String get connections => 'الوصلات';

  @override
  String get connectionsSubtitle =>
      'لوح القص، لوح التربيط، لوح القاعدة واللوح الطرفي';

  @override
  String get connectionsIntro =>
      'تصميم الوصلات حسب AISC 360-22 الفصل J ودليلي التصميم AISC 1 و4 وACI 318-19 الفصل 17. أدخل القوى المطلوبة من التحليل (مصعّدة لـ LRFD، وتوليفات أحمال الخدمة لـ ASD). أي حالة حدية غير منفّذة تظهر كـ «غير منفّذ» وتُعلَّم الوصلة «غير مكتملة».';

  @override
  String get connShearTab => 'وصلة قص بلوح';

  @override
  String get connGusset => 'gusset التربيط';

  @override
  String get connBasePlate => 'لوح القاعدة';

  @override
  String get connForces => 'القوى المطلوبة';

  @override
  String get connBolts => 'المسامير';

  @override
  String get connPlates => 'الألواح والعناصر';

  @override
  String get connWelds => 'اللحام';

  @override
  String get connConcrete => 'الركيزة الخرسانية';

  @override
  String get connRods => 'مسامير التثبيت';

  @override
  String get basePlateScope =>
      'قاعدة مفصلية لعمود مقطع I (قوة محورية وقص بدون عزم). المسامير في خطين على جانبي الجذع. تثبيت المسامير في الخرسانة (ACI 318-19 الفصل 17) يستخدم الأحمال المصعّدة، لذلك يُفحص بطريقة LRFD فقط.';

  @override
  String get checkConnection => 'افحص الوصلة';

  @override
  String get connectionSaved => 'تم حفظ مدخلات الوصلة';

  @override
  String get statusIncomplete => 'غير مكتمل';

  @override
  String get cfShear => 'القص V';

  @override
  String get cfTension => 'الشد';

  @override
  String get cfCompression => 'الضغط';

  @override
  String get cfBolt => 'مقاس المسمار';

  @override
  String get cfBoltGroup => 'مجموعة المسمار (جدول J3.2)';

  @override
  String get cfThreadsExcluded => 'القلاووظ خارج مستوى القص';

  @override
  String get cfBoltsInLine => 'عدد المسامير';

  @override
  String get cfPitch => 'تباعد المسامير';

  @override
  String get cfGauge => 'التباعد بين خطوط المسامير';

  @override
  String get cfLines => 'خطوط المسامير عرضيًا';

  @override
  String get cfBoltsPerLine => 'مسامير في كل خط';

  @override
  String get cfShearPlanes => 'مستويات القص';

  @override
  String get cfSlipCritical => 'مقاوم للانزلاق (J3.9)';

  @override
  String get cfSurface => 'فئة سطح التلامس';

  @override
  String get cfDeformation => 'تشوّه الثقب عند حمل الخدمة معتبر في التصميم';

  @override
  String get cfPlateThickness => 'سُمك اللوح';

  @override
  String get cfPlateMaterial => 'مادة اللوح';

  @override
  String get cfEdgeVertical => 'مسافة الحافة العلوية والسفلية للوح';

  @override
  String get cfEdgePlate => 'مسافة حافة اللوح بعد خط المسامير';

  @override
  String get cfWeldToBolts => 'المسافة من خط اللحام لخط المسامير a';

  @override
  String get cfBeamWeb => 'سُمك عصب الكمرة tw';

  @override
  String get cfBeamMaterial => 'مادة الكمرة';

  @override
  String get cfEdgeBeam => 'المسافة من طرف الكمرة لخط المسامير';

  @override
  String get cfSupportThickness => 'سُمك العنصر الحامل';

  @override
  String get cfGussetThickness => 'سُمك الـ gusset';

  @override
  String get cfGussetMaterial => 'مادة الـ gusset';

  @override
  String get cfEdgeEnd => 'مسافة نهاية الـ gusset';

  @override
  String get cfEdgeSide => 'مسافة الحافة الجانبية (خط واحد)';

  @override
  String get cfUnbracedLength => 'طول الـ gusset غير المقيد L';

  @override
  String get cfKFactor => 'معامل الطول الفعال K';

  @override
  String get cfBraceThickness => 'سُمك عنصر التربيط الموصول';

  @override
  String get cfBraceMaterial => 'مادة التربيط';

  @override
  String get cfBraceEdgeEnd => 'مسافة نهاية التربيط';

  @override
  String get cfWeld => 'مقاس لحام الزاوية';

  @override
  String get cfWeldLength => 'طول اللحام في كل جانب';

  @override
  String get cfWeldAngle => 'الزاوية بين القوة واللحام (°)';

  @override
  String get cfFexx => 'مقاومة الإلكترود FEXX';

  @override
  String get cfPlateB => 'عرض اللوح B';

  @override
  String get cfPlateN => 'طول اللوح N';

  @override
  String get cfPedestalB => 'عرض الركيزة الخرسانية';

  @override
  String get cfPedestalN => 'طول الركيزة الخرسانية';

  @override
  String get cfFc => 'مقاومة الخرسانة f\'c';

  @override
  String get cfRods => 'عدد مسامير التثبيت';

  @override
  String get cfRodDiameter => 'قطر المسمار';

  @override
  String get cfRodGrade => 'رتبة المسمار';

  @override
  String get cfShearByRods => 'القص تتحمله مسامير التثبيت';

  @override
  String get ccBolts => 'المسامير: القص والارتكاز والتمزق';

  @override
  String get ccSlip => 'مقاومة الانزلاق';

  @override
  String get ccPlateShearYielding => 'خضوع اللوح بالقص';

  @override
  String get ccPlateShearRupture => 'تمزق اللوح بالقص';

  @override
  String get ccBlockShear => 'قص الكتلة';

  @override
  String get ccBraceBlockShear => 'قص الكتلة في التربيط';

  @override
  String get ccPlateFlexYielding =>
      'انحناء اللوح (خضوع أو انبعاج جانبي التوائي)';

  @override
  String get ccPlateFlexRupture => 'تمزق اللوح بالانحناء';

  @override
  String get ccTensionYielding => 'خضوع الـ gusset بالشد (Whitmore)';

  @override
  String get ccTensionRupture => 'تمزق الـ gusset بالشد (Whitmore)';

  @override
  String get ccCompression => 'ضغط الـ gusset';

  @override
  String get ccWeld => 'اللحام';

  @override
  String get ccConcreteBearing => 'ارتكاز الخرسانة';

  @override
  String get ccRodTension => 'شد مسمار التثبيت';

  @override
  String get ccRodShear => 'قص مسمار التثبيت';

  @override
  String get ccRodCombined => 'شد مسمار التثبيت مع القص';

  @override
  String get endPlateScope =>
      'لوح طرفي ممتد (دليل التصميم AISC 4، لوح سميك): الجمالون مع شفة العمود (الركبة) أو الجمالون مع الجمالون (وصلة الكمرة). العزم والقص فقط؛ القوة المحورية في الجمالون غير مأخوذة.';

  @override
  String get connEndPlate => 'لوح طرفي';

  @override
  String get connBeam => 'الكمرة (الجمالون)';

  @override
  String get connColumn => 'العمود';

  @override
  String get cfConfiguration => 'نوع الوصلة (4E، 4ES، 8ES)';

  @override
  String get cfMoment => 'العزم عند وجه العمود';

  @override
  String get cfBeamDepth => 'عمق الكمرة d';

  @override
  String get cfBeamFlangeWidth => 'عرض شفة الكمرة bf';

  @override
  String get cfBeamFlangeThickness => 'سمك شفة الكمرة tf';

  @override
  String get cfEndPlateWidth => 'عرض اللوح الطرفي bp';

  @override
  String get cfPfOuter => 'من الشفة إلى صف المسامير الخارجي pfo';

  @override
  String get cfPfInner => 'من الشفة إلى صف المسامير الداخلي pfi';

  @override
  String get cfEdgeDe => 'من الصف الخارجي إلى حافة اللوح de';

  @override
  String get cfPb => 'المسافة بين صفي المسامير pb (8ES)';

  @override
  String get cfStiffenerThickness => 'سمك مقوّي اللوح الطرفي (4ES، 8ES)';

  @override
  String get cfStiffenerMaterial => 'مادة المقوّي';

  @override
  String get cfFlangeWeld => 'لحام شفة زاوي (0 = لحام اختراق كامل)';

  @override
  String get cfWebWeld => 'لحام الجذع الزاوي (من الجانبين)';

  @override
  String get cfSplice => 'وصلة مع لوح طرفي مماثل (بدون عمود)';

  @override
  String get cfColumnDepth => 'عمق العمود dc';

  @override
  String get cfColumnFlangeWidth => 'عرض شفة العمود bfc';

  @override
  String get cfColumnFlangeThickness => 'سمك شفة العمود tfc';

  @override
  String get cfColumnWeb => 'سمك جذع العمود twc';

  @override
  String get cfColumnK => 'kc للعمود (من وجه الشفة إلى نهاية لحام الجذع)';

  @override
  String get cfColumnMaterial => 'مادة العمود';

  @override
  String get cfColumnStiffened => 'مقوّيات العمود (ألواح الاستمرارية)';

  @override
  String get cfColumnStiffenerThickness => 'سمك مقوّيات العمود';

  @override
  String get cfNearColumnTop => 'شفة الكمرة أقرب من dc لأعلى العمود';

  @override
  String get cfColumnAxial => 'القوة المحورية في العمود';

  @override
  String get cfColDepth => 'عمق العمود d';

  @override
  String get cfColFlangeWidth => 'عرض شفة العمود bf';

  @override
  String get cfColWeb => 'سمك جذع العمود tw';

  @override
  String get cfRodGauge => 'المسافة بين خطي المسامير عبر الجذع';

  @override
  String get cfRodPitch => 'المسافة بين المسامير على امتداد الجذع';

  @override
  String get cfEmbedment => 'طول التثبيت الفعّال hef';

  @override
  String get cfBearingArea => 'مساحة الارتكاز الصافية للصامولة Abrg';

  @override
  String get cfCracked => 'خرسانة متشققة تحت أحمال الخدمة';

  @override
  String get cfSupplementary => 'يوجد تسليح إضافي';

  @override
  String get cfGroutPad => 'طبقة جراوت تحت اللوح';

  @override
  String get cfConcreteDepth => 'عمق الخرسانة ha';

  @override
  String get cfShearAlongN => 'القص في اتجاه طول اللوح N';

  @override
  String get ccBoltRupture => 'انقطاع المسامير بدون رفع';

  @override
  String get ccEndPlateYielding => 'خضوع اللوح الطرفي (لوح سميك)';

  @override
  String get ccExtShearYielding => 'خضوع الجزء الممتد بالقص';

  @override
  String get ccExtShearRupture => 'انقطاع الجزء الممتد بالقص';

  @override
  String get ccStiffenerThickness => 'سمك المقوّي';

  @override
  String get ccStiffenerBuckling => 'الانبعاج الموضعي للمقوّي';

  @override
  String get ccBoltShear => 'مسامير الضغط في القص';

  @override
  String get ccPlateBearing => 'ارتكاز المسامير على اللوح الطرفي';

  @override
  String get ccColumnFlangeBearing => 'ارتكاز المسامير على شفة العمود';

  @override
  String get ccFlangeWeld => 'لحام الشفة';

  @override
  String get ccWebWeldTension => 'لحام الجذع عند مسامير الشد';

  @override
  String get ccWebWeldShear => 'لحام الجذع في القص';

  @override
  String get ccColumnFlangeYielding => 'خضوع شفة العمود';

  @override
  String get ccColumnWebYielding => 'الخضوع الموضعي لجذع العمود';

  @override
  String get ccColumnWebBuckling => 'انبعاج جذع العمود';

  @override
  String get ccColumnWebCrippling => 'تكسّر جذع العمود';

  @override
  String get ccPanelZone => 'قص منطقة اللوح';

  @override
  String get ccPlateBendingCompression => 'انحناء لوح القاعدة (الارتكاز)';

  @override
  String get ccPlateBendingUplift => 'انحناء لوح القاعدة (الشد)';

  @override
  String get ccAnchorSteelTension => 'حديد المسمار في الشد (ACI)';

  @override
  String get ccAnchorBreakoutTension => 'انفصال الخرسانة في الشد';

  @override
  String get ccAnchorPullout => 'انسحاب المسمار';

  @override
  String get ccAnchorSideBlowout => 'انفجار الوجه الجانبي';

  @override
  String get ccAnchorSteelShear => 'حديد المسمار في القص (ACI)';

  @override
  String get ccAnchorBreakoutShear => 'انفصال الخرسانة في القص';

  @override
  String get ccAnchorPryout => 'اقتلاع الخرسانة';

  @override
  String get ccAnchorInteraction => 'تداخل الشد والقص (ACI 17.8)';

  @override
  String get drawingsSubtitle =>
      'مخططات عامة وجداول وتفاصيل وصلات بصيغ PDF وDXF وSVG وPNG';

  @override
  String get drawingsIntro =>
      'تُنتج المخططات من آخر نسخة محفوظة للمشروع، فاحفظ تعديلاتك قبل المعاينة أو التصدير.';

  @override
  String get drawingsKindGa => 'المخططات العامة';

  @override
  String get drawingsKindSchedule => 'الجداول';

  @override
  String get drawingsKindDetail => 'تفاصيل الوصلات';

  @override
  String get drawingNotAvailable => 'غير متاح';

  @override
  String drawingSheetOf(int n, int count) {
    return 'اللوحة $n من $count';
  }

  @override
  String get drawingExportSet => 'تصدير المجموعة كاملة (PDF)';

  @override
  String drawingSaved(String name) {
    return 'تم حفظ $name';
  }

  @override
  String get drawingSelect => 'اختر مخططًا لمعاينته';

  @override
  String get drawingPreviewZoom => 'قرّب بالإصبعين أو بعجلة الفأرة';

  @override
  String get drawingsReviewNote =>
      'للمراجعة فقط: غير صالحة للتنفيذ حتى يراجعها ويعتمدها المهندس المسؤول.';

  @override
  String get reportsSubtitle =>
      'تقرير الحسابات (PDF) وكل نتيجة مربوطة بالتركيبة والبند';

  @override
  String get reportIntro =>
      'التقرير بيتعمل من المشروع المحفوظ. المحرك بيعيد التحليل وتصميم العناصر والمدادات والوصلات، فاحفظ تعديلاتك الأول. النماذج ثلاثية الأبعاد الكبيرة بتاخد ثواني.';

  @override
  String get reportContents => 'المحتويات';

  @override
  String get reportContentsList =>
      'الغلاف والفهرس، بيانات المشروع، الأكواد، الفرضيات، الهندسة، المواد، القطاعات، الأحمال (رياح، ثلج، زلازل)، التركيبات، طريقة التحليل، ردود الأفعال، الإزاحات، مخططات القوى (N وV وM وT)، تصميم العناصر والفحوص الحاكمة، المدادات، الوصلات، نسب الإجهاد، فحوص الترخيم، الرسومات، القيود والملخص النهائي.';

  @override
  String get reportIncludeDrawings => 'إرفاق الرسومات';

  @override
  String get reportIncludeDrawingsHelp =>
      'يضيف لوحات الرسومات المتاحة كصفحات A3 في آخر التقرير';

  @override
  String get reportGenerate => 'إنشاء التقرير (PDF)';

  @override
  String get reportGenerating => 'جاري الإنشاء...';

  @override
  String get reportStatusPass => 'كل العناصر المفحوصة ناجحة';

  @override
  String get reportStatusFail => 'فيه عناصر فاشلة: راجع التقرير';

  @override
  String get reportStatusNotValidated =>
      'العناصر المفحوصة ناجحة، لكن فيه نتائج NOT VALIDATED';

  @override
  String get reportStatusIncomplete =>
      'غير مكتمل: فيه حسابات ما اشتغلتش أو بنود مش مفحوصة';

  @override
  String reportFacts(int pages, int items, int fails, String ratio) {
    return '$pages صفحة · $items عنصر مصمم · $fails فاشل · أكبر نسبة $ratio';
  }

  @override
  String get reportSaveAgain => 'حفظ الـ PDF تاني';

  @override
  String get reportReviewNote =>
      'مخرجات برنامج: لم يراجعها أو يعتمدها أو يختمها مهندس. لازم يراجعها المهندس المسؤول قبل أي استخدام في التنفيذ.';

  @override
  String sectionsNextStep(int count) {
    return '$count عنصر لسه من غير قطاع';
  }

  @override
  String get sectionsNextStepPreview =>
      'ده طبيعي بعد إنشاء الهندسة: القوالب بتعمل العناصر من غير مقاسات. اضغط حفظ في المشروع، وبعدين من شاشة النموذج افتح «القطاعات والمواد» وحدد قطاع ومادة لكل نوع (الأعمدة، الرفترات، التربيط، الـ struts). التحليل والتصميم محتاجينهم.';

  @override
  String get sectionsNextStepModel =>
      'حدد قطاع ومادة لكل نوع (الأعمدة، الرفترات، التربيط، الـ struts) من «القطاعات والمواد». التحليل والتصميم محتاجينهم.';

  @override
  String get assignSectionsNow => 'تحديد القطاعات والمواد';

  @override
  String get createProjectFirst => 'اعمل مشروع أو افتح مشروع الأول';

  @override
  String chooseProjectFor(String module) {
    return '$module: اختار المشروع';
  }
}
