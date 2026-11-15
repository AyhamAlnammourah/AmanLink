@extends('layouts.app')
@section('title', __('rights.title'))
@section('content')
<div class="interface-page data-page">
    <header class="interface-heading">
        <h1>{{ __('rights.title') }}</h1>
        <p>{{ __('rights.intro') }}</p>
    </header>
    <section aria-labelledby="export-title">
        <h2 id="export-title">{{ __('interface.profile.export') }}</h2>
        <p>{{ __('rights.scope') }}</p>
        <p>{{ __('rights.consents') }}</p>
        <p>{{ __('rights.reauth_note') }}</p>
        <form method="POST" action="{{ route('account.reauthenticate') }}">
            @csrf
            <button class="button button-secondary" type="submit">{{ __('rights.reauth') }}</button>
        </form>
        @if($recent)
            <div class="action-row">
                <a class="button button-primary" href="{{ route('account.download', ['format' => 'json']) }}">{{ __('rights.download_json') }}</a>
                <a class="button button-primary" href="{{ route('account.download', ['format' => 'csv']) }}">{{ __('rights.download_csv') }}</a>
            </div>
        @endif
    </section>
    <x-account-rights :show-export="false" />
    @if(auth()->user()->isAdmin())
        <div class="action-row">
            <a class="text-link" href="{{ route('legal.inbox') }}">{{ __('rights.inbox') }}</a>
            <a class="text-link" href="{{ route('admin.index') }}">{{ __('security.admin_back') }}</a>
        </div>
    @endif
</div>
@endsection
