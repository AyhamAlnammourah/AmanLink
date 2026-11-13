@extends('layouts.app')

@section('title', __('domain.title'))

@section('content')
<div class="scan-page" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <a href="/scan" class="back-link">{{ __('domain.back') }}</a>
    <div class="scan-page__header">
        <div class="scan-page__icon"><x-icon name="globe" /></div>
        <h1>{{ __('domain.title') }}</h1>
        <p>{{ __('domain.description') }}</p>
    </div>

    <form method="POST" action="/scan/domain" class="scan-form">
        @csrf
        <div class="form-group">
            <label for="domain">{{ __('domain.domain') }}</label>
            <input type="text" id="domain" name="domain" value="{{ old('domain') }}" maxlength="255" spellcheck="false" autocapitalize="none" placeholder="example.com" required autofocus>
        </div>

        <p class="info-note">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>
            </svg>
            {{ __('domain.consent') }}
        </p>

        <button type="submit" class="btn btn--primary btn--lg btn--block">{{ __('domain.submit') }}</button>
    </form>
    <p class="scan-help"><x-icon name="lock" /> {{ __('domain.history_notice') }}</p>
</div>
@endsection
