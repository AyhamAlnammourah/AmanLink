@extends('layouts.app')
@section('title', app()->getLocale() === 'ar' ? 'مساحة الفحص' : 'Scan workspace')
@section('content')
<div class="workspace-page">
    <header class="page-intro">
        <h1>{{ app()->getLocale() === 'ar' ? 'اختر ما تريد التحقق منه.' : 'Choose what you want to check.' }}</h1>
        <p>{{ app()->getLocale() === 'ar' ? 'ابدأ بنوع المحتوى الذي وصلك. راجع خيارات الخصوصية قبل بدء الفحص.' : 'Start with the kind of content you received. Review privacy choices before running a check.' }}</p>
    </header>

    <section class="tool-section" aria-labelledby="specialist-title">
        <div class="tool-section-heading">
            <div>
                <h2 id="specialist-title">{{ __('interface.checks.specialists') }}</h2>
            </div>
            <a class="text-link" href="{{ route('profile.index') }}#history">{{ __('product.history') }} <span class="dir-arrow" aria-hidden="true">↗</span></a>
        </div>

        <label class="tool-search" for="tool-search">
            {{ app()->getLocale() === 'ar' ? 'ابحث عن فحص' : 'Find a check' }}
            <input id="tool-search" type="search" autocomplete="off" placeholder="{{ app()->getLocale() === 'ar' ? 'مثال: رابط، ملف، بريد' : 'For example: link, file, email' }}">
        </label>

        <div class="tool-grid">
            <a class="tool-card" href="{{ route('scan.link') }}" data-scan-card data-search="{{ app()->getLocale() === 'ar' ? 'رابط نطاق وجهة' : 'link domain destination' }}">
                <span class="tool-symbol"><x-icon name="link" /></span>
                <h3>{{ app()->getLocale() === 'ar' ? 'رابط أو نطاق' : 'Link or domain' }}</h3>
                <p>{{ app()->getLocale() === 'ar' ? 'راجع بنية الرابط والإشارات المتاحة.' : 'Review link structure and available signals.' }}</p>
            </a>
            <a class="tool-card" href="{{ route('scan.domain') }}" data-scan-card data-search="{{ app()->getLocale() === 'ar' ? 'نطاق تسجيل RDAP WHOIS خوادم الأسماء' : 'domain registration RDAP WHOIS nameservers' }}">
                <span class="tool-symbol"><x-icon name="globe" /></span>
                <h3>{{ app()->getLocale() === 'ar' ? 'تسجيل النطاق' : 'Domain registration' }}</h3>
                <p>{{ app()->getLocale() === 'ar' ? 'راجع بيانات التسجيل وخوادم الأسماء المنشورة في السجل باستخدام RDAP، أو WHOIS عند توفره كبديل.' : 'Review registration details and registry-listed nameservers via RDAP, with WHOIS fallback where supported.' }}</p>
            </a>
            <a class="tool-card" href="{{ route('message.index') }}" data-scan-card data-search="{{ app()->getLocale() === 'ar' ? 'رسالة نصية sms احتيال' : 'message text sms phishing' }}">
                <span class="tool-symbol"><x-icon name="message" /></span>
                <h3>{{ app()->getLocale() === 'ar' ? 'رسالة أو بريد' : 'Message or email' }}</h3>
                <p>{{ app()->getLocale() === 'ar' ? 'راجع صياغة الرسالة وإشارات الضغط والانتحال.' : 'Review the message and signs of pressure or impersonation.' }}</p>
            </a>
            <a class="tool-card" href="{{ route('scan.file') }}" data-scan-card data-search="{{ app()->getLocale() === 'ar' ? 'ملف مرفق مستند' : 'file attachment document' }}">
                <span class="tool-symbol"><x-icon name="file" /></span>
                <h3>{{ app()->getLocale() === 'ar' ? 'ملف أو مرفق' : 'File or attachment' }}</h3>
                <p>{{ app()->getLocale() === 'ar' ? 'افحص الخصائص والمؤشرات المتاحة دون تشغيل الملف.' : 'Check available properties and indicators without running the file.' }}</p>
            </a>
            <a class="tool-card" href="{{ route('scan.qr') }}" data-scan-card data-search="qr {{ app()->getLocale() === 'ar' ? 'رمز باركود وجهة' : 'code barcode destination' }}">
                <span class="tool-symbol"><x-icon name="qr" /></span>
                <h3>{{ app()->getLocale() === 'ar' ? 'رمز QR' : 'QR code' }}</h3>
                <p>{{ app()->getLocale() === 'ar' ? 'اعرض الوجهة التي يحتويها الرمز قبل فتحها.' : 'View the destination encoded in the code before opening it.' }}</p>
            </a>
            <a class="tool-card" href="{{ route('scan.email') }}" data-scan-card data-search="{{ app()->getLocale() === 'ar' ? 'بريد إلكتروني ترويسة مرسل' : 'email header sender authentication' }}">
                <span class="tool-symbol"><x-icon name="mail" /></span>
                <h3>{{ app()->getLocale() === 'ar' ? 'ترويسة بريد إلكتروني' : 'Email headers' }}</h3>
                <p>{{ app()->getLocale() === 'ar' ? 'راجع معلومات المرسل ونتائج المصادقة المتاحة.' : 'Review sender details and available authentication results.' }}</p>
            </a>
            <a class="tool-card" href="{{ route('scan.breach') }}" data-scan-card data-search="{{ app()->getLocale() === 'ar' ? 'تسريب حساب بريد كلمة مرور' : 'breach account email password' }}">
                <span class="tool-symbol"><x-icon name="lock" /></span>
                <h3>{{ app()->getLocale() === 'ar' ? 'تعرّض الحساب للتسريب' : 'Known breach lookup' }}</h3>
                <p>{{ app()->getLocale() === 'ar' ? 'فحص اختياري يتطلب موافقة صريحة قبل إرسال البيانات.' : 'An optional check that requires explicit consent before sharing data.' }}</p>
            </a>
        </div>
        <p class="search-empty" role="status" hidden>{{ app()->getLocale() === 'ar' ? 'لا توجد فحوص مطابقة.' : 'No matching checks.' }}</p>
    </section>

    <section class="combined-check" aria-labelledby="combined-title">
        <div class="tool-section-heading">
            <div>
                <h2 id="combined-title">{{ app()->getLocale() === 'ar' ? 'أكثر من نوع محتوى؟' : 'Have more than one kind of content?' }}</h2>
                <p>{{ app()->getLocale() === 'ar' ? 'يمكنك استخدام الفحص الموحّد لمراجعة اختيار الفحص قبل المتابعة.' : 'Use the combined entry to review the suggested check before continuing.' }}</p>
            </div>
        </div>
        <x-smart-entry id="workspace-smart" />
    </section>

    <p class="workspace-privacy">{{ app()->getLocale() === 'ar' ? 'ستظهر خيارات الموافقة قبل أي فحص خارجي. يمكنك متابعة الفحوص المحلية دون إرسال البيانات إلى مزود خارجي.' : 'Consent options appear before external checks. You can use local checks without sending data to an external provider.' }}</p>
</div>
@endsection
