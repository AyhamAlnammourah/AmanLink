@extends('layouts.app')
@section('title',__('Takedown simulator'))
@section('content')
<div class="interface-page scan-shell"><header class="interface-heading"><h1>{{ __('Takedown simulator') }}</h1><p>{{ __('This tool produces a draft only. It does not identify a hosting provider, send email, request a real takedown, or establish that a site is malicious.') }}</p></header><section><form method="POST" action="{{ route('safety.takedown.draft') }}">@csrf<div><label for="takedown-target">{{ __('Example target') }}</label><input type="text" id="takedown-target" name="target" maxlength="2000" required></div><div><label for="takedown-reason">{{ __('Observed evidence, without personal data') }}</label><textarea id="takedown-reason" name="reason" minlength="10" maxlength="2000" required></textarea></div><button>{{ __('Generate simulation draft') }}</button></form></section>@isset($draft)<section><h2>{{ __('Draft · not sent') }}</h2><pre>{{ $draft }}</pre></section>@endisset</div>
@endsection
