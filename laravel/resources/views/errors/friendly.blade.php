<!doctype html>
<html lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale()==='ar'?'rtl':'ltr' }}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AmanLink · {{ $status }}</title><link rel="stylesheet" href="/css/app.css"><link rel="stylesheet" href="/css/legal.css"><script src="/js/safety.js" defer></script></head>
<body><main class="main"><div class="scan-page"><section class="result-section"><span class="eyebrow">{{ $status }}</span>
@php($kind=match($status){404=>'not_found',429=>'limited',401,403=>'forbidden',419=>'expired',default=>'error'})
<h1>{{ __('security.'.$kind.'_title') }}</h1><p>{{ __('security.'.$kind.'_body') }}</p>
@if($status===429)<p role="status">{{ __('security.retry_seconds',['seconds'=>$retryAfter]) }} <strong data-cooldown="{{ $retryAfter }}">{{ $retryAfter }}</strong></p>@endif
<p class="field-hint">{{ __('security.reference') }}: <code>{{ $reference }}</code></p><a class="btn btn--primary" href="/">{{ __('security.home') }}</a>
</section></div></main><x-legal-footer /></body></html>