<!DOCTYPE html>
<html lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <meta name="theme-color" content="#183e36">
    <meta name="format-detection" content="telephone=no">
    <link rel="manifest" href="{{ asset('manifest.webmanifest') }}">
    <meta name="description" content="A little clarity before you click. Check suspicious links, messages, files and more with AmanLink.">
    <title>@yield('title', 'AmanLink') — AmanLink</title>
    <link rel="icon" href="{{ asset('favicon.svg') }}" type="image/svg+xml">
    <link rel="stylesheet" href="{{ asset('css/app.css') }}?v={{ filemtime(public_path('css/app.css')) }}">
    <link rel="stylesheet" href="{{ asset('css/legal.css') }}?v={{ filemtime(public_path('css/legal.css')) }}">
    @stack('styles')
</head>
<body class="{{ auth()->check() ? 'is-authenticated' : 'is-guest' }} {{ (auth()->user()?->font_scale ?? 100)>100 ? 'font-scaled' : '' }} {{ (auth()->user()?->font_scale ?? 100)>=150 ? 'large-text' : '' }}" style="--font-factor:{{ max(100,min(200,auth()->user()?->font_scale ?? 100))/100 }}" data-auto-read="{{ auth()->user()?->auto_read ? '1' : '0' }}">
    <a class="skip-link" href="#main">Skip to content</a>
    <header class="header">
        <div class="header__inner">
            <a href="{{ route('home') }}" class="logo" aria-label="AmanLink home"><span class="logo__icon"><x-icon name="shield" /></span><span>Aman<span class="logo__light">Link</span><span class="logo__dot">.</span></span></a>
            <button type="button" class="menu-toggle" aria-controls="header-menu" aria-expanded="false" hidden>
                <span>Menu</span>
                <span class="menu-toggle__mark" aria-hidden="true"><i></i><i></i><i></i></span>
            </button>
            <div class="header__menu" id="header-menu">
                <nav class="nav" aria-label="Main navigation">
                    <a href="{{ route('call.index') }}" class="nav__link">{{ __('fraud.call') }}</a>
                    <a href="{{ route('directory.index') }}" class="nav__link">{{ __('directory.title') }}</a>
                    @auth
                        <a href="{{ route('family.index') }}" class="nav__link {{ request()->is('family*') ? 'is-active' : '' }}">Family <span data-family-count data-alert-url="{{ route('family.alerts') }}" aria-live="polite"></span></a>
                        <a href="{{ route('cases.index') }}" class="nav__link {{ request()->is('cases*') ? 'is-active' : '' }}">Cases</a>
                        <a href="{{ route('message.index') }}" class="nav__link {{ request()->is('message*') ? 'is-active' : '' }}"><x-icon name="message" /> Message lab</a>
                        @if(Auth::user()->isAdmin())<a href="{{ route('admin.index') }}" class="nav__link {{ request()->is('admin*') ? 'is-active' : '' }}">Admin</a>@endif
                        <a href="{{ route('scan.index') }}" class="nav__link {{ request()->is('scan*') ? 'is-active' : '' }}" @if(request()->is('scan*')) aria-current="page" @endif><x-icon name="grid" /> Scan workspace</a>
                        <a href="{{ route('profile.index') }}" class="nav__link {{ request()->is('profile*', 'history') ? 'is-active' : '' }}" @if(request()->is('profile*', 'history')) aria-current="page" @endif><x-icon name="user" /> Profile</a>
                    @else
                        <a href="{{ route('home') }}#tools" class="nav__link">The toolkit</a>
                        <a href="{{ route('home') }}#how-it-works" class="nav__link">How it works</a>
                    @endauth
                </nav>
                @auth<span class="usage-chip">{{ Auth::user()->scan_credits }} credits</span>@endauth
                @auth
                    <div class="account"><a href="{{ route('profile.index') }}" class="account-profile" aria-label="Your profile"><x-user-avatar :user="Auth::user()" /><span class="nav__name">{{ Auth::user()->name }}</span></a><form method="POST" action="{{ route('auth.logout') }}">@csrf<button type="submit" class="btn btn--ghost btn--sm">Sign out</button></form></div>
                @else
                    <a href="{{ route('home') }}#sign-in" class="btn btn--primary btn--sm">Get started <x-icon name="arrow" /></a>
                @endauth
            </div>
        </div>
    </header>
    <main id="main" class="main" tabindex="-1">
        @if(session('success'))<div class="privacy-notice" role="status">{{ session('success') }}</div>@endif
        @if(session('error'))
            <div class="alert alert--error" role="alert"><x-icon name="alert" /><span>{{ session('error') }}</span></div>
        @endif
        @if($errors->any())
            <div class="alert alert--error" role="alert"><x-icon name="alert" /><div><strong>Please check your input.</strong><ul>@foreach($errors->all() as $message)<li>{{ $message }}</li>@endforeach</ul></div></div>
        @endif
        @auth
            @if(auth()->user()->legal_version !== config('legal.version') || !auth()->user()->legal_accepted_at)
                <x-legal-consent />
            @endif
            @if(auth()->user()->experience_level_chosen_at === null)
                <x-experience-preference :user="auth()->user()" :prompt="true" id="experience-welcome" />
            @endif
        @endauth
        @yield('content')
    </main>
    <x-legal-footer />
    <script src="{{ asset('js/app.js') }}?v={{ filemtime(public_path('js/app.js')) }}" defer></script>
    <script src="{{ asset('js/safety.js') }}?v={{ filemtime(public_path('js/safety.js')) }}" defer></script>
    @stack('scripts')
</body>
</html>
