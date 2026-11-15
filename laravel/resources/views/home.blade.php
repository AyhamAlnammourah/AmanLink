@extends('layouts.app')
@section('title', __('interface.home.title'))
@section('content')
<div class="home-page">
    <section class="welcome" aria-labelledby="home-title">
        <div class="welcome-copy">
            <h1 id="home-title">{{ __('interface.home.headline') }} <span>{{ __('interface.home.headline_end') }}</span></h1>
            <p>{{ __('interface.home.intro') }}</p>
            <div class="action-row">
                @auth
                    <a class="button button-primary" href="{{ route('scan.index') }}">{{ __('interface.home.start') }} <x-icon name="arrow" class="dir-arrow" /></a>
                @else
                    <a class="button button-primary" href="{{ route('auth.google') }}">{{ __('interface.home.sign_in') }} <x-icon name="arrow" class="dir-arrow" /></a>
                @endauth
                <a class="button button-secondary" href="{{ route('directory.index') }}">{{ __('interface.directory.title') }}</a>
            </div>
        </div>

        <figure class="message-example">
            <figcaption><x-icon name="message" /> {{ __('interface.home.example') }}</figcaption>
            <blockquote>
                <small>{{ __('interface.home.sender') }}</small>
                <p>{{ __('interface.home.message_start') }} <mark>{{ __('interface.home.message_pressure') }}</mark> {{ __('interface.home.message_end') }}</p>
            </blockquote>
            <div class="example-advice">
                <span class="icon-tile icon-tile--peach"><x-icon name="alert" /></span>
                <div>
                    <h2>{{ __('interface.home.signal') }}</h2>
                    <p>{{ __('interface.home.advice') }}</p>
                </div>
            </div>
        </figure>
    </section>

    <section class="home-tools" aria-labelledby="home-tools-title">
        <h2 id="home-tools-title">{{ __('interface.home.checks') }}</h2>
        <ul>
            @foreach(['link' => 'mint', 'message' => 'peach', 'file' => 'yellow', 'qr' => 'lilac'] as $icon => $tone)
                <li>
                    <span class="icon-tile icon-tile--{{ $tone }}"><x-icon :name="$icon" /></span>
                    <h3>{{ __('interface.home.tools.'.$icon.'.title') }}</h3>
                    <p>{{ __('interface.home.tools.'.$icon.'.description') }}</p>
                </li>
            @endforeach
        </ul>
    </section>

    <aside class="home-privacy">
        <span class="icon-tile"><x-icon name="lock" /></span>
        <p>{{ __('interface.home.privacy') }}</p>
        <a class="text-link" href="{{ route('legal.page', ['page' => 'privacy']) }}">{{ __('interface.home.privacy_link') }} <x-icon name="arrow" class="dir-arrow" /></a>
    </aside>
</div>
@endsection
