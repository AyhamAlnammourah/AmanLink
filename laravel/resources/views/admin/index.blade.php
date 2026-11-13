@extends('layouts.app')
@section('title', 'Administration')
@section('content')
<p class="privacy-notice">{{ __('security.admin_step_up') }} <a href="{{ route('account.data') }}">{{ __('rights.reauth') }}</a></p>
<p><a class="btn btn--ghost" href="{{ route('legal.inbox') }}">{{ __('legal.inbox') }}</a></p>
<p><a class="btn btn--ghost" href="{{ route('directory.admin') }}">{{ __('directory.admin') }}</a></p>
<p><a class="btn btn--ghost" href="{{ route('reports.moderation') }}">Review community reports â†’</a></p>
<p><a class="btn btn--ghost" href="{{ route('evaluation.index') }}">Open Evaluation Lab Â· Ù…Ø®ØªØ¨Ø± Ø§Ù„ØªÙ‚ÙŠÙŠÙ… â†’</a></p>
<div class="workspace-header"><div><span class="eyebrow">AMANLINK CONTROL ROOM</span><h1>A clear view of your platform.</h1><p>Manage accounts, scan credits, and service credentials.</p></div><span class="workspace-badge"><x-icon name="lock" /> Administrator access</span></div>
<div class="admin-stats">@foreach(['users' => 'Accounts', 'scans' => 'Saved scans', 'today' => 'Completed today', 'threats' => 'Potential threats'] as $key => $label)<article><span>{{ $label }}</span><strong>{{ number_format($stats[$key]) }}</strong></article>@endforeach</div>
<p role="status" class="privacy-notice">{{ __('diagnostics.'.$engineDiagnostic['state']) }}</p>
<p><a class="btn btn--ghost" href="{{ route('content.admin') }}">{{ __('product.content_title') }}</a></p>
<x-threat-dashboard :intelligence="$intelligence" />
<section class="result-section admin-section"><div class="section-heading"><div><h2>Service credentials</h2><p>Stored keys are encrypted. Leave the key blank to keep its saved value. Changes apply to new requests.</p></div><span class="tag">Engine {{ $engineStatus ? 'online' : 'unavailable' }}</span></div>
<div class="admin-provider-grid">
@foreach(config('amanlink.providers') as $provider => $definition)
    @php($credential = $credentials->get($provider))
    @php($configured = $credential && !$credential->enabled ? false : (($credential && $credential->secret) ? true : ($engineStatus['providers'][$definition['setting']] ?? null)))
    <form method="POST" action="{{ route('admin.providers.update', $provider) }}" class="provider-form">@csrf @method('PUT')
        <div class="provider-heading"><strong>{{ $definition['label'] }}</strong><span class="tag">{{ $credential && !$credential->enabled ? 'Disabled' : ($configured === null ? 'Status unknown' : ($configured ? 'Configured' : 'Key needed')) }}</span></div>
        <label for="key-{{ $provider }}">Replace API key</label><input type="password" id="key-{{ $provider }}" name="secret" autocomplete="new-password" placeholder="Enter a new key to replace it" minlength="8" maxlength="1024">
        <label class="provider-switch"><input type="checkbox" name="enabled" value="1" @checked($credential?->enabled ?? true)> Enable this integration</label>
        <button class="btn btn--primary btn--sm" type="submit">Save settings</button>
    </form>
@endforeach
</div><p class="field-hint">Scan credits are application usage credits, not a provider's billable model tokens. Provider billing remains subject to your service account.</p></section>
<section class="result-section admin-section"><h2>Accounts & usage limits</h2><p class="field-hint">{{ __('timezone.admin_help') }}</p>
<div class="admin-users">@foreach($users as $account)
<form method="POST" action="{{ route('admin.users.update', $account) }}" class="admin-user-row">@csrf @method('PUT')
    <div class="admin-user-identity"><strong>{{ $account->name }}</strong><span>{{ $account->email }}</span><span class="tag">{{ $account->isAdmin() ? 'Administrator' : ($account->is_suspended ? 'Suspended' : 'Member') }}</span></div>
    <label>Credits<input type="number" name="scan_credits" min="0" max="1000000" value="{{ $account->scan_credits }}" required></label>
    <label>Scans / day<input type="number" name="daily_scan_limit" min="0" max="10000" value="{{ $account->daily_scan_limit }}" required></label>
    <label class="provider-switch"><input type="checkbox" name="is_suspended" value="1" @checked($account->is_suspended) @disabled($account->isAdmin())> Suspend</label><button type="submit" class="btn btn--ghost btn--sm">Update</button>
</form>@endforeach</div><div class="pagination">{{ $users->links() }}</div></section>
<section class="result-section"><h2>Recent administration events</h2><div class="admin-audit">@forelse($events as $event)<div><strong>{{ str_replace(['.', '_'], ' ', $event->action) }}</strong><span>Target: {{ $event->target }} Â· {{ \Carbon\Carbon::parse($event->created_at, 'UTC')->timezone(config('amanlink.quota_timezone'))->format('Y-m-d H:i:s') }} Â· {{ __('timezone.label') }}</span></div>@empty<p class="field-hint">Settings changes will appear here. Secret values are never recorded.</p>@endforelse</div></section>
@endsection
