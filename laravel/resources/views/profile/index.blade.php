@extends('layouts.app')
@section('title', 'Your profile')
@section('content')
<x-smart-entry id="profile-smart" />
<p><a href="{{ route('feedback.mine') }}">{{ __('eval_lab.mine') }}</a></p>
<p><a class="btn btn--ghost" href="{{ route('account.data') }}">{{ __('rights.title') }}</a></p>
<x-experience-preference :user="$user" id="experience" />
<p><a class="btn btn--ghost" href="{{ route('safety.settings') }}">Reading preferences, exports & account settings →</a></p>
<div class="workspace-header profile-page-header"><div><span class="eyebrow">YOUR AMANLINK ACCOUNT</span><h1>Your space. Your next step.</h1><p>Account details, usage, and your scan history, together.</p></div><a href="{{ route('message.index') }}" class="btn btn--primary">Check a message <x-icon name="arrow" /></a></div>
<div class="profile-overview">
    <section class="profile-identity">
        <x-user-avatar :user="$user" :large="true" />
        <div><h2>{{ $user->name }}</h2><p class="profile-email">{{ $user->email }}</p><div class="profile-badges"><span class="tag">{{ $user->isAdmin() ? 'Administrator' : 'Member' }}</span><span class="tag">{{ $user->provider === 'google' ? 'Google account' : 'Local test account' }}</span>@if($user->email_verified_at)<span class="tag"><x-icon name="check" /> Email verified</span>@endif</div></div>
        <dl class="profile-facts"><div><dt>Member since</dt><dd>{{ $user->created_at->timezone($usage['timezone'])->format('M j, Y') }}</dd></div><div><dt>Account status</dt><dd>{{ $user->is_suspended ? 'Suspended' : 'Active' }}</dd></div><div><dt>Most recent scan</dt><dd>{{ $lastScan ? $lastScan->created_at->timezone($usage['timezone'])->format('M j, Y · H:i') : 'Your first scan is ahead' }}</dd></div></dl>
        @if($user->provider === 'google')<p class="profile-photo-note"><x-icon name="google" /> Your photo and name come from Google and refresh when you sign in. Manage them in your Google account.</p>@else<p class="profile-photo-note">This is a local testing account. Google profile photos appear when you sign in with Google.</p>@endif
        @if($user->isAdmin())<a href="{{ route('admin.index') }}" class="profile-admin-link">Open administration <x-icon name="arrow" /></a>@endif
    </section>
    <section class="profile-usage" aria-label="Your scan allowance">
        <div class="profile-usage-heading"><div><span class="eyebrow">YOUR ALLOWANCE</span><h2>Know where you stand.</h2></div><x-icon name="shield" /></div>
        <div class="profile-stats"><article><span>Scan credits remaining</span><strong>{{ number_format($usage['credits']) }}</strong><p>One credit per completed scan</p></article><article><span>Scans available now</span><strong>{{ number_format($usage['available_now']) }}</strong><p>Based on your credits and daily limit</p></article></div>
        <div class="profile-daily"><div><strong>Today's allowance</strong><span>{{ $usage['completed_today'] }} completed · {{ $usage['daily_limit'] }} daily limit</span></div><progress max="{{ max(1, $usage['daily_limit']) }}" value="{{ min($usage['daily_limit'], $usage['completed_today'] + $usage['in_progress']) }}" aria-label="Daily scan allowance used"></progress><p>{{ $usage['daily_remaining'] }} remaining today @if($usage['in_progress']) · {{ $usage['in_progress'] }} in progress @endif</p></div>
        <div class="profile-usage-footer"><span>{{ __('timezone.reset_at', ['date' => $usage['resets_at']->format('M j · H:i')]) }}</span><span>{{ $usage['refunded_today'] }} failed request(s) refunded today.</span></div>
    </section>
</div>
<div class="profile-secondary">
    <section class="result-section profile-activity"><h2>Your last seven days</h2><p class="field-hint">{{ __('timezone.activity') }}</p><div class="activity-chart" role="list" aria-label="Completed scans per day">@foreach($usage['activity'] as $day)<div role="listitem" aria-label="{{ $day['date'] }}: {{ $day['count'] }} completed scans"><strong>{{ $day['count'] }}</strong><div class="activity-track"><span style="height:{{ $day['count'] ? max(8, round($day['count'] / max(1, collect($usage['activity'])->max('count')) * 100)) : 0 }}%"></span></div><span>{{ $day['label'] }}</span></div>@endforeach</div></section>
    <section class="result-section profile-settings"><h2>Account & privacy</h2><div><x-icon name="google" /><p><strong>{{ $user->provider === 'google' ? 'Sign-in managed by Google' : 'Local testing sign-in' }}</strong><span>{{ $user->provider === 'google' ? 'Your Google identity is the source for your name, email, and photo.' : 'This development account is separate from your Google account.' }}</span></p></div><div><x-icon name="lock" /><p><strong>History keeps result metadata</strong><span>Raw screenshots, uploaded files, and message text are not added to your history. Saved metadata can be inspected below.</span></p></div><div><x-icon name="shield" /><p><strong>Your allowance is managed by the administrator</strong><span>Credits and daily limits are separate. Failed requests do not spend a credit.</span></p></div></section>
