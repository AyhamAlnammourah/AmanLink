@extends('layouts.app')
@section('title', 'Usage limit reached')
@section('content')
<div class="scan-page"><div class="empty-state"><div class="empty-state__icon"><x-icon name="shield" /></div><h3>Your scan allowance is used up.</h3><p>{{ __('timezone.quota_help') }}</p><a class="btn btn--primary" href="{{ route('scan.index') }}">Back to your workspace</a></div></div>
@endsection
