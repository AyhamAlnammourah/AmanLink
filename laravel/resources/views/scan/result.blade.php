@extends('layouts.app')
@section('title', __('experience.result'))
@section('content')
<div class="scan-page" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    @isset($error)<section class="result-section" role="alert"><h1>{{ __('experience.error') }}</h1><p>{{ $error }}</p><a href="{{ route('scan.index') }}" class="btn btn--ghost">{{ __('experience.another') }}</a></section>@endisset
    @isset($result)<x-experience-result :result="$result" :presentation="$presentation" :fragments="$fragments ?? []" :case-payload="$casePayload ?? null" />@endisset
    @if(isset($feedbackPayload))<x-scan-feedback :payload="$feedbackPayload" :raw-allowed="in_array($result['scan_type'],['sms','message','link'],true)" />@endif
</div>
@endsection
