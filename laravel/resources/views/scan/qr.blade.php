@extends('layouts.app')

@section('title', __('qr.title'))

@section('content')
<div class="scan-page" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <a href="/scan" class="back-link">{{ __('qr.back') }}</a>
    <div class="scan-page__header">
        <div class="scan-page__icon"><x-icon name="qr" /></div>
        <h1>{{ __('qr.title') }}</h1>
        <p>{{ __('qr.description') }}</p>
    </div>

    <form method="POST" action="/scan/qr" class="scan-form" enctype="multipart/form-data">
        @csrf
        <div class="form-group">
            <label for="image">{{ __('qr.upload') }}</label>
            <div class="file-upload">
                <input type="file" data-max-size="5242880" id="image" name="image" accept="image/png,image/jpeg,image/webp" required>
                <label for="image" class="file-upload__label">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/>
                        <rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>
                    </svg>
                    <span class="file-upload__text">{{ __('qr.choose') }}</span>
                </label>
            </div>
        </div>

        <div class="consent-box">
            <label class="consent-label">
                <input type="checkbox" name="consent" value="1">
                <span class="consent-text">
                    {{ __('qr.consent') }}
                </span>
            </label>
        </div>

        <button type="submit" class="btn btn--primary btn--lg btn--block">{{ __('qr.submit') }}</button>
    </form>
    <section class="result-section" data-qr-camera data-camera-messages="{{ json_encode(__('qr.camera_messages')) }}">
        <h2>{{ __('qr.camera') }}</h2><p>{{ __('qr.camera_description') }}</p>
        <video playsinline muted data-qr-video hidden style="width:100%;max-height:360px"></video><canvas data-qr-canvas hidden></canvas>
        <div class="result-actions">
            <button type="button" class="btn btn--ghost" data-camera-start>{{ __('qr.camera_start') }}</button>
            <button type="button" class="btn btn--ghost" data-camera-stop>{{ __('qr.camera_stop') }}</button>
            <button type="button" class="btn btn--ghost" data-camera-torch hidden>{{ __('qr.camera_torch') }}</button>
        </div>
        <p data-camera-status role="status">{{ __('qr.camera_idle') }}</p>
        <pre class="simulation-draft" data-qr-preview dir="auto" style="white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-all;max-height:none"></pre>
        <form method="POST" action="{{ url('/scan/qr/decoded') }}" data-qr-submit hidden>@csrf<input type="hidden" name="payload"><button class="btn btn--primary">{{ __('qr.camera_submit') }}</button></form>
    </section>
    <script src="{{ asset('js/vendor/jsQR.js') }}" defer></script>
    <p class="scan-help"><x-icon name="lock" /> {{ __('qr.privacy') }}</p>
</div>
@endsection
