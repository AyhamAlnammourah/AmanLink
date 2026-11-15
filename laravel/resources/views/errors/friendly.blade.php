<!doctype html>
<html lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale()==='ar'?'rtl':'ltr' }}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta name="description" content="AmanLink request status">
    <meta name="theme-color" content="#FAF8F2">
    <title>AmanLink · {{ $status }}</title>
    <link rel="stylesheet" href="{{ asset('css/app.css') }}?v={{ filemtime(public_path('css/app.css')) }}">
    <script src="/js/safety.js" defer></script>
</head>
<body class="error-page">
<main class="main">
<section class="result-section">
<span>{{ $status }}</span>
@php($kind=match($status){404=>'not_found',429=>'limited',401,403=>'forbidden',419=>'expired',default=>'error'})
<h1>{{ __('security.'.$kind.'_title') }}</h1><p>{{ __('security.'.$kind.'_body') }}</p>
@if($status===429)<p role="status">{{ __('security.retry_seconds',['seconds'=>$retryAfter]) }} <strong data-cooldown="{{ $retryAfter }}">{{ $retryAfter }}</strong></p>@endif
<p>{{ __('security.reference') }}: <code>{{ $reference }}</code></p><a href="/">{{ __('security.home') }}</a>
</section>
</main>
<x-legal-footer />
</body>
</html>
