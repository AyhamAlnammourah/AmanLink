@extends('layouts.app')
@section('title', __('file.title'))
@section('content')
<div class="interface-page scan-shell">
  <header class="interface-heading">
    <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
    <h1>{{ __('file.title') }}</h1>
    <p>{{ __('file.description') }}</p>
  </header>

  <section>
    <form class="scan-form" method="POST" action="/scan/file" enctype="multipart/form-data">
      @csrf

      <x-file-picker id="file-input" :label="__('interaction.upload.file')" :hint="__('interaction.upload.formats_file')" :limit="16777216" required />

      <div>
        <label class="consent-label">
          <input type="checkbox" name="consent" value="1">
          <div>
            <span>{{ __('file.consent') }}</span>
          </div>
        </label>
      </div>

      <div>
        <button class="button button-primary" type="submit">

          <span>{{ __('file.submit') }}</span>
        </button>
      </div>
    </form>
  </section>

  <section>
    <div>
      <div>

        <div>
          <h3>
            {{ app()->getLocale() === 'ar' ? 'بروتوكول التعامل الآمن مع المرفقات المشبوهة' : 'Citizen Safety Protocol for Suspicious Files' }}
          </h3>
          <span>{{ app()->getLocale() === 'ar' ? 'إرشادات مبسطة لحماية حاسوبك وهاتفك' : 'Ergonomic guidance for safe handling' }}</span>
        </div>
      </div>
    </div>

    <div class="tip-list">
      <div class="tip">
        <div>1</div>
        <strong>{{ app()->getLocale() === 'ar' ? 'إياك والنقر المزدوج' : 'Do NOT Double Click' }}</strong>
        <p>
          {{ app()->getLocale() === 'ar' ? 'لا تحاول فتح الملف "لمعرفة ما بداخله". النقر المزدوج قد يُنشط البرمجية الضارة فوراً في خلفية النظام.' : 'Never attempt to open the file to inspect it. Double-clicking may trigger embedded macros or executable droppers immediately.' }}
        </p>
      </div>

      <div class="tip">
        <div>2</div>
        <strong>{{ app()->getLocale() === 'ar' ? 'احذف الملف فوراً' : 'Safely Delete Artifact' }}</strong>
        <p>
          {{ app()->getLocale() === 'ar' ? 'احذف الملف نهائياً من مجلد التنزيلات (Shift + Delete) ثم أفرغ سلة المهملات على الفور.' : 'Use Shift+Delete to permanently purge the file from your local Downloads folder, then empty the Recycle Bin.' }}
        </p>
      </div>

      <div class="tip">
        <div>3</div>
        <strong>{{ app()->getLocale() === 'ar' ? 'أبلغ جهة عملك أو الأمن' : 'Report Incident' }}</strong>
        <p>
          {{ app()->getLocale() === 'ar' ? 'إذا وصلك الملف على بريد العمل، أبلغ مسؤول تكنولوجيا المعلومات فوراً لمنع انتشار العدوى في الشبكة.' : 'If received at work, immediately notify your IT security department. Citizens may log an inquiry with the Cybercrime Unit.' }}
        </p>
      </div>
    </div>
  </section>
</div>
@endsection
