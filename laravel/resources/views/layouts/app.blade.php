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
    <a class="skip-link" href="#main">{{ __('product.skip') }}</a>
    <header class="header"><div class="header__inner">
      <a href="{{ route('home') }}" class="logo" aria-label="AmanLink"><span class="logo__icon"><x-icon name="shield" /></span><span>AmanLink<span class="logo__dot">.</span></span></a>
      <button type="button" class="menu-toggle" aria-controls="header-menu" aria-expanded="false" hidden><span>{{ __('product.menu') }}</span><span class="menu-toggle__mark" aria-hidden="true"><i></i><i></i><i></i></span></button>
      <div class="header__menu" id="header-menu"><nav class="nav" aria-label="{{ __('product.menu') }}">
       <a href="{{ route('scan.index') }}" class="nav__link {{ request()->is('scan*','message*')?'is-active':'' }}">{{ __('product.scan_now') }}</a>
       <details class="nav-dropdown"><summary>{{ __('product.help') }}</summary><div class="nav-dropdown__panel">
        <a href="{{ route('call.index') }}">{{ __('fraud.call') }}</a><a href="{{ route('directory.index') }}">{{ __('directory.title') }}</a><a href="{{ route('legal.page',['page'=>'report-fraud']) }}">{{ __('legal.pages.report-fraud.title') }}</a><a href="{{ route('legal.page',['page'=>'faq']) }}">{{ __('legal.pages.faq.title') }}</a>
       </div></details>
       @auth<a href="{{ route('family.index') }}" class="nav__link {{ request()->is('family*')?'is-active':'' }}">{{ __('product.family') }} <span data-family-count data-alert-url="{{ route('family.alerts') }}" aria-live="polite"></span></a>@endauth
      </nav><div class="nav-utilities">
      <form class="language-switch" method="POST" action="{{ route('language') }}">@csrf<button name="locale" value="{{ app()->getLocale()==='ar'?'en':'ar' }}" lang="{{ app()->getLocale()==='ar'?'en':'ar' }}" aria-label="{{ __('product.language') }}">{{ app()->getLocale()==='ar'?'English':'العربية' }}</button></form>
      @auth<details class="nav-dropdown account-menu"><summary><x-user-avatar :user="auth()->user()" /><span>{{ __('product.account') }}</span></summary><div class="nav-dropdown__panel">
        <p class="account-menu__identity">{{ auth()->user()->name }}<small>{{ auth()->user()->scan_credits }} {{ __('product.credits') }}</small></p>
        <a href="{{ route('profile.index') }}">{{ __('product.profile') }}</a><a href="{{ route('scan.history') }}">{{ __('product.history') }}</a><a href="{{ route('cases.index') }}">{{ __('product.saved_reports') }}</a><a href="{{ route('account.data') }}">{{ __('product.data') }}</a>
        @if(auth()->user()->isAdmin())<a href="{{ route('admin.index') }}">{{ __('product.admin') }}</a>@endif
        <form method="POST" action="{{ route('auth.logout') }}">@csrf<button type="submit">{{ __('product.logout') }}</button></form>
      </div></details>@else<a href="{{ route('home') }}#sign-in" class="btn btn--ghost">{{ __('product.login') }}</a>@endauth
      </div></div></div></header>
    <main id="main" class="main" tabindex="-1">
        @if(session('success'))<div class="privacy-notice" role="status">{{ session('success') }}</div>@endif
        @if(session('error'))
            <div class="alert alert--error" role="alert"><x-icon name="alert" /><span>{{ session('error') }}</span></div>
        @endif
        @if($errors->any())
            <div class="alert alert--error" role="alert"><x-icon name="alert" /><div><strong>{{ __('smart.invalid') }}</strong><ul>@foreach($errors->all() as $message)<li>{{ $message }}</li>@endforeach</ul></div></div>
        @endif
        @auth
            @if(auth()->user()->legal_version !== config('legal.version') || !auth()->user()->legal_accepted_at)
                <x-legal-consent />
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
