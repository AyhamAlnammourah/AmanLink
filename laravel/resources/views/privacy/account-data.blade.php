@extends('layouts.app')
@section('title',__('rights.title'))
@section('content')
<article class="legal-page"><nav class="legal-languages" aria-label="Language / اللغة"><a href="?lang=ar" lang="ar">العربية</a><a href="?lang=en" lang="en">English</a></nav>
<h1>{{ __('rights.title') }}</h1><p>{{ __('rights.intro') }}</p><p>{{ __('rights.scope') }}</p><p>{{ __('rights.consents') }}</p>
<section class="legal-section"><p>{{ __('rights.reauth_note') }}</p>
<form method="POST" action="{{ route('account.reauthenticate') }}">@csrf<button class="btn btn--primary" type="submit">{{ __('rights.reauth') }}</button></form>
@if($recent)<div class="result-actions"><a class="btn btn--primary" href="{{ route('account.download',['format'=>'json']) }}">{{ __('rights.download_json') }}</a><a class="btn btn--ghost" href="{{ route('account.download',['format'=>'csv']) }}">{{ __('rights.download_csv') }}</a></div>@endif
</section><x-account-rights />
@if(auth()->user()->isAdmin())<p><a href="{{ route('legal.inbox') }}">{{ __('rights.inbox') }}</a> · <a href="{{ route('admin.index') }}">{{ __('security.admin_back') }}</a></p>@endif
</article>
@endsection
