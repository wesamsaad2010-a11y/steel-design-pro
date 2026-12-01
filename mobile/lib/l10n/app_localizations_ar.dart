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
}
