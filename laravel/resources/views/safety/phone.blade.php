@extends('layouts.app')
@section('title', 'Phone reports')
@section('content')
<div class="scan-page"><span class="eyebrow">A NUMBER NEEDS CONTEXT</span><h1>Phone report lookup.</h1><p>Checks international format and reports reviewed within this platform. No external phone-reputation service is connected.</p><form method="POST" action="{{ route('safety.phone.lookup') }}">@csrf<div class="form-group"><label for="phone-input">International number</label><input type="tel" id="phone-input" name="phone" placeholder="+12025550199" maxlength="30" required inputmode="tel"></div><div class="phone-keypad">@foreach(['1','2','3','4','5','6','7','8','9','+','0','⌫'] as $key)<button type="button" class="btn btn--ghost" data-phone-key="{{ $key }}" aria-label="{{ $key === '⌫' ? 'Delete last digit' : $key }}">{{ $key }}</button>@endforeach</div><button class="btn btn--primary">Check local reports</button></form>
@isset($result)<section class="result-section"><h2>{{ $result['demo_fixture'] ? 'Demonstration fixture' : 'Local lookup result' }}</h2><p>{{ $result['normalized'] }}</p><p>{{ $result['summary'] }}</p><p>{{ $reports }} reviewed community report(s). These are user-submitted claims, not independently confirmed fraud. Caller ID can be spoofed.</p></section>@endisset
<p class="field-hint">The fictional demonstration number +12025550199 illustrates a report result. It is not real reputation intelligence.</p><a href="{{ route('reports.create') }}">Submit a private report →</a></div>
@isset($fraudAdvice)<x-fraud-advice :advice="$fraudAdvice" />@endisset
@endsection
