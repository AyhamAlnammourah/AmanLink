@extends('layouts.app')

@section('title', __('message.input_title'))

@section('content')
<div class="scan-page" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <a href="/scan" class="back-link">{{ __('message.back') }}</a>
    <div class="scan-page__header">
        <div class="scan-page__icon"><x-icon name="message" /></div>
        <h1>{{ __('message.input_title') }}</h1>
        <p>{{ __('message.input_description') }}</p>
    </div>

    <form method="POST" action="/scan/sms" class="scan-form">
        @csrf
        <div class="form-group">
            <label for="message">{{ __('message.input_label') }}</label>
            <textarea id="message" name="message" rows="6" maxlength="5000" dir="auto" required autofocus
                placeholder="{{ __('message.input_label') }}">{{ old('message') }}</textarea>
        </div>

        <div class="consent-box">
            <label class="consent-label">
                <input type="checkbox" name="consent" value="1">
                <span class="consent-text">
                    {{ __('message.consent') }}
                </span>
            </label>
        </div>

        <button type="submit" class="btn btn--primary btn--lg btn--block">{{ __('message.submit') }}</button>
    </form>
    <p class="scan-help"><x-icon name="lock" /> {{ __('message.privacy') }}</p>
</div>
@endsection
