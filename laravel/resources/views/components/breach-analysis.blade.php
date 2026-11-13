@props(['result'])
<section class="result-section" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <h2>{{ __('breach.' . ($result['details']['lookup_status'] ?? 'inconclusive')) }}</h2>
    @if(!empty($result['details']['lookup_reason']))
        <p role="status">{{ __('breach.reason.' . $result['details']['lookup_reason']) }}</p>
    @endif
    @if(!empty($result['details']['retry_after_seconds']))
        <p>{{ __('breach.retry', ['seconds' => $result['details']['retry_after_seconds']]) }}</p>
    @endif
    @if(is_int($result['details']['breach_count'] ?? null))
        <p>{{ __('breach.count') }}: {{ $result['details']['breach_count'] }}</p>
    @endif
    @foreach($result['details']['breaches'] ?? [] as $breach)
        <article class="result-section">
            <h3>{{ __('breach.name') }}: {{ $breach['name'] }}</h3>
            <p>{{ __('breach.date') }}: <time datetime="{{ $breach['date'] }}">{{ $breach['date'] }}</time></p>
            <p>{{ __('breach.classes') }}: {{ implode(', ', $breach['data_classes']) }}</p>
            <p>{{ __('breach.flags') }}:</p>
            <ul>@foreach(['IsVerified', 'IsFabricated', 'IsSpamList', 'IsMalware'] as $flag)
                @if(isset($breach[$flag]))<li>{{ __('breach.flag_names.' . $flag) }}: {{ $breach[$flag] ? __('breach.yes') : __('breach.no') }}</li>@endif
            @endforeach</ul>
        </article>
    @endforeach
    <p>{{ __('breach.limits') }}</p>
    <p>{{ __('breach.attribution') }} <a href="https://haveibeenpwned.com/" rel="noreferrer">Have I Been Pwned</a> · <a href="https://creativecommons.org/licenses/by/4.0/" rel="noreferrer">CC BY 4.0</a></p>
    <p class="privacy-notice">{{ __('breach.privacy') }}</p>
</section>
