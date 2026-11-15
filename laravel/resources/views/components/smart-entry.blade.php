@props(['id' => 'combined-scan', 'standalone' => false])
@once
@push('scripts')<script src="{{ asset('js/universal.js') }}?v={{ filemtime(public_path('js/universal.js')) }}" defer></script>@endpush
@endonce
<section class="smart-entry" data-smart-entry data-auth="{{ auth()->check()?'1':'0' }}" data-detect-url="{{ route('smart.detect') }}" data-run-url="{{ route('smart.run') }}"
 data-restart-url="{{ route('smart.index') }}"
 data-labels="{{ json_encode([
    ...\Illuminate\Support\Arr::only(__('smart'), ['detecting', 'scanning', 'detected', 'error', 'clipboard_hint',
        'login', 'invalid', 'confidence', 'confidence_note', 'confidence_values', 'scanners', 'coverage', 'ambiguous', 'again', 'choose', 'technical']), 'action' => __('experience.recommended'), 'result' => __('experience.result'),
    'why' => __('product.why'), 'expert' => __('experience.expert_tools'), 'registration_title' => __('domain.title'),
    'registration_signals' => __('domain.evidence'), 'file_title' => __('file.coverage_title'),
    'file_local' => __('file.local_title'), 'file_reputation' => __('file.reputation'),
    'speech' => [
        'listen' => __('experience.listen'), 'stop' => __('experience.stop_playback'), 'playing' => __('experience.listening'),
        'unavailable' => __('fraud.speech_unavailable'), 'error' => __('fraud.speech_error'),
        'url' => asset('js/fraud-speech.mjs').'?v='.filemtime(public_path('js/fraud-speech.mjs')),
    ],
    'advice' => [
        'now' => __('fraud.now'), 'banner_title' => __('fraud.banner_title'), 'banner' => __('fraud.banner'),
        'lost_title' => __('fraud.lost_title'), 'bank_first' => __('fraud.bank_first'), 'report_second' => __('fraud.report_second'),
        'find_bank' => __('fraud.find_bank'), 'reporting' => __('fraud.reporting'), 'reporting_empty' => __('fraud.reporting_empty'),
        'psd_unavailable' => __('fraud.psd_unavailable'), 'source' => __('fraud.source'), 'directory_url' => route('directory.index', ['type' => 'bank']),
    ],
], JSON_UNESCAPED_UNICODE) }}">
<header class="smart-entry__heading"><span class="smart-mark" aria-hidden="true">+</span><div>@if($standalone)<h1>{{ __('smart.title') }}</h1>@else<h2>{{ __('smart.title') }}</h2>@endif<p>{{ __('smart.intro') }}</p></div></header>
<form class="smart-entry__form" method="POST" enctype="multipart/form-data" action="{{ route('smart.detect') }}" data-smart-form autocomplete="off">@csrf
<div class="smart-inputs" data-smart-inputs>
<div class="smart-text">
<label for="{{ $id }}-text">{{ __('smart.input') }}</label>
<textarea id="{{ $id }}-text" name="text" rows="4" maxlength="10000" dir="auto" placeholder="{{ __('smart.placeholder') }}" aria-describedby="{{ $id }}-privacy"></textarea>
<button class="button button-secondary" type="button" data-smart-paste>{{ __('smart.clipboard') }}</button>
</div>
<x-file-picker :id="$id.'-file'" :label="__('interaction.upload.file')" :hint="__('interaction.upload.formats_smart')" managed />
<div class="smart-input-footer">
    <p class="field-hint" id="{{ $id }}-privacy">{{ __('smart.privacy') }}</p>
    @guest<p>{{ __('smart.login') }} <a href="{{ route('auth.google') }}">{{ __('smart.login_button') }}</a></p>@endguest
    <button class="button button-primary" type="submit" data-smart-detect>{{ __('smart.detect') }}</button>
</div>
</div>
<section class="smart-review" data-smart-review hidden>
<div><h3 data-smart-detected></h3><p data-smart-note></p></div>
<details data-smart-override><summary>{{ __('smart.override') }}</summary><fieldset data-smart-options><legend>{{ __('smart.choose') }}</legend></fieldset></details>
<div data-smart-expert hidden></div>
<label class="consent-label"><input name="confirmed" type="checkbox" value="1" data-smart-confirm><span>{{ __('smart.confirmed') }}</span></label>
<label class="consent-label" data-smart-permission="providers"><input name="consent" type="checkbox" value="1"><span>{{ __('smart.providers') }}</span></label>
<label class="consent-label" data-smart-permission="dns"><input name="dns_consent" type="checkbox" value="1"><span>{{ __('smart.dns') }}</span></label>
<div data-smart-permission="breach" hidden><p>{{ __('smart.breach_question') }}</p><label class="consent-label"><input name="breach_consent" type="checkbox" value="1"><span>{{ __('smart.breach_permission') }}</span></label></div>
<label class="consent-label" data-smart-permission="registration" hidden><input name="lookup_consent" type="checkbox" value="1"><span>{{ __('smart.registration_permission') }}</span></label>
<div class="action-row"><button type="submit" class="button button-primary" data-smart-run>{{ __('smart.continue') }}</button><button type="button" class="button button-secondary" data-smart-reset>{{ __('smart.again') }}</button></div>
</section>
<p data-smart-status role="status" aria-live="polite"></p>
</form>
</section>
