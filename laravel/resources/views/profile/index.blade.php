@extends('layouts.app')
@section('title', __('interface.profile.title'))
@section('content')
<div class="interface-page profile-page">
    <header class="interface-heading interface-heading--actions">
        <h1>{{ __('interface.profile.title') }}</h1>
        <a class="button button-primary" href="{{ route('scan.index') }}">{{ __('product.scan_now') }} <x-icon name="arrow" class="dir-arrow" /></a>
    </header>

    <div class="account-summary">
        <div class="content-panel account-identity">
            <x-user-avatar :user="$user" :large="true" />
            <div>
                <h2><bdi>{{ $user->name }}</bdi></h2>
                <p><bdi dir="ltr">{{ $user->email }}</bdi></p>
                <small>{{ __($user->isAdmin() ? 'Administrator' : 'Member') }} · {{ __('Member since') }} <bdi>{{ $user->created_at->timezone('Asia/Amman')->format('Y-m-d') }}</bdi></small>
                @if($user->email_verified_at)
                    <small>{{ __('Email verified') }}</small>
                @endif
            </div>
        </div>
        <div class="content-panel account-usage">
            <div class="quota-heading">
                <h2 id="quota-title">{{ __('experience.daily_remaining') }}</h2>
                <p class="usage-number"><bdi>{{ $usage['daily_remaining'] }} / {{ $usage['daily_limit'] }}</bdi></p>
            </div>
            <progress class="quota-progress" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}" max="{{ max(1, $usage['daily_limit']) }}" value="{{ $usage['daily_remaining'] }}" aria-labelledby="quota-title"></progress>
            <div class="quota-caption">
                <small>{{ __('interface.profile.usage') }} <bdi>{{ number_format($usage['credits']) }}</bdi></small>
                @if($usage['in_progress'])<small>{{ __('experience.in_progress', ['count' => $usage['in_progress']]) }}</small>@endif
            </div>
            <small>{{ __('interface.profile.quota_reset') }} <time dir="ltr" datetime="{{ $usage['resets_at']->toIso8601String() }}">{{ $usage['resets_at']->format('Y-m-d H:i') }}</time> ({{ __('interface.profile.amman_time') }})</small>
        </div>
    </div>

    <nav class="account-shortcuts" aria-label="{{ __('interface.account_navigation') }}">
        @foreach([
            [route('cases.index'), 'file', 'peach', __('saved.title')],
            [route('family.index'), 'user', 'yellow', __('family.title')],
            [route('safety.game'), 'check', 'mint', __('interface.practice')],
            [route('account.data'), 'lock', 'lilac', __('interface.profile.details')],
            ['#history', 'history', 'mint', __('interface.profile.activity')],
            ['#settings', 'grid', 'yellow', __('interface.profile.preferences')],
        ] as [$href, $icon, $tone, $label])
            <a href="{{ $href }}"><span class="icon-tile icon-tile--{{ $tone }}"><x-icon :name="$icon" /></span><strong>{{ $label }}</strong><x-icon name="arrow" class="dir-arrow" /></a>
        @endforeach
    </nav>

    <section id="history" class="account-history" aria-labelledby="account-history-title">
        <header class="interface-heading interface-heading--actions">
            <div>
                <h2 id="account-history-title">{{ __('interface.profile.activity') }}</h2>
                <p>{{ __('interface.profile.activity_intro') }}</p>
            </div>
            <a class="button button-secondary" href="{{ route('profile.export', $filters) }}">{{ __('Download CSV') }}</a>
        </header>

        <div class="history-counts" aria-label="{{ __('Results across your history') }}">
            @foreach(['potential_threat', 'use_caution', 'no_warning'] as $level)
                <a class="risk-label risk-label--{{ $level }}" href="{{ route('profile.index', array_merge($filters, ['level' => $level])) }}#history" @if(($filters['level'] ?? '') === $level) aria-current="true" @endif>
                    <strong>{{ (int)($counts[$level] ?? 0) }}</strong> {{ __('experience.verdict.'.$level) }}
                </a>
            @endforeach
        </div>
        <form class="account-filters" action="{{ route('profile.index') }}#history" method="GET" aria-label="{{ __('Filter your scan history') }}">
            <label class="account-history-search">
                {{ __('experience.search_history') }}
                <input type="search" name="q" maxlength="100" dir="auto" value="{{ $filters['q'] ?? '' }}">
            </label>
            <label>
                {{ __('experience.sort_history') }}
                <select name="sort">
                    <option value="newest">{{ __('experience.newest') }}</option>
                    <option value="oldest" @selected(($filters['sort'] ?? '') === 'oldest')>{{ __('experience.oldest') }}</option>
                </select>
            </label>
            <label>
                {{ __('Scan type') }}
                <select name="type">
                    <option value="">{{ __('All types') }}</option>
                    @foreach(['link', 'file', 'sms', 'qr', 'domain', 'email', 'breach'] as $value)
                        <option value="{{ $value }}" @selected(($filters['type'] ?? '') === $value)>{{ __('catalog.'.$value.'.name') }}</option>
                    @endforeach
                </select>
            </label>
            <label>
                {{ __('Result') }}
                <select name="level">
                    <option value="">{{ __('All results') }}</option>
                    @foreach(['potential_threat', 'use_caution', 'no_warning'] as $value)
                        <option value="{{ $value }}" @selected(($filters['level'] ?? '') === $value)>{{ __('experience.verdict.'.$value) }}</option>
                    @endforeach
                </select>
            </label>
            <label>{{ __('From') }} <input type="date" name="from" value="{{ $filters['from'] ?? '' }}"></label>
            <label>{{ __('To') }} <input type="date" name="to" value="{{ $filters['to'] ?? '' }}"></label>
            <div class="account-filter-actions">
                <button class="button button-primary" type="submit">{{ __('Apply filters') }}</button>
                <a class="button button-secondary" href="{{ route('profile.index') }}#history">{{ __('Reset') }}</a>
            </div>
        </form>

        @if($scans->isEmpty())
            <div class="empty-state">
                <h3>{{ __($totalScans ? 'No matching scans.' : 'Your history starts here.') }}</h3>
                <p>{{ __($totalScans ? 'Try another filter or reset your search.' : 'Run your first check and its result metadata will appear here.') }}</p>
            </div>
        @else
            <div class="records-list">
                @foreach($scans as $scan)
                    <a class="record-link" href="{{ route('profile.scan', $scan->id) }}">
                        <span class="icon-tile"><x-icon name="history" /></span>
                        <div>
                            <strong>{{ $scan->scan_type_label }}</strong>
                            <p dir="auto">{{ $scan->summary }}</p>
                            <small><time dir="ltr" datetime="{{ $scan->created_at->toIso8601String() }}">{{ $scan->created_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</time></small>
                        </div>
                        <span class="risk-label risk-label--{{ $scan->threat_level }}">{{ $scan->threat_label }}</span>
                    </a>
                @endforeach
            </div>
            {{ $scans->fragment('history')->links('pagination.links') }}
        @endif
        <p class="page-note">{{ __('CSV exports include up to 10,000 matching records and contain result metadata only.') }}</p>

        <details class="account-activity">
            <summary>{{ __('Your last seven days') }}</summary>
            <p class="page-note">{{ __('timezone.activity') }}</p>
            <ul>
                @foreach($usage['activity'] as $day)
                    <li><time dir="ltr">{{ $day['date'] }}</time> <strong>{{ $day['count'] }}</strong></li>
                @endforeach
            </ul>
        </details>
    </section>

    <section id="settings" aria-labelledby="account-settings-title">
        <header class="interface-heading"><h2 id="account-settings-title">{{ __('interface.profile.preferences') }}</h2></header>
        <x-experience-preference :user="$user" id="experience" />
        <div class="action-row">
            <a class="text-link" href="{{ route('safety.settings') }}">{{ __('Reading & account settings') }}</a>
            <a class="text-link" href="{{ route('feedback.mine') }}">{{ __('eval_lab.mine') }}</a>
        </div>
    </section>

    <details class="content-panel account-quick-check">
        <summary>{{ __('smart.title') }}</summary>
        <x-smart-entry id="profile-smart" />
    </details>

    <div class="action-row account-exit">
        @if($user->isAdmin())
            <a class="button button-secondary" href="{{ route('admin.index') }}">{{ __('product.admin') }}</a>
        @endif
        <form method="POST" action="{{ route('auth.logout') }}">
            @csrf
            <button class="button button-secondary button-danger" type="submit">{{ __('product.logout') }}</button>
        </form>
    </div>
</div>
@endsection
