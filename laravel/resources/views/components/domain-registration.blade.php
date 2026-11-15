@props(['registration'])
@if($registration['rows'] || $registration['signals'])
    <section class="result-facts" data-registration-record>
        <h2>{{ __('domain.title') }}</h2>
        <dl class="result-facts__grid">
            @foreach($registration['rows'] as $row)
                <div><dt>{{ $row['label'] }}</dt><dd><bdi>{{ $row['value'] }}</bdi></dd></div>
            @endforeach
        </dl>
        @if($registration['signals'])
            <h3>{{ __('domain.evidence') }}</h3>
            <ul>
                @foreach($registration['signals'] as $signal)
                    <li>
                        <strong>{{ app()->getLocale() === 'ar' ? $signal['label_ar'] : $signal['label'] }}</strong>
                        <p>{{ $signal['explanation'][app()->getLocale()] }}</p>
                        <small dir="ltr">{{ $signal['source'] }}</small>
                    </li>
                @endforeach
            </ul>
        @endif
    </section>
@endif
@if($registration['retry'])<p role="status">{{ $registration['retry'] }}</p>@endif
