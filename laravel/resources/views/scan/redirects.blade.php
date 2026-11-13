@extends('layouts.app')
@section('title',__('redirects.title'))
@section('content')
<div class="scan-page">
<a href="{{ route('scan.link') }}">{{ __('redirects.back') }}</a>
<h1>{{ __('redirects.title') }}</h1><p>{{ __('redirects.description') }}</p>
@isset($error)<div role="alert" class="result-section">{{ $error }}</div>@endisset
@isset($report)
<section class="result-section" aria-labelledby="redirect-result">
<h2 id="redirect-result">{{ __('redirects.'.$report['status']) }}</h2>
<p>{{ __('redirects.reasons.'.$report['reason']) }}</p><p>{{ __('redirects.guidance') }}</p>
<p>{{ __('redirects.final') }}: <bdi>{{ $report['final_registered_domain'] ?? __('redirects.none') }}</bdi></p>
@if(!$report['hops'])<p>{{ __('redirects.empty') }}</p>@endif
<ol>@foreach($report['hops'] as $hop)<li class="result-section"><p>{{ __('redirects.hop') }} {{ $loop->iteration }} · {{ __('redirects.http') }}: {{ $hop['http_status'] }}</p>
<p dir="ltr" style="overflow-wrap:anywhere"><code>{{ $hop['url'] }}</code></p>
<p>{{ __('redirects.domain') }}: <bdi>{{ $hop['registered_domain'] ?? __('redirects.none') }}</bdi></p></li>@endforeach</ol>
<a href="{{ route('redirects.index') }}">{{ __('redirects.again') }}</a></section>
@else
<form method="POST" action="{{ route('redirects.analyze') }}" class="scan-form" data-loading-text="{{ __('redirects.loading') }}" autocomplete="off">@csrf
<div class="form-group"><label for="redirect-url">{{ __('redirects.url') }}</label><input id="redirect-url" name="url" type="url" dir="ltr" maxlength="2000" required spellcheck="false" autocapitalize="none" placeholder="https://example.com" aria-describedby="redirect-consent"></div>
<label class="legal-check" id="redirect-consent"><input type="checkbox" name="consent" value="1" required><span>{{ __('redirects.consent') }}</span></label>
<button class="btn btn--primary" type="submit"><span class="btn__text">{{ __('redirects.run') }}</span><span class="btn__spinner hidden" aria-hidden="true">…</span></button>
</form>
@endisset
</div>
@endsection
