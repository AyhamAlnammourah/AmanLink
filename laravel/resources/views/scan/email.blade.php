@extends('layouts.app')

@section('title', __('email.title'))

@section('content')
<div class="scan-page" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <a href="/scan" class="back-link">{{ __('email.back') }}</a>
    <div class="scan-page__header">
        <div class="scan-page__icon"><x-icon name="mail" /></div>
        <h1>{{ __('email.title') }}</h1>
        <p>{{ __('email.description') }}</p>
    </div>

    <form method="POST" action="/scan/email" class="scan-form" enctype="multipart/form-data">
        @csrf
        <div class="form-group">
            <label for="file">{{ __('email.upload') }}</label>
            <div class="file-upload">
                <input type="file" data-max-size="5242880" id="file" name="file" accept=".eml,message/rfc822" required>
                <label for="file" class="file-upload__label">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
                        <path d="M22 6l-10 7L2 6"/>
                    </svg>
                    <span class="file-upload__text">{{ __('email.choose') }}</span>
                </label>
            </div>
        </div>

        <p class="info-note">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>
            </svg>
            {{ __('email.limits') }}
        </p>

        <label class="consent-label"><input type="checkbox" name="dns_consent" value="1" @checked(old('dns_consent'))> {{ __('email.consent') }}</label>
        <button type="submit" class="btn btn--primary btn--lg btn--block">{{ __('email.submit') }}</button>
    </form>
    <p class="scan-help"><x-icon name="lock" /> {{ __('email.privacy') }}</p>
</div>
@endsection
