@extends('layouts.app')
@section('title', __('Reading & account settings'))
@section('font-scale', 100)
@section('content')
<div class="interface-page data-page">
    <header class="interface-heading">
        <h1>{{ __('Reading & account settings') }}</h1>
        <p>{{ __('Settings stay with your account. You can change them at any time.') }}</p>
    </header>
    <section class="content-panel reading-settings" aria-labelledby="reading-title">
        <h2 id="reading-title">{{ __('Text size') }}</h2>
        <form class="reading-form" method="POST" action="{{ route('safety.settings.save') }}">
            @csrf
            @method('PUT')
            <div class="action-row">
                <label for="font-scale">{{ __('experience.adjust_size') }}</label>
                <output for="font-scale" data-font-output>{{ old('font_scale', auth()->user()->font_scale) }}%</output>
            </div>
            <input type="range" id="font-scale" name="font_scale" min="100" max="200" step="1" value="{{ old('font_scale', auth()->user()->font_scale) }}" data-font-slider aria-describedby="font-scale-range">
            <small id="font-scale-range" class="reading-scale-range"><bdi>100%</bdi><bdi>200%</bdi></small>
            <div class="content-panel reading-preview">
                <small>{{ __('interface.reading_preview') }}</small>
                <p data-font-preview>{{ __('interface.home.advice') }}</p>
            </div>
            <label class="consent-label"><input type="checkbox" name="simple_mode" value="1" @checked(auth()->user()->simple_mode)><span>{{ __('Use simpler result guidance') }}</span></label>
            <label class="consent-label"><input type="checkbox" name="auto_read" value="1" @checked(auth()->user()->auto_read)><span>{{ __('Read the short result summary aloud automatically when my browser allows it. People nearby may hear it.') }}</span></label>
            <div class="action-row">
                <button class="button button-primary" type="submit">{{ __('Save preferences') }}</button>
                <button class="button button-secondary" type="submit" name="reset_font" value="1">{{ __('experience.reset_size') }}</button>
            </div>
        </form>
    </section>
    <x-experience-preference :user="auth()->user()" id="settings-experience" />
    <x-account-rights />
</div>
@endsection
