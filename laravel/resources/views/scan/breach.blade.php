@extends('layouts.app')
@section('title', __('breach.title'))
@section('content')
<div class="scan-page" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <a href="/scan" class="back-link">{{ __('breach.back') }}</a>
    <div class="scan-page__header"><div class="scan-page__icon"><x-icon name="shield" /></div>
        <h1>{{ __('breach.title') }}</h1><p>{{ __('breach.description') }}</p>
    </div>
    <form method="POST" action="/scan/breach" class="scan-form">
        @csrf
        <div class="form-group"><label for="email">{{ __('breach.email') }}</label>
            <input type="email" id="email" name="email" maxlength="255" spellcheck="false" autocapitalize="none" required>
        </div>
        <label class="consent-label"><input type="checkbox" name="consent" value="1"> {{ __('breach.consent') }}</label>
        <button type="submit" class="btn btn--primary btn--lg btn--block">{{ __('breach.submit') }}</button>
    </form>
    <p class="privacy-notice">{{ __('breach.privacy') }}</p>
    <p>{{ __('breach.attribution') }} <a href="https://haveibeenpwned.com/" rel="noreferrer">Have I Been Pwned</a></p>

    <section class="result-section" data-password-exposure data-consent-url="{{ route('account.password-consent') }}" data-messages="{{ json_encode(__('breach.password'), JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE) }}">
        <h2>{{ __('breach.password.title') }}</h2>
        <p>{{ __('breach.password.description') }}</p>
        <p class="info-note">{{ __('breach.password.warning') }}</p>
        <form data-password-form autocomplete="off">
            <div class="form-group"><label for="exposure-secret">{{ __('breach.password.label') }}</label>
                {{-- No name attribute: even without JavaScript this cannot submit a password. --}}
                <input type="password" id="exposure-secret" data-password-input autocomplete="off" spellcheck="false" maxlength="4096" disabled required>
            </div>
            <label class="consent-label"><input type="checkbox" data-password-consent disabled> {{ __('breach.password.consent') }}</label>
            <button type="submit" data-password-submit class="btn btn--primary" disabled>{{ __('breach.password.submit') }}</button>
        </form>
        <p role="status" aria-live="polite" data-password-status>{{ __('breach.password.unsupported') }}</p>
        <p>{{ __('breach.password.privacy') }}</p>
        <a href="https://haveibeenpwned.com/Passwords" rel="noreferrer">{{ __('breach.password.attribution') }}</a>
    </section>
</div>
<script type="module" src="{{ asset('js/password-exposure.mjs') }}?v={{ filemtime(public_path('js/password-exposure.mjs')) }}"></script>
@endsection

