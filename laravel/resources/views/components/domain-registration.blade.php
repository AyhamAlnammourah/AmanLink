@props(['details'])
<section class="result-section" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <h2>{{ __('domain.title') }}</h2>
    @if(($details['lookup_status'] ?? null) === 'inconclusive')
        <p role="status">{{ __('domain.reason.' . ($details['lookup_reason'] ?? 'invalid_response')) }}</p>
        @if(!empty($details['retry_after_seconds']))
            <p>{{ __('domain.retry', ['seconds' => $details['retry_after_seconds']]) }}</p>
        @endif
    @else
        <p>{{ __('domain.guidance') }}</p>
        <dl class="profile-saved-details">
            @foreach(['registered_domain', 'lookup_method', 'creation_date', 'expiration_date', 'last_changed', 'registrar', 'name_servers', 'status', 'age_days', 'source', 'fetched_at', 'cache_hit'] as $field)
                <div>
                    <dt>{{ __('domain.fields.' . $field) }}</dt>
                    <dd dir="auto">
                        @if(in_array($field, ['creation_date', 'expiration_date', 'last_changed', 'fetched_at']))
                            {{ \App\Services\DisplayTime::iso8601($details[$field] ?? null) ?? __('domain.missing') }}
                        @elseif(is_bool($details[$field] ?? null))
                            {{ $details[$field] ? __('domain.yes') : __('domain.no') }}
                        @elseif(is_array($details[$field] ?? null))
                            {{ implode(', ', $details[$field]) ?: __('domain.missing') }}
                        @else
                            {{ $details[$field] ?? __('domain.missing') }}
                        @endif
                    </dd>
                </div>
            @endforeach
        </dl>
        <h3>{{ __('domain.evidence') }}</h3>
        <ul>
            @foreach($details['registration_signals'] ?? [] as $signal)
                <li>
                    <strong>{{ app()->getLocale() === 'ar' ? $signal['label_ar'] : $signal['label'] }}</strong>
                    <span class="tag">{{ __('domain.' . $signal['strength']) }}</span>
                    <p>{{ $signal['explanation'][app()->getLocale() === 'ar' ? 'ar' : 'en'] }}</p>
                    <small dir="ltr">{{ $signal['source'] }}</small>
                </li>
            @endforeach
        </ul>
    @endif
</section>
