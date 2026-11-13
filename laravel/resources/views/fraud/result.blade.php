@extends('layouts.app')
@section('title', __('fraud.call'))
@section('content')
<div lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale()==='ar'?'rtl':'ltr' }}">
@isset($error)<h1>{{ __('experience.error') }}</h1><p role="alert">{{ $error }}</p>@endisset
@isset($result)<div class="result-banner result-banner--{{ $result['threat_level'] }}"><h1>{{ __('experience.verdict.'.$result['threat_level']) }}</h1><p data-result-summary>{{ app()->getLocale()==='ar'?$result['summary_ar']:$result['summary'] }}</p></div>
@if($result['details']['analysis_status']==='inconclusive')<p role="status">{{ __('experience.inconclusive') }}</p>@endif
<ul>@foreach($result['evidence'] ?? [] as $finding)<li>{{ $finding['explanation'][app()->getLocale()] }}</li>@endforeach</ul>
<x-fraud-advice :advice="$advice" /><p>{{ __('fraud.web_privacy') }}</p>@endisset
<a href="{{ route('call.index') }}" class="btn btn--ghost">{{ __('fraud.call') }}</a></div>
@endsection
