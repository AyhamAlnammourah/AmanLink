@props(['result', 'presentation', 'fragments' => [], 'casePayload' => null])
<section class="result-workspace" data-tone="{{ $presentation['tone'] }}" data-experience-mode="{{ $presentation['expert'] ? 'expert' : 'normal' }}" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">

    <div>
        <p>{{ __('experience.mode') }}: <strong>{{ __($presentation['expert'] ? 'experience.expert' : 'experience.normal') }}</strong> · <a href="{{ route('profile.index') }}#experience">{{ __('experience.change') }}</a></p>
    </div>


    <div class="result-summary-card" data-result-spoken>
        <div class="result-heading">
            <span class="result-state-mark" aria-hidden="true">{{ $presentation['tone'] === 'potential_threat' ? '!' : ($presentation['tone'] === 'use_caution' ? '•' : ($presentation['tone'] === 'no_warning' ? '✓' : ($presentation['tone'] === 'information' ? 'i' : '?'))) }}</span>
            <div><span class="eyebrow">{{ __('experience.result') }}</span><h1>{{ $presentation['title'] }}</h1></div>
        </div>
        <p class="result-summary" data-result-summary>{{ $presentation['summary'] }}</p>
        @if($result['scan_type'] === 'link' && ($result['details']['scheme_inferred'] ?? false))
            <p>{{ __('No protocol was supplied. HTTPS was assumed for analysis; the site\'s HTTPS connection and redirects were not tested. HTTPS alone does not establish that a site is trustworthy.') }}</p>
        @endif
        <div class="recommended-action"><strong>{{ __('experience.recommended') }}</strong><p>{{ $presentation['action'] }}</p></div>
    </div>

    <x-speech-control target="[data-result-spoken]" data-read-result :auto="(bool) auth()->user()?->auto_read" />

    @if($presentation['registration'])
        <x-domain-registration :registration="$presentation['registration']" />
    @endif
    @if($presentation['file_coverage'])
        <x-file-coverage :coverage="$presentation['file_coverage']" />
    @endif

    @if(($result['scan_type'] ?? '') === 'email')
        @php($emailAssessment = $result['details']['authentication_assessment'] ?? [])
        <section data-email-authentication-scope>
            <h2>{{ __('email.authentication_assessment') }}</h2>
            @foreach(['header_claims', 'cryptographic_verification'] as $assessmentKey)
                @php($assessmentItem = $emailAssessment[$assessmentKey] ?? [])
                <h3>{{ __('email.' . $assessmentKey . '_title') }} — {{ __('email.status.' . ($assessmentItem['status'] ?? ($assessmentKey === 'header_claims' ? 'not_assessed' : 'not_performed'))) }}</h3>
                <p>{{ $assessmentItem['explanation'][app()->getLocale() === 'ar' ? 'ar' : 'en'] ?? __('email.' . $assessmentKey . '_limit') }}</p>
            @endforeach
        </section>
    @endif

    @if(!empty($presentation['reasons']))
        <section>
            <h2>{{ __('product.why') }}</h2>
            <ul>
                @foreach($presentation['reasons'] as $reason)
                    <li>{{ $reason }}</li>
                @endforeach
            </ul>
        </section>
    @endif

    @if($presentation['fraud_advice'])
        <x-fraud-advice :advice="$presentation['fraud_advice']" :speech="false" />
    @endif

    @if($result['scan_type'] === 'qr' && !$presentation['expert'])
        <section>
            <h2>{{ __('qr.full_url') }}</h2>
            @forelse($presentation['qr_previews'] as $url)
                <pre data-qr-full-url tabindex="0" dir="ltr">{{ $url }}</pre>
            @empty
                <p>{{ __('experience.qr_hidden') }}</p>
            @endforelse
        </section>
    @endif

    @if($result['scan_type'] === 'breach')<x-hibp-attribution />@endif
    @if($presentation['historical'])<p>{{ __('experience.saved_only') }}</p>@endif

    @if($presentation['expert'])
    <details class="result-disclosure" data-expert-tools>
        <summary>{{ __('experience.expert_tools') }}</summary>
        <div class="result-disclosure__body">
        <details data-expert-signals><summary>{{ __('experience.signals') }}</summary>
            <div tabindex="0" role="region" aria-label="{{ __('experience.signals') }}">
            <table><caption>{{ __('experience.signals') }}</caption><thead><tr><th scope="col">{{ __('experience.signal') }}</th><th scope="col">{{ __('experience.weight') }}</th><th scope="col">{{ __('experience.source') }}</th><th scope="col">{{ __('experience.explanation') }}</th></tr></thead><tbody>
            @forelse($presentation['signals'] as $signal)<tr><th scope="row"><bdi>{{ $signal['id'] }}</bdi></th><td>{{ $signal['weight'] }}</td><td><bdi>{{ $signal['source'] }}</bdi></td><td>{{ $signal['explanation'] }}</td></tr>
            @empty<tr><td colspan="4">{{ __('experience.not_returned') }}</td></tr>@endforelse
            </tbody></table></div>
        </details>
        <details data-expert-scan-details><summary>{{ __('experience.details') }}</summary>
            <p>{{ app()->getLocale() === 'ar' ? ($presentation['safe_result']['summary_ar'] ?? $presentation['safe_result']['summary']) : $presentation['safe_result']['summary'] }}</p>
            @switch($result['scan_type'])
                @case('email')<x-email-analysis :result="$presentation['safe_result']" />@break
                @case('breach')<x-breach-analysis :result="$presentation['safe_result']" />@break
                @case('file')<x-file-analysis :result="$presentation['safe_result']" />@break
                @case('link')@if(isset($result['details']['lexical_score']))<x-link-evidence :details="$presentation['safe_result']['details']" />@endif @break
                @case('qr')<x-qr-results :result="$presentation['safe_result']" />@break
                @case('sms') @case('message')
                    @if(isset($result['details']['evidence']))<x-message-evidence :result="$presentation['safe_result']" />@endif
                    <div class="message-transcript" dir="auto">@foreach($fragments as $fragment)@if($fragment['marked'])<mark>{{ \App\Services\OutputSafety::defang($fragment['text']) }}</mark>@else{{ \App\Services\OutputSafety::defang($fragment['text']) }}@endif @endforeach</div>
                    @if($fragments)<x-speech-control target=".message-transcript" :label="__('experience.read_message')" mask />@endif
                    @if(($result['details']['qr_comparison']['status'] ?? 'not_present') !== 'not_present')<x-qr-comparison :comparison="$presentation['safe_result']['details']['qr_comparison']" />@endif
                    @break
            @endswitch
        </details>
        @foreach($presentation['sections'] as $name => $json)
            @if($json)<details data-expert-section="{{ $name }}"><summary>{{ __('experience.'.$name) }}</summary>
                <pre tabindex="0" dir="ltr"><code>{{ $json }}</code></pre>
            </details>@endif
        @endforeach
        <details data-expert-fingerprint><summary>{{ __('experience.fingerprint') }}</summary><p>{{ __('experience.rule_based') }}</p><code dir="ltr">{{ $presentation['fingerprint'] ?? __('experience.not_returned') }}</code></details>
        <details class="technical-response" data-expert-json><summary>{{ __('experience.json') }}</summary><pre tabindex="0" dir="ltr"><code>{{ $presentation['json'] }}</code></pre></details>
        <section><h2>{{ __('experience.export') }}</h2><p>{{ __('experience.export_note') }}</p>
            <pre id="expert-metadata-json" hidden>{{ $presentation['export_json'] }}</pre>
            <button type="button" data-expert-export data-export-success="{{ __('experience.downloaded') }}" data-export-failure="{{ __('experience.download_failed') }}">{{ __('experience.export') }}</button><p data-export-status role="status"></p>
            <noscript><p>{{ __('experience.export_nojs') }}</p></noscript>
        </section>
        <script src="{{ asset('js/experience.js') }}?v={{ filemtime(public_path('js/experience.js')) }}" defer></script>
        </div>
    </details>
    @endif

    <p>{{ __('experience.privacy') }}</p>
    @if($casePayload)<x-save-case :result="$result" :case-payload="$casePayload" />@endif
    <div>
        <a href="{{ route('profile.index') }}#history">{{ __('experience.history') }}</a>
        <a href="{{ $result['scan_type'] === 'message' ? route('message.index') : route('scan.'. $result['scan_type']) }}">{{ __('experience.another') }}</a>
    </div>
</section>
