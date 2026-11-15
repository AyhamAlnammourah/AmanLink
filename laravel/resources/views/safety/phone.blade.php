@extends('layouts.app')
@section('title', __('interaction.safety.phone_title'))
@section('content')
<div class="interface-page scan-shell">
    <header class="interface-heading">
        <h1>{{ __('interaction.safety.phone_title') }}</h1>
        <p>{{ __('interaction.safety.phone_intro') }}</p>
    </header>
    <section>
        <form class="scan-form form-stack" method="POST" action="{{ route('safety.phone.lookup') }}">
            @csrf
            <div class="form-field">
                <label for="phone-input">{{ __('interaction.safety.phone_label') }}</label>
                <input type="tel" id="phone-input" name="phone" dir="ltr" maxlength="30" required inputmode="tel" aria-describedby="phone-format-help">
                <p class="field-hint" id="phone-format-help">{{ __('interaction.safety.phone_hint') }}</p>
            </div>
            <div class="phone-keypad" dir="ltr">
                @foreach(['1','2','3','4','5','6','7','8','9','+','0','⌫'] as $key)
                    <button type="button" data-phone-key="{{ $key }}" aria-label="{{ $key === '⌫' ? __('interface.audit.remove_digit') : $key }}">{{ $key }}</button>
                @endforeach
            </div>
            <button class="button button-primary" type="submit">{{ __('Check local reports') }}</button>
        </form>
    </section>
    <p class="page-note">{{ __('interaction.safety.phone_details') }}</p>
    @isset($result)
        <section>
            <h2>{{ __('interface.audit.phone_result') }}</h2>
            <p><bdi dir="ltr">{{ $result['normalized'] }}</bdi></p>
            <p>{{ __('interface.audit.phone_reports', ['count' => $reports]) }}</p>
        </section>
    @endisset
    @isset($fraudAdvice)<x-fraud-advice :advice="$fraudAdvice" />@endisset
    <a class="text-link" href="{{ route('reports.create') }}">{{ __('product.report_title') }} <x-icon name="arrow" class="dir-arrow" /></a>
</div>
@endsection
