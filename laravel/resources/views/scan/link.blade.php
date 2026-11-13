@extends('layouts.app')

@section('title', 'Link Scan')

@section('content')
<div class="scan-page">
    <a href="/scan" class="back-link">← Back to Scan Types</a>
    <div class="scan-page__header">
        <div class="scan-page__icon"><x-icon name="link" /></div>
        <h1>Link / Website Scan</h1>
        <p>Check any URL for phishing indicators, obfuscation, and known malicious activity.</p>
    </div>

    <form method="POST" action="/scan/link" class="scan-form">
        @csrf
        <div class="form-group">
            <label for="url">URL to Scan</label>
            <input type="text" id="url" name="url" value="{{ old('url') }}" maxlength="2000" spellcheck="false" autocapitalize="none" placeholder="example.com or https://example.com" aria-describedby="url-hint" required autofocus>
            <p id="url-hint" class="field-hint">You can paste a domain without https://. Local analysis checks the address; it does not visit the site or verify its connection.</p>
            <p class="field-hint" data-url-feedback role="status"></p><button type="button" class="btn btn--ghost btn--sm" data-use-normalized hidden>Use suggested address</button>
        </div>

        <div class="consent-box">
            <label class="consent-label">
                <input type="checkbox" name="consent" value="1">
                <span class="consent-text">
                    <strong>Enable External Intelligence</strong>
                    I consent to sending this URL to Google Safe Browsing and VirusTotal for deeper analysis.
                    Without consent, only local privacy-first analysis is performed.
                </span>
            </label>
        </div>

        <button type="submit" class="btn btn--primary btn--lg btn--block">
            <span class="btn__text">Scan Link</span>
            <span class="btn__spinner hidden">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spinner">
                    <path d="M21 12a9 9 0 11-6.219-8.56"/>
                </svg>
            </span>
        </button>
    </form>
    <p class="scan-help"><x-icon name="lock" /> Raw uploads and message text are not saved to your scan history.</p>
    <p><a class="btn btn--ghost" href="{{ route('redirects.index') }}">{{ __('redirects.title') }}</a></p>
</div>
@endsection
