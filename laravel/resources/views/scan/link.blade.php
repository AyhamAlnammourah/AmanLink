@extends('layouts.app')
@section('title', __('Link Scan'))
@section('content')
<div class="interface-page scan-shell">
  <header class="interface-heading">
    <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
    <h1>{{ __('Link / Website Scan') }}</h1>
    <p>{{ __('interface.checks.link') }}</p>
  </header>

  <section>
    <form class="scan-form" method="POST" action="/scan/link">
      @csrf

      <div>
        <label for="url">{{ __('URL to Scan') }}</label>
        <div>
          <input
            type="text"
            id="url"
            name="url"
            value="{{ old('url') }}"
            maxlength="2000"
            spellcheck="false"
            autocapitalize="none"
            dir="ltr"
            lang="en"
            class="ltr-data"
            placeholder="example.com or https://example.com"
            aria-describedby="url-hint"
            required
            autofocus

          >
        </div>
        <p id="url-hint">
          {{ app()->getLocale() === 'ar'
            ? 'يمكنك لصق النطاق بدون https://. الفحص المحلي يحلل العنوان ولا يزور الموقع أو يفتح اتصاله لحماية جهازك.'
            : 'You can paste a domain without https://. Local analysis checks the address; it does not visit the site or verify its connection.' }}
        </p>
        <p data-url-feedback role="status"></p>
        <button type="button" data-use-normalized hidden>

          <span>{{ __('Use suggested address') }}</span>
        </button>
      </div>

      <div>
        <label class="consent-label">
          <input type="checkbox" name="consent" value="1">
          <div>
            <strong>{{ __('Enable External Intelligence') }}</strong>
            <span>
              {{ __('I consent to sending this URL to Google Safe Browsing and VirusTotal for deeper analysis. Without consent, only local privacy-first analysis is performed.') }}
            </span>
          </div>
        </label>
      </div>

      <div>
        <button class="button button-primary" type="submit">

          <span>{{ __('Scan Link') }}</span>
        </button>
      </div>
    </form>
  </section>

  <div>
    <div>

      <span>{{ __('Raw uploads and message text are not saved to your scan history.') }}</span>
    </div>
    <a href="{{ route('redirects.index') }}">

      <span>{{ __('redirects.title') }}</span>
    </a>
  </div>
</div>
@endsection
