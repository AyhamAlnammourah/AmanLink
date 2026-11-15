@extends('layouts.app')
@section('title', __('interaction.message.title'))
@section('content')
<div class="interface-page message-page">
    <header class="interface-heading">
        <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
        <h1>{{ __('interaction.message.title') }}</h1>
        <p>{{ __('interaction.message.intro') }}</p>
    </header>

    <div class="tool-columns message-layout">
        <section aria-labelledby="message-input-title">
            <header class="interface-heading--actions">
                <h2 id="message-input-title">{{ __('interaction.message.input_title') }}</h2>
                <a class="text-link" href="#message-screenshot">{{ __('interaction.upload.screenshot') }} <x-icon name="arrow" class="dir-arrow" /></a>
            </header>
            <form class="form-stack" action="{{ route('message.analyze') }}" method="POST">
                @csrf
                <input type="hidden" name="qr_evidence" id="qr-evidence" value="">
                <div class="form-field">
                    <label for="message-text">{{ __('Review or paste the message') }}</label>
                    <textarea id="message-text" name="text" rows="7" dir="auto" maxlength="10000" required
                              aria-describedby="message-text-help">{{ old('text') }}</textarea>
                    <p class="field-hint" id="message-text-help">{{ __('Correct OCR mistakes before you analyze, especially URLs, digits, and verification codes.') }}</p>
                </div>
                <div class="form-field">
                    <label for="source">{{ __('Message source') }} <small>({{ __('For context only') }})</small></label>
                    <select id="source" name="source">
                        @foreach(['whatsapp' => 'WhatsApp', 'sms' => 'SMS', 'messenger' => 'Messenger', 'other' => 'Another source'] as $value => $label)
                            <option value="{{ $value }}" @selected(old('source', 'other') === $value)>{{ __($label) }}</option>
                        @endforeach
                    </select>
                </div>
                <label class="consent-label">
                    <input type="checkbox" name="consent" value="1">
                    <span>{{ __('message.consent') }}</span>
                </label>
                <div class="action-row">
                    <button class="button button-primary" type="submit">{{ __('Analyze the evidence') }} <x-icon name="search" /></button>
                </div>
            </form>
            <p class="page-note">{{ __('One completed analysis uses one scan credit. Uploads and message text are not saved in your history.') }}</p>
        </section>

        <div>
            <section id="message-screenshot" aria-labelledby="message-screenshot-title">
                <h2 id="message-screenshot-title">{{ __('Start with a screenshot') }}</h2>
                <p class="field-hint">{{ __('interaction.message.screenshot_help') }}</p>
                <x-file-picker id="screenshot" name="image" :label="__('interaction.upload.screenshot')"
                    :hint="__('interaction.upload.formats_image')" accept="image/png,image/jpeg,image/webp"
                    :limit="5242880" :data-extract-url="route('message.extract')" />
                <img class="message-preview" id="screenshot-preview" alt="{{ __('interface.checks.screenshot') }}" hidden>
                <div class="action-row">
                    <button class="button button-secondary" type="button" id="extract-screenshot" disabled><x-icon name="file" /> {{ __('interaction.message.extract') }}</button>
                </div>
                <p class="field-hint" id="ocr-status" role="status" data-empty-message="{{ __('interaction.message.empty_ocr') }}">{{ __('interaction.message.empty_ocr') }}</p>
                <div class="content-panel" id="qr-extraction" hidden>
                    <strong>{{ __('QR links decoded from this screenshot') }}</strong>
                    <ul id="qr-extraction-links"></ul>
                    <p>{{ __('These destinations will be compared with the links in your reviewed text. Links are not opened.') }}</p>
                </div>
            </section>

            <details class="content-panel">
                <summary>{{ __('interaction.message.evidence') }}</summary>
                <ul>
                    <li>{{ __('Pressure, payment requests, prizes, and requests to share a verification code or password.') }}</li>
                    <li>{{ __('The visible hostname and registered domain, checked together with the wording.') }}</li>
                </ul>
                <p class="page-note">{{ __('A screenshot cannot prove who sent a message or reveal a hidden clickable URL. Results describe observed evidence, not a guarantee of authenticity.') }}</p>
            </details>
        </div>
    </div>
</div>
@endsection
