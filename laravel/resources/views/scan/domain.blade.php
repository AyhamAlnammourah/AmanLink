@extends('layouts.app')

@section('title', __('domain.title'))

@section('content')
<div class="interface-page scan-shell">
    <header class="interface-heading">
        <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
        <h1>{{ __('domain.title') }}</h1>
        <p>{{ __('domain.description') }}</p>
    </header>

    <form class="scan-form" method="POST" action="/scan/domain">
        @csrf
        <div>
            <label for="domain">{{ __('domain.domain') }}</label>
            <input type="text" id="domain" name="domain" value="{{ old('domain') }}" maxlength="255" spellcheck="false" autocapitalize="none" dir="ltr" lang="en" class="ltr-data" placeholder="example.com" required autofocus>
        </div>

        <p class="field-hint">{{ __('domain.consent') }}</p>
        <button class="button button-primary" type="submit">{{ __('domain.submit') }}</button>
    </form>
    <p> {{ __('domain.history_notice') }}</p>
</div>
@endsection
