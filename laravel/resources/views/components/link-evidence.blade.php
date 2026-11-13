@props(['details'])
<section class="result-section" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <h2>{{ __('link.title') }}</h2>
    <p><strong>{{ __('link.score') }}: {{ $details['lexical_score'] }}</strong></p>
    <p>{{ __('link.thresholds') }}: {{ __('link.caution') }} ≥ {{ $details['score_thresholds']['use_caution'] }} · {{ __('link.threat') }} ≥ {{ $details['score_thresholds']['potential_threat'] }}</p>
    <p>{{ __('link.limits') }}</p>
    <p>{{ __('link.registry') }}: <bdi>{{ $details['registry_source'] }}</bdi></p>
    <ul>@foreach($details['weighted_signals'] as $signal)
        <li><strong>{{ app()->getLocale() === 'ar' ? $signal['label_ar'] : $signal['label'] }}</strong>
            <span class="tag">{{ $signal['id'] }} · {{ __('link.weight') }}: {{ $signal['weight'] }}</span>
            <p>{{ $signal['explanation'][app()->getLocale() === 'ar' ? 'ar' : 'en'] }}</p>
            <small>{{ $signal['source'] }}</small>
        </li>
    @endforeach</ul>
    <details><summary>{{ __('link.features') }}</summary><dl class="profile-saved-details">
        @foreach($details['features'] ?? [] as $key => $value)
            <div><dt>{{ __('link.labels.' . $key) }}</dt><dd dir="auto">{{ is_bool($value) ? ($value ? __('link.yes') : __('link.no')) : (is_array($value) ? implode(', ', $value) : ($value ?? __('link.missing'))) }}</dd></div>
        @endforeach
    </dl></details>
</section>
