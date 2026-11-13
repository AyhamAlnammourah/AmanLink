@props(['result'])
<section lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <details class="result-section technical-response" data-email-expert>
        <summary>{{ __('email.expert') }}</summary>
        <p>{{ __('email.limits') }}</p>
        <h2>{{ __('email.evidence') }}</h2>
        <ul>
            @foreach($result['evidence'] ?? [] as $finding)
                <li>
                    <span class="tag">{{ __('email.' . $finding['basis']) }}</span>
                    <p>{{ $finding['explanation'][app()->getLocale() === 'ar' ? 'ar' : 'en'] }}</p>
                    <small>{{ $finding['source'] }}</small>
                </li>
            @endforeach
        </ul>
        @foreach(['sender', 'reply_to_mailbox', 'return_path_mailbox', 'message_id', 'authentication_results', 'authentication_results_raw', 'received_chain', 'dkim_signing_domains', 'dns', 'links'] as $field)
            <h3>{{ __('email.' . $field) }}</h3>
            <pre tabindex="0" dir="ltr" style="white-space:pre-wrap;overflow-wrap:anywhere"><code>{{ \App\Services\OutputSafety::defang(json_encode($result['details'][$field] ?? null, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE)) }}</code></pre>
        @endforeach
    </details>
    <p class="privacy-notice">{{ __('email.privacy') }}</p>
</section>
