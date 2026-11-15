@extends('layouts.app')
@section('title', __('Administration'))
@section('content')
<div class="interface-page admin-page">
    <header class="interface-heading">
        <h1>{{ __('Administration') }}</h1>
        <p>{{ __('Manage accounts, scan credits, and service credentials.') }}</p>
    </header>

    <nav class="admin-section-nav" aria-label="{{ __('admin.sections') }}">
        <a href="#admin-overview">{{ __('admin.overview') }}</a>
        <a href="#admin-review">{{ __('admin.review') }}</a>
        <a href="#admin-analytics">{{ __('admin.analytics') }}</a>
        <a href="#admin-integrations">{{ __('admin.integrations') }}</a>
        <a href="#admin-accounts">{{ __('admin.accounts') }}</a>
        <a href="#admin-events">{{ __('admin.activity') }}</a>
    </nav>

    <section id="admin-overview" aria-labelledby="admin-overview-title">
        <header class="panel-heading">
            <span class="icon-tile icon-tile--mint"><x-icon name="grid" /></span>
            <div><h2 id="admin-overview-title">{{ __('admin.overview') }}</h2><p>{{ __('timezone.label') }}</p></div>
        </header>
        <dl class="admin-stats">
            @foreach(['users' => 'Accounts', 'scans' => 'Saved scans', 'today' => 'Completed today', 'threats' => 'Potential threats'] as $key => $label)
                <div><dt>{{ __($label) }}</dt><dd><bdi>{{ number_format($stats[$key]) }}</bdi></dd></div>
            @endforeach
        </dl>
        <div class="admin-engine">
            <span class="family-pill {{ $engineDiagnostic['connected'] ? 'family-pill--active' : 'family-pill--pending' }}">{{ __('admin.engine') }}</span>
            <p>{{ __('diagnostics.'.$engineDiagnostic['state']) }}</p>
        </div>
    </section>

    <section id="admin-review" aria-labelledby="admin-review-title">
        <header class="panel-heading">
            <span class="icon-tile icon-tile--lilac"><x-icon name="file" /></span>
            <div><h2 id="admin-review-title">{{ __('admin.review') }}</h2></div>
        </header>
        <nav class="admin-destinations" aria-label="{{ __('admin.review') }}">
            @foreach([
                ['directory.admin', 'globe', 'mint', __('directory.admin')],
                ['reports.moderation', 'alert', 'peach', __('Community report review')],
                ['legal.inbox', 'mail', 'yellow', __('legal.inbox')],
                ['evaluation.index', 'check', 'mint', __('Evaluation Lab')],
                ['content.admin', 'file', 'lilac', __('product.content_title')],
            ] as [$route, $icon, $tone, $label])
                <a href="{{ route($route) }}">
                    <span class="icon-tile icon-tile--{{ $tone }}"><x-icon :name="$icon" /></span>
                    <strong>{{ $label }}</strong><x-icon name="arrow" class="dir-arrow" />
                </a>
            @endforeach
        </nav>
    </section>

    <x-threat-dashboard :intelligence="$intelligence" />

    <section id="admin-integrations" aria-labelledby="admin-integrations-title">
        <header class="panel-heading">
            <span class="icon-tile icon-tile--yellow"><x-icon name="lock" /></span>
            <div>
                <h2 id="admin-integrations-title">{{ __('admin.integrations') }}</h2>
                <p>{{ __('Stored keys are encrypted. Leave the key blank to keep its saved value. Changes apply to new requests.') }}</p>
            </div>
        </header>
        <p class="admin-reauth">{{ __('security.admin_step_up') }} <a href="{{ route('account.data') }}">{{ __('rights.reauth') }}</a></p>
        <div class="admin-editor-grid admin-integrations-grid">
            @foreach($providers as $provider => $integration)
                <form class="admin-editor form-stack" method="POST" action="{{ route('admin.providers.update', $provider) }}">
                    @csrf
                    @method('PUT')
                    <div class="admin-editor__heading">
                        <h3><bdi>{{ $integration['label'] }}</bdi></h3>
                        <span class="family-pill family-pill--{{ $integration['state'] }}">{{ __('admin.provider.'.$integration['state']) }}</span>
                    </div>
                    <div class="form-field">
                        <label for="key-{{ $provider }}">{{ __('Replace API key') }}</label>
                        <input type="password" id="key-{{ $provider }}" name="secret" dir="ltr"
                               autocomplete="new-password" minlength="8" maxlength="1024">
                    </div>
                    <label class="consent-label">
                        <input type="checkbox" name="enabled" value="1" @checked($integration['enabled'])>
                        <span>{{ __('Enable this integration') }}</span>
                    </label>
                    <div><button class="button button-small button-primary" type="submit">{{ __('Save settings') }}</button></div>
                </form>
            @endforeach
        </div>
        <p>{{ __('Scan credits are application usage credits, not a provider\'s billable model tokens. Provider billing remains subject to your service account.') }}</p>
    </section>

    <section id="admin-accounts" aria-labelledby="admin-accounts-title">
        <header class="panel-heading">
            <span class="icon-tile icon-tile--mint"><x-icon name="user" /></span>
            <div><h2 id="admin-accounts-title">{{ __('Accounts & usage limits') }}</h2><p>{{ __('timezone.admin_help') }}</p></div>
        </header>
        <div class="admin-editor-grid">
            @foreach($users as $account)
                <form class="admin-editor form-stack" method="POST" action="{{ route('admin.users.update', $account) }}">
                    @csrf
                    @method('PUT')
                    <div class="admin-editor__heading">
                        <div><h3><bdi>{{ $account->name }}</bdi></h3><small><bdi>{{ $account->email }}</bdi></small></div>
                        <span class="family-pill">{{ $account->isAdmin() ? __('Administrator') : ($account->is_suspended ? __('Suspended') : __('Member')) }}</span>
                    </div>
                    <div class="admin-amounts">
                        <label class="form-field">{{ __('Credits') }}<input type="number" name="scan_credits" min="0" max="1000000" value="{{ $account->scan_credits }}" required></label>
                        <label class="form-field">{{ __('Scans / day') }}<input type="number" name="daily_scan_limit" min="0" max="10000" value="{{ $account->daily_scan_limit }}" required></label>
                    </div>
                    @unless($account->isAdmin())
                        <label class="consent-label">
                            <input type="checkbox" name="is_suspended" value="1" @checked($account->is_suspended)>
                            <span>{{ __('Suspend') }}</span>
                        </label>
                    @endunless
                    <div><button class="button button-small button-primary" type="submit">{{ __('Update') }}</button></div>
                </form>
            @endforeach
        </div>
        {{ $users->fragment('admin-accounts')->links('pagination.links') }}
    </section>

    <section id="admin-events" aria-labelledby="admin-events-title">
        <header class="panel-heading">
            <span class="icon-tile icon-tile--lilac"><x-icon name="history" /></span>
            <div><h2 id="admin-events-title">{{ __('Recent administration events') }}</h2><p>{{ __('timezone.label') }}</p></div>
        </header>
        @if($events->isNotEmpty())
            <ul class="admin-event-list">
                @foreach($events as $event)
                    @php($eventTime = \Illuminate\Support\Carbon::parse($event->created_at, 'UTC')->timezone(config('amanlink.quota_timezone', 'Asia/Amman')))
                    <li>
                        <div>
                            <strong>{{ __('admin.event.'.(in_array($event->action, ['user.limits_updated', 'provider.updated'], true) ? str_replace('.', '_', $event->action) : 'recorded')) }}</strong>
                            <small>{{ __('admin.target') }} <bdi>{{ $providers[$event->target]['label'] ?? $event->target }}</bdi></small>
                        </div>
                        <time dir="ltr" datetime="{{ $eventTime->toIso8601String() }}">{{ $eventTime->format('Y-m-d H:i:s') }}</time>
                    </li>
                @endforeach
            </ul>
        @else
            <p>{{ __('Settings changes will appear here. Secret values are never recorded.') }}</p>
        @endif
    </section>
</div>
@endsection
