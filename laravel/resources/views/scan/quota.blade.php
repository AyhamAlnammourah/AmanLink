@extends('layouts.app')
@section('title',__('Usage limit reached'))
@section('content')
<div class="interface-page scan-shell">
    <header class="interface-heading">
        <h1>{{ __('Your scan allowance is used up.') }}</h1>
        <p>{{ __('timezone.quota_help') }}</p>
    </header>
    <a class="text-link tool-back" href="{{ route('scan.index') }}">{{ __('interface.checks.workspace') }}</a>
</div>
@endsection
