@props(['result'])
<section class="result-section" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <h2>{{ __('qr.results') }}</h2>
    <p>{{ __('qr.' . ($result['details']['analysis_status'] ?? 'inconclusive')) }}</p>
    <p>{{ __('qr.count') }}: {{ $result['details']['total_codes_found'] ?? 1 }}</p>
    <p>{{ __('qr.limits') }}</p>
    @foreach($result['details']['codes'] ?? [$result] as $code)
        <article class="result-section" data-decoded-qr>
            <h3>{{ $loop->iteration }} · {{ __('qr.types.' . ($code['details']['qr_type'] ?? 'UNKNOWN')) }}</h3>
            @if(!empty($code['details']['full_url']))
                <p>{{ __('qr.full_url') }}</p>
                <pre data-qr-full-url tabindex="0" dir="ltr" style="white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-all;max-width:100%;max-height:none">{{ $code['details']['full_url'] }}</pre>
                <p>{{ __('qr.host') }}: <bdi>{{ $code['details']['host'] ?? '' }}</bdi></p>
            @elseif(!empty($code['details']['credential_redacted']))<p>{{ __('qr.redacted') }}</p>@endif
            @foreach($code['details']['contact_urls'] ?? [] as $link)
                @if(!empty($link['full_url']))<p>{{ __('qr.full_url') }}</p><pre data-qr-full-url tabindex="0" dir="ltr" style="white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-all">{{ $link['full_url'] }}</pre>@endif
            @endforeach
            @foreach($code['indicators'] ?? [] as $indicator)
                <p>{{ app()->getLocale() === 'ar' ? ($indicator['explanation']['ar'] ?? $indicator['detail']) : $indicator['detail'] }}</p>
            @endforeach
            <dl class="profile-saved-details">
            @foreach(['ssid', 'encryption', 'password_present', 'hidden_network', 'recipient', 'body_length', 'phone', 'payment_scheme', 'text_length'] as $field)
                @if(array_key_exists($field, $code['details']))
                    <div><dt>{{ __('qr.fields.' . $field) }}</dt><dd dir="auto">{{ is_bool($code['details'][$field]) ? ($code['details'][$field] ? __('qr.yes') : __('qr.no')) : $code['details'][$field] }}</dd></div>
                @endif
            @endforeach
            </dl>
        </article>
    @endforeach
    @if(empty($result['details']['total_codes_found']))<p>{{ __('qr.none') }}</p>@endif
    @if(!empty($result['details']['reputation_coverage_limited']))<p>{{ __('qr.limited_external') }}</p>@endif
    <p>{{ __('qr.codes_note') }}</p><p class="privacy-notice">{{ __('qr.privacy') }}</p>
</section>
