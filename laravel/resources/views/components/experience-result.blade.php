@props(['result', 'presentation', 'fragments' => [], 'casePayload' => null])
<section class="experience-result" data-experience-mode="{{ $presentation['expert'] ? 'expert' : 'normal' }}" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <p>{{ __('experience.mode') }}: <strong>{{ __($presentation['expert'] ? 'experience.expert' : 'experience.normal') }}</strong> · <a href="{{ route('profile.index') }}#experience">{{ __('experience.change') }}</a></p>
    <p class="field-hint">{{ __('experience.before_scan') }}</p>
    <div class="result-banner result-banner--{{ $presentation['tone'] }}">
        <span class="experience-verdict-icon" aria-hidden="true">{{ $result['threat_level'] === 'no_warning' && $presentation['tone'] !== 'inconclusive' ? '✓' : '!' }}</span>
        <div class="result-banner__content"><h1 class="result-banner__title">{{ $presentation['title'] }}</h1>
        <p class="result-banner__summary" data-result-summary>{{ $presentation['summary'] }}</p></div>
    </div>
    @if(!empty($presentation['reasons']))<section class="result-section result-reasons"><h2>{{ __('product.why') }}</h2><ul>@foreach($presentation['reasons'] as $reason)<li>{{ $reason }}</li>@endforeach</ul></section>@endif
    <section class="result-section experience-action" data-recommended-action><h2>{{ __('experience.recommended') }}</h2><p>{{ $presentation['action'] }}</p></section>
    <x-fraud-advice :advice="$presentation['fraud_advice']" />
    <div class="result-actions"><button type="button" class="btn btn--ghost" data-read-result>{{ __('experience.read') }}</button><button type="button" class="btn btn--ghost" data-speech-stop>{{ __('experience.stop_reading') }}</button></div>
    @if($result['scan_type'] === 'qr' && !$presentation['expert'])
        <section class="result-section"><h2>{{ __('qr.full_url') }}</h2>
        @forelse($presentation['qr_previews'] as $url)<pre data-qr-full-url tabindex="0" dir="ltr" class="experience-code">{{ $url }}</pre>
        @empty<p>{{ __('experience.qr_hidden') }}</p>@endforelse</section>
    @endif
    @if($result['scan_type'] === 'breach')<x-hibp-attribution />@endif
    @if($presentation['historical'])<p class="privacy-notice">{{ __('experience.saved_only') }}</p>@endif
    @if($presentation['expert'])
    <div data-expert-web-only>
        <p>{{ __('experience.web_only') }} {{ __('experience.rule_based') }}</p>
        <details class="result-section" data-expert-signals><summary>{{ __('experience.signals') }}</summary>
            <div class="experience-table-scroll" tabindex="0" role="region" aria-label="{{ __('experience.signals') }}">
            <table><caption>{{ __('experience.signals') }}</caption><thead><tr><th scope="col">{{ __('experience.signal') }}</th><th scope="col">{{ __('experience.weight') }}</th><th scope="col">{{ __('experience.source') }}</th><th scope="col">{{ __('experience.explanation') }}</th></tr></thead><tbody>
            @forelse($presentation['signals'] as $signal)<tr><th scope="row"><bdi>{{ $signal['id'] }}</bdi></th><td>{{ $signal['weight'] }}</td><td><bdi>{{ $signal['source'] }}</bdi></td><td>{{ $signal['explanation'] }}</td></tr>
            @empty<tr><td colspan="4">{{ __('experience.not_returned') }}</td></tr>@endforelse
            </tbody></table></div>
        </details>
        <details class="result-section" data-expert-scan-details><summary>{{ __('experience.details') }}</summary>
            <p>{{ app()->getLocale() === 'ar' ? ($presentation['safe_result']['summary_ar'] ?? $presentation['safe_result']['summary']) : $presentation['safe_result']['summary'] }}</p>
            @switch($result['scan_type'])
                @case('domain')<x-domain-registration :details="$presentation['safe_result']['details']" />@break
                @case('email')<x-email-analysis :result="$presentation['safe_result']" />@break
                @case('breach')<x-breach-analysis :result="$presentation['safe_result']" />@break
                @case('file')<x-file-analysis :result="$presentation['safe_result']" />@break
                @case('link')@if(isset($result['details']['lexical_score']))<x-link-evidence :details="$presentation['safe_result']['details']" />@endif @break
                @case('qr')<x-qr-results :result="$presentation['safe_result']" />@break
                @case('sms') @case('message')
                    @if(isset($result['details']['evidence']))<x-message-evidence :result="$presentation['safe_result']" />@endif
                    <div class="message-transcript" dir="auto">@foreach($fragments as $fragment)@if($fragment['marked'])<mark>{{ \App\Services\OutputSafety::defang($fragment['text']) }}</mark>@else{{ \App\Services\OutputSafety::defang($fragment['text']) }}@endif @endforeach</div>
                    <button type="button" class="btn btn--ghost" data-read-message>{{ __('experience.read_message') }}</button>
                    @if(($result['details']['qr_comparison']['status'] ?? 'not_present') !== 'not_present')<x-qr-comparison :comparison="$presentation['safe_result']['details']['qr_comparison']" />@endif
                    @break
            @endswitch
        </details>
        @foreach($presentation['sections'] as $name => $json)
            <details class="result-section" data-expert-section="{{ $name }}"><summary>{{ __('experience.'.$name) }}</summary>
            @if($json)<pre tabindex="0" dir="ltr" class="experience-code"><code>{{ $json }}</code></pre>@else<p>{{ __('experience.not_returned') }}</p>@endif</details>
        @endforeach
        <details class="result-section" data-expert-fingerprint><summary>{{ __('experience.fingerprint') }}</summary><p>{{ __('experience.rule_based') }}</p><code dir="ltr" class="experience-code">{{ $presentation['fingerprint'] ?? __('experience.not_returned') }}</code></details>
        <details class="result-section technical-response" data-expert-json><summary>{{ __('experience.json') }}</summary><pre tabindex="0" dir="ltr" class="experience-code"><code>{{ $presentation['json'] }}</code></pre></details>
        <section class="result-section"><h2>{{ __('experience.export') }}</h2><p>{{ __('experience.export_note') }}</p>
            <pre id="expert-metadata-json" hidden>{{ $presentation['export_json'] }}</pre>
            <button type="button" class="btn btn--ghost" data-expert-export data-export-success="{{ __('experience.downloaded') }}" data-export-failure="{{ __('experience.download_failed') }}">{{ __('experience.export') }}</button><p data-export-status role="status"></p>
            <noscript><p>{{ __('experience.export_nojs') }}</p></noscript>
        </section>
        <script src="{{ asset('js/experience.js') }}?v={{ filemtime(public_path('js/experience.js')) }}" defer></script>
    </div>
    @endif
    <p class="privacy-notice">{{ __('experience.privacy') }}</p>
    @if($casePayload)<x-save-case :result="$result" :case-payload="$casePayload" />@endif
    <div class="result-actions"><a href="{{ route('profile.index') }}#history" class="btn btn--ghost">{{ __('experience.history') }}</a><a href="{{ $result['scan_type'] === 'message' ? route('message.index') : route('scan.'. $result['scan_type']) }}" class="btn btn--primary">{{ __('experience.another') }}</a></div>
</section>