</div>
<section id="history" class="profile-history">
    <div class="section-heading"><div><span class="eyebrow">YOUR HISTORY</span><h2>A record of your checks.</h2><p>{{ number_format($totalScans) }} saved scans across your account.</p></div><a class="btn btn--ghost btn--sm" href="{{ route('profile.export', array_filter($filters, fn($value) => $value !== null && $value !== '')) }}">Download CSV <x-icon name="file" /></a></div>
    <div class="history-summary" aria-label="Results across your history">@foreach(['potential_threat' => 'Potential threats', 'use_caution' => 'Need caution', 'no_warning' => 'No warning signs'] as $level => $label)<a href="{{ route('profile.index', array_merge($filters, ['level' => $level])) }}#history"><span class="history-summary-dot history-summary-dot--{{ $level }}"></span><strong>{{ (int) ($counts[$level] ?? 0) }}</strong><span>{{ $label }}</span></a>@endforeach</div>
    <form action="{{ route('profile.index') }}#history" method="GET" class="history-filters" aria-label="Filter your scan history">
        <label>Scan type<select name="type"><option value="">All types</option>@foreach(['link' => 'Links', 'file' => 'Files', 'sms' => 'Messages / SMS', 'qr' => 'QR codes', 'domain' => 'Domains', 'email' => 'Email headers', 'breach' => 'Breach checks'] as $value => $label)<option value="{{ $value }}" @selected(($filters['type'] ?? '') === $value)>{{ $label }}</option>@endforeach</select></label>
        <label>Result<select name="level"><option value="">All results</option>@foreach(['potential_threat' => 'Potential threat', 'use_caution' => 'Use caution', 'no_warning' => 'No warning signs'] as $value => $label)<option value="{{ $value }}" @selected(($filters['level'] ?? '') === $value)>{{ $label }}</option>@endforeach</select></label>
        <label>From<input type="date" name="from" value="{{ $filters['from'] ?? '' }}"></label><label>To<input type="date" name="to" value="{{ $filters['to'] ?? '' }}"></label><button class="btn btn--primary btn--sm" type="submit">Apply filters</button><a class="history-filter-reset" href="{{ route('profile.index') }}#history">Reset</a>
    </form>
    @if($scans->isEmpty())
        <div class="empty-state"><div class="empty-state__icon"><x-icon name="history" /></div><h3>{{ $totalScans ? 'No matching scans.' : 'Your history starts here.' }}</h3><p>{{ $totalScans ? 'Try another filter or reset your search.' : 'Run your first check and its result metadata will appear here.' }}</p><a href="{{ $totalScans ? route('profile.index').'#history' : route('scan.index') }}" class="btn btn--primary">{{ $totalScans ? 'Reset filters' : 'Start a scan' }}</a></div>
    @else
        <p class="field-hint">{{ number_format($scans->total()) }} matching result(s). Select a scan to inspect its saved metadata.</p>
        <div class="history-list">
        @foreach($scans as $scan)
            <a href="{{ route('profile.scan', $scan->id) }}" class="history-item profile-history-item history-item--{{ $scan->threat_level }}"><span class="history-item__badge history-item__badge--{{ $scan->threat_level }}">{{ $scan->threat_level === 'no_warning' ? '✓' : '!' }}</span><div class="history-item__content"><div class="history-item__header"><strong class="history-item__type">{{ $scan->scan_type_label }}</strong><time class="history-item__date" datetime="{{ $scan->created_at->toIso8601String() }}">{{ $scan->created_at->timezone($usage['timezone'])->format('M j, Y · H:i') }}</time></div><p class="history-item__summary">{{ $scan->summary }}</p><span class="history-item__level history-item__level--{{ $scan->threat_color }}">{{ $scan->threat_label }}</span></div><x-icon name="arrow" /></a>
        @endforeach
        </div><div class="pagination">{{ $scans->links() }}</div>
    @endif
    <p class="field-hint">CSV exports include up to 10,000 matching records and contain result metadata only.</p>
</section>
@endsection
