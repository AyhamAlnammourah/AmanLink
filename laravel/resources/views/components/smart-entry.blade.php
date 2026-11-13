@props(['id'=>'smart-scan'])
@once
@push('styles')<link rel="stylesheet" href="{{ asset('css/universal.css') }}?v={{ filemtime(public_path('css/universal.css')) }}">@endpush
@push('scripts')<script src="{{ asset('js/universal.js') }}?v={{ filemtime(public_path('js/universal.js')) }}" defer></script>@endpush
@endonce
<section class="smart-entry" data-smart-entry data-auth="{{ auth()->check()?'1':'0' }}" data-detect-url="{{ route('smart.detect') }}" data-run-url="{{ route('smart.run') }}"
 data-labels="{{ json_encode(['detecting'=>__('smart.detecting'),'scanning'=>__('smart.scanning'),'detected'=>__('smart.detected'),'error'=>__('smart.error'),'clipboard'=>__('smart.clipboard_hint'),'login'=>__('smart.login'),'invalid'=>__('smart.invalid'),'confidence'=>__('smart.confidence'),'confidence_note'=>__('smart.confidence_note'),'confidence_values'=>__('smart.confidence_values'),'scanners'=>__('smart.scanners'),'coverage'=>__('smart.coverage'),'ambiguous'=>__('smart.ambiguous'),'choose'=>__('smart.choose'),'again'=>__('smart.again'),'expert'=>__('smart.expert'),'advice'=>['banner_title'=>__('fraud.banner_title'),'banner'=>__('fraud.banner'),'now'=>__('fraud.now'),'lost_title'=>__('fraud.lost_title'),'bank_first'=>__('fraud.bank_first'),'report_second'=>__('fraud.report_second'),'find_bank'=>__('fraud.find_bank'),'bank_empty'=>__('fraud.bank_empty'),'reporting'=>__('fraud.reporting'),'reporting_empty'=>__('fraud.reporting_empty'),'psd_unavailable'=>__('fraud.psd_unavailable'),'read'=>__('fraud.read'),'stop'=>__('fraud.stop'),'speech_unavailable'=>__('fraud.speech_unavailable'),'speech_error'=>__('fraud.speech_error'),'speech_ready'=>__('fraud.speech_ready'),'directory_url'=>route('directory.index',['type'=>'bank']),'speech_url'=>asset('js/fraud-speech.mjs').'?v='.filemtime(public_path('js/fraud-speech.mjs'))]],JSON_UNESCAPED_UNICODE) }}">
<header><span class="smart-mark" aria-hidden="true">+</span><div><h2>{{ __('smart.title') }}</h2><p>{{ __('smart.intro') }}</p></div></header>
<form method="POST" enctype="multipart/form-data" action="{{ route('smart.detect') }}" data-smart-form autocomplete="off">@csrf
<div data-smart-inputs>
<label for="{{ $id }}-text">{{ __('smart.input') }}</label><textarea id="{{ $id }}-text" name="text" rows="4" maxlength="10000" dir="auto" placeholder="{{ __('smart.placeholder') }}" aria-describedby="{{ $id }}-privacy"></textarea>
<label class="smart-drop" data-smart-drop><span>{{ __('smart.file') }}</span><input id="{{ $id }}-file" name="file" type="file" aria-label="{{ __('smart.file') }}"><small>{{ __('smart.file_hint') }}</small></label>
<div class="smart-actions"><button type="button" class="btn btn--ghost btn--sm" data-smart-paste>{{ __('smart.clipboard') }}</button><span data-smart-filename dir="auto"></span><button type="button" class="btn btn--ghost btn--sm" data-smart-remove hidden>{{ __('smart.remove') }}</button></div>
<p id="{{ $id }}-privacy" class="field-hint">{{ __('smart.privacy') }}</p>
<button type="submit" class="btn btn--primary" data-smart-detect>{{ __('smart.detect') }}</button>
@guest<p>{{ __('smart.login') }} <a href="{{ route('auth.google') }}">{{ __('smart.login_button') }}</a></p>@endguest
</div>
<section data-smart-review hidden aria-live="polite">
<h3 data-smart-detected></h3><p data-smart-note></p><div data-smart-expert></div>
<details data-smart-override><summary>{{ __('smart.override') }}</summary><fieldset data-smart-options><legend>{{ __('smart.choose') }}</legend></fieldset></details>
<label class="legal-check"><input name="confirmed" type="checkbox" value="1" data-smart-confirm><span>{{ __('smart.confirmed') }}</span></label>
<label class="legal-check" data-smart-permission="providers"><input name="consent" type="checkbox" value="1"><span>{{ __('smart.providers') }}</span></label>
<label class="legal-check" data-smart-permission="dns"><input name="dns_consent" type="checkbox" value="1"><span>{{ __('smart.dns') }}</span></label>
<div data-smart-permission="breach" hidden><p>{{ __('smart.breach_question') }}</p><label class="legal-check"><input name="breach_consent" type="checkbox" value="1"><span>{{ __('smart.breach_permission') }}</span></label></div>
<label class="legal-check" data-smart-permission="registration" hidden><input name="lookup_consent" type="checkbox" value="1"><span>{{ __('smart.registration_permission') }}</span></label>
<div class="smart-actions"><button type="submit" class="btn btn--primary" data-smart-run>{{ __('smart.continue') }}</button><button type="button" class="btn btn--ghost" data-smart-reset>{{ __('smart.again') }}</button></div>
</section>
<p data-smart-status role="status" aria-live="polite"></p>
</form>
</section>
