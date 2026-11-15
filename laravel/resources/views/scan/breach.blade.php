@extends('layouts.app')
@section('title', __('breach.title'))
@section('content')
<div class="interface-page scan-shell">
  <header class="interface-heading">
    <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
    <h1>{{ __('breach.title') }}</h1>
    <p>{{ __('breach.description') }}</p>
  </header>

  <section>
    <div>

      <div>
        <h2>{{ __('breach.email') }}</h2>
        <span>{{ app()->getLocale() === 'ar' ? 'التحقق من ظهور حسابك في تسريبات المواقع السابقة' : 'Check if your account appeared in known database breaches' }}</span>
      </div>
    </div>

    <form class="scan-form" method="POST" action="/scan/breach">
      @csrf

      <div>
        <label for="email">{{ __('breach.email') }}</label>
        <input
          type="email"
          id="email"
          name="email"
          maxlength="255"
          spellcheck="false"
          autocapitalize="none"
          dir="ltr"
          lang="en"
          class="ltr-data"
          required
          placeholder="user@example.com"

        >
      </div>

      <div>
        <label class="consent-label">
          <input type="checkbox" name="consent" value="1">
          <span>
            {{ __('breach.consent') }}
          </span>
        </label>
      </div>

      <div>
        <button class="button button-primary" type="submit">

          <span>{{ __('breach.submit') }}</span>
        </button>
      </div>
    </form>

    <div>
      <span>{{ __('breach.privacy') }}</span>
      <span>
        {{ __('breach.attribution') }}
        <a href="https://haveibeenpwned.com/" target="_blank" rel="noreferrer">Have I Been Pwned</a>
      </span>
    </div>
  </section>

  <section data-password-exposure data-consent-url="{{ route('account.password-consent') }}" data-messages="{{ json_encode(__('breach.password'), JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE) }}">
    <div>

      <div>
        <h2>{{ __('breach.password.title') }}</h2>
        <span>{{ __('breach.password.description') }}</span>
      </div>
    </div>

    <div>

      <span>{{ __('breach.password.warning') }}</span>
    </div>

    <form data-password-form autocomplete="off">
      <div>
        <label for="exposure-secret">{{ __('breach.password.label') }}</label>
        {{-- No name attribute: even without JavaScript this cannot submit a password. --}}
        <input type="password"
          id="exposure-secret"
          data-password-input
          autocomplete="off"
          spellcheck="false"
          dir="ltr"
          lang="en"
          class="ltr-data"
          maxlength="4096"
          disabled required
          placeholder="••••••••••••"

        >
      </div>

      <div>
        <label>
          <input type="checkbox" data-password-consent disabled>
          <span>
            {{ __('breach.password.consent') }}
          </span>
        </label>
      </div>

      <div>
        <button type="submit" data-password-submit disabled>

          <span>{{ __('breach.password.submit') }}</span>
        </button>
      </div>
    </form>

    <p role="status" aria-live="polite" data-password-status>
      {{ __('breach.password.unsupported') }}
    </p>

    <div>
      <span>{{ __('breach.password.privacy') }}</span>
      <a href="https://haveibeenpwned.com/Passwords" target="_blank" rel="noreferrer">
        {{ __('breach.password.attribution') }}
      </a>
    </div>
  </section>
</div>

<script type="module" src="{{ asset('js/password-exposure.mjs') }}?v={{ filemtime(public_path('js/password-exposure.mjs')) }}"></script>
@endsection
