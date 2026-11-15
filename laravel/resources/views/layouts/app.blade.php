<!DOCTYPE html>
<html lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <meta name="theme-color" content="#FAF8F2">
    <meta name="format-detection" content="telephone=no">
    <meta name="description" content="{{ __('interface.home.intro') }}">
    <title>@yield('title', 'AmanLink')@hasSection('title') · AmanLink @endif</title>
    <link rel="manifest" href="{{ asset('manifest.webmanifest') }}">
    <link rel="icon" href="{{ asset('favicon.svg') }}" type="image/svg+xml">
    <link rel="stylesheet" href="{{ asset('css/app.css') }}?v={{ filemtime(public_path('css/app.css')) }}">
    @stack('styles')
</head>
<body class="{{ auth()->check() ? 'is-authenticated' : 'is-guest' }}" data-font-scale="@yield('font-scale', auth()->user()?->font_scale ?? 100)" data-auto-read="{{ auth()->user()?->auto_read ? '1' : '0' }}" data-ui-messages="{{ json_encode([
    'audit' => __('interface.audit'),
    'levels' => ['potential_threat' => __('Potential threat'), 'use_caution' => __('Use caution'), 'no_warning' => __('No warning signs')],
    'chart' => ['saved_scans' => __('Saved scans'), 'empty_domains' => __('No matching domains in this period.'), 'updated' => __('Updated :time'), 'offline' => __('Refresh unavailable · showing last data')],
    'upload' => ['too_large' => __('Please choose a file smaller than :limit MB.'), 'exceeds' => __(':name — exceeds the :limit MB limit'), 'checking' => __('Checking…')],
    'ocr' => ['choose' => __('Choose a PNG, JPEG, or WebP screenshot smaller than 5 MB.'), 'ready' => __('Ready. Extract text locally, then review it before analysis.'), 'reading' => __('Reading the screenshot locally…'), 'failed' => __('Screenshot extraction failed. Try a clearer crop.'), 'review' => __('Review the extracted text, then analyze.'), 'error' => __('Could not extract text. Paste the message instead.')]
], JSON_UNESCAPED_UNICODE) }}">
    <a class="skip-link" href="#main">{{ __('product.skip') }}</a>

    <header class="header">
        <div class="header__inner">
            <a class="brand" href="{{ route('home') }}" aria-label="{{ __('interface.home_label') }}">
                <span class="brand-mark"><x-icon name="shield" /></span>
                <span class="brand-name">AmanLink</span>
            </a>

            <div class="header-quick">
                @if(auth()->user()?->canUseFamilyCircle())
                    <a class="family-bell" href="{{ route('family.index') }}#family-alerts"
                       data-family-bell data-source="{{ route('family.alerts') }}" data-summary="{{ route('family.alerts', ['summary' => 1]) }}"
                       @if(request()->routeIs('family.index')) aria-current="page" @endif>
                        <x-icon name="bell" />
                        <span class="visually-hidden">{{ __('family.inbox_link') }}</span>
                        <span class="family-bell__count" data-family-badge hidden></span>
                    </a>
                @endif
                <button class="menu-toggle" type="button" aria-controls="header-menu" aria-expanded="false" hidden>
                    <span>{{ app()->getLocale() === 'ar' ? 'القائمة' : 'Menu' }}</span>
                    <span class="menu-toggle__icon" aria-hidden="true"><i></i><i></i></span>
                </button>
            </div>

            <div class="header__menu" id="header-menu">
                <nav class="nav" aria-label="{{ __('product.menu') }}">
                    @auth
                        <a class="nav__link {{ request()->is('scan*') ? 'is-active' : '' }}" href="{{ route('scan.index') }}">{{ app()->getLocale() === 'ar' ? 'مساحة الفحص' : 'Scan workspace' }}</a>
                        <a class="nav__link {{ request()->is('message*') ? 'is-active' : '' }}" href="{{ route('message.index') }}">{{ __('interaction.message.title') }}</a>
                        <a class="nav__link {{ request()->is('directory*') ? 'is-active' : '' }}" href="{{ route('directory.index') }}">{{ __('interface.directory.title') }}</a>
                        <a class="nav__link {{ request()->is('call*') ? 'is-active' : '' }}" href="{{ route('call.index') }}">{{ app()->getLocale() === 'ar' ? 'تقييم مكالمة' : 'Call assessment' }}</a>
                        <a class="nav__link {{ request()->is('safety*') ? 'is-active' : '' }}" href="{{ route('safety.index') }}">{{ __('interface.safety') }}</a>
                    @else
                        <a class="nav__link {{ request()->is('directory*') ? 'is-active' : '' }}" href="{{ route('directory.index') }}">{{ __('interface.directory.title') }}</a>
                        <a class="nav__link {{ request()->is('call*') ? 'is-active' : '' }}" href="{{ route('call.index') }}">{{ app()->getLocale() === 'ar' ? 'إرشادات المكالمات' : 'Call guidance' }}</a>
                        <a class="nav__link {{ request()->is('about') ? 'is-active' : '' }}" href="{{ route('legal.page', ['page' => 'about']) }}">{{ app()->getLocale() === 'ar' ? 'عن المنصة' : 'About' }}</a>
                    @endauth
                </nav>

                <div class="nav-utilities">
                    @section('language-switch')
                    <form class="language-switch" method="POST" action="{{ route('language') }}">
                        @csrf
                        <button type="submit" name="locale" value="{{ app()->getLocale() === 'ar' ? 'en' : 'ar' }}" lang="{{ app()->getLocale() === 'ar' ? 'en' : 'ar' }}" aria-label="{{ app()->getLocale() === 'ar' ? 'Switch to English' : 'التحويل إلى العربية' }}">{{ app()->getLocale() === 'ar' ? 'EN' : 'عربي' }}</button>
                    </form>
                    @show
                    @auth
                        <details class="nav-dropdown account-menu">
                            <summary><x-user-avatar :user="auth()->user()" /><bdi>{{ auth()->user()->name }}</bdi><x-icon name="chevron-down" class="account-caret" /></summary>
                            <div class="nav-dropdown__panel">
                                <p class="account-menu__identity"><bdi>{{ auth()->user()->name }}</bdi><small>{{ auth()->user()->scan_credits }} {{ __('product.credits') }}</small></p>
                                <a href="{{ route('profile.index') }}">{{ __('interface.profile.title') }}</a>
                                <a href="{{ route('profile.index') }}#history">{{ __('product.history') }}</a>
                                <a href="{{ route('cases.index') }}">{{ __('product.saved_reports') }}</a>
                                <a href="{{ route('family.index') }}">{{ __('family.title') }}</a>
                                <a href="{{ route('safety.game') }}">{{ __('interface.practice') }}</a>
                                <a href="{{ route('account.data') }}">{{ __('interface.profile.details') }}</a>
                                @if(auth()->user()->isAdmin())<a href="{{ route('admin.index') }}">{{ __('product.admin') }}</a>@endif
                                <form class="account-menu__exit" method="POST" action="{{ route('auth.logout') }}">@csrf<button type="submit">{{ __('product.logout') }}</button></form>
                            </div>
                        </details>
                    @else
                        <a class="button button-small button-primary" href="{{ route('auth.google') }}">{{ __('product.login') }}</a>
                    @endauth
                </div>
            </div>
        </div>
        @if(auth()->user()?->canUseFamilyCircle())
            <div class="visually-hidden" role="status" data-family-live aria-live="polite" aria-atomic="true"></div>
            <aside class="family-toast" data-family-toast data-message="{{ __('family.new_alert') }}" hidden>
                <x-icon name="bell" />
                <div><strong>{{ __('family.new_alert') }}</strong><a href="{{ route('family.index') }}#family-alerts">{{ __('family.view_alerts') }}</a></div>
                <button type="button" data-family-dismiss aria-label="{{ __('family.dismiss_alert') }}"><x-icon name="close" /></button>
            </aside>
            <script src="{{ asset('js/family-alerts.js') }}?v={{ filemtime(public_path('js/family-alerts.js')) }}" defer></script>
        @endif
    </header>

    <main id="main" class="main" tabindex="-1">
        @if(session('success'))<div class="notice notice-success" role="status">{{ session('success') }}</div>@endif
        @if(session('error'))<div class="notice notice-error" role="alert"><x-icon name="alert" /><span>{{ session('error') }}</span></div>@endif
        @if($errors->any())<div class="notice notice-error" role="alert"><x-icon name="alert" /><div><strong>{{ __('smart.invalid') }}</strong><ul>@foreach($errors->all() as $message)<li>{{ $message }}</li>@endforeach</ul></div></div>@endif
        @auth
            @if(auth()->user()->legal_version !== config('legal.version') || !auth()->user()->legal_accepted_at)<x-legal-consent />@endif
        @endauth
        @yield('content')
    </main>

    <x-legal-footer />
    <script src="{{ asset('js/app.js') }}?v={{ filemtime(public_path('js/app.js')) }}" defer></script>
    <script src="{{ asset('js/safety.js') }}?v={{ filemtime(public_path('js/safety.js')) }}" defer></script>
    @stack('scripts')
</body>
</html>
