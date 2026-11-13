@extends('layouts.app')

@section('title', __('file.title'))

@section('content')
<div class="scan-page" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <a href="/scan" class="back-link">{{ __('file.back') }}</a>
    <div class="scan-page__header">
        <div class="scan-page__icon"><x-icon name="file" /></div>
        <h1>{{ __('file.title') }}</h1>
        <p>{{ __('file.description') }}</p>
    </div>

    <form method="POST" action="/scan/file" class="scan-form" enctype="multipart/form-data">
        @csrf
        <div class="form-group">
            <label for="file">{{ __('file.upload') }}</label>
            <div class="file-upload">
                <input type="file" data-max-size="16777216" id="file" name="file" required>
                <label for="file" class="file-upload__label">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12"/>
                    </svg>
                    <span class="file-upload__text">{{ __('file.choose') }}</span>
                </label>
            </div>
        </div>

        <div class="consent-box">
            <label class="consent-label">
                <input type="checkbox" name="consent" value="1">
                <span class="consent-text">
                    {{ __('file.consent') }}
                </span>
            </label>
        </div>

        <button type="submit" class="btn btn--primary btn--lg btn--block">{{ __('file.submit') }}</button>
    </form>
    <p class="scan-help"><x-icon name="lock" /> {{ __('file.privacy') }}</p>
</div>
@endsection
