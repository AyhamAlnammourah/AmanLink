@extends('layouts.app')
@section('title', __('message.input_title'))
@section('content')
<div class="interface-page scan-shell">
  <header class="interface-heading">
    <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
    <h1>{{ __('message.input_title') }}</h1>
    <p>{{ __('message.input_description') }}</p>
  </header>

  <section>
    <form class="scan-form" method="POST" action="/scan/sms">
      @csrf

      <div>
        <label for="message">
          {{ __('message.input_label') }}
        </label>
        <textarea
          id="message"
          name="message"
          rows="6"
          maxlength="5000"
          dir="auto"
          required
          autofocus
          placeholder="{{ __('message.input_label') }}"

        >{{ old('message') }}</textarea>
        <span>
          {{ app()->getLocale() === 'ar' ? 'الصق نص الرسالة كما وصلتك. يقوم النظام باستخراج الروابط وفحصها ومقارنة اسم المرسل بالسجلات الرسمية.' : 'Paste the SMS text. AmanLink parses embedded links, checks sender IDs, and evaluates social engineering cues.' }}
        </span>
      </div>

      <div>
        <label class="consent-label">
          <input type="checkbox" name="consent" value="1">
          <span>
            {{ __('message.consent') }}
          </span>
        </label>
      </div>

      <div>
        <button class="button button-primary" type="submit">

          <span>{{ __('message.submit') }}</span>
        </button>
      </div>
    </form>
  </section>

  <div>
    <div>

      <span>{{ __('message.privacy') }}</span>
    </div>
    <span>{{ app()->getLocale() === 'ar' ? 'مشروع تخرج جامعة الزرقاء' : 'Zarqa University Capstone' }}</span>
  </div>
</div>
@endsection
