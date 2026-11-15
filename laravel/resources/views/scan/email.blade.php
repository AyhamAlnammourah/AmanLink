@extends('layouts.app')
@section('title', __('email.title'))
@section('content')
<div class="interface-page scan-shell">
  <header class="interface-heading">
    <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
    <h1>{{ __('email.title') }}</h1>
    <p>{{ __('email.description') }}</p>
  </header>

  <section>
    <form class="scan-form" method="POST" action="/scan/email" enctype="multipart/form-data">
      @csrf

      <x-file-picker id="email-file-input" :label="__('interaction.upload.eml')" :hint="__('interaction.upload.formats_email')" accept=".eml,message/rfc822" :limit="5242880" required />

      <div>

        <span>{{ __('email.limits') }}</span>
      </div>

      <div>
        <label class="consent-label">
          <input type="checkbox" name="dns_consent" value="1" @checked(old('dns_consent'))>
          <span>
            {{ __('email.consent') }}
          </span>
        </label>
      </div>

      <div>
        <button class="button button-primary" type="submit">

          <span>{{ __('email.submit') }}</span>
        </button>
      </div>
    </form>
  </section>

  <div>
    <div>

      <span>{{ __('email.privacy') }}</span>
    </div>
    <span>{{ app()->getLocale() === 'ar' ? 'مراجعة أكاديمية · جامعة الزرقاء' : 'Zarqa University Academic Triage' }}</span>
  </div>
</div>
@endsection
