@props(['intelligence'])
<section id="admin-analytics" data-threat-dashboard data-timezone="{{ $intelligence['timezone'] }}" data-source="{{ route('admin.intelligence') }}"
         data-initial="{{ json_encode($intelligence) }}" aria-labelledby="admin-analytics-title">
    <header class="panel-heading">
        <span class="icon-tile icon-tile--lilac"><x-icon name="grid" /></span>
        <div>
            <h2 id="admin-analytics-title">{{ __('admin.analytics') }}</h2>
            <p>{{ __('interface.audit.dashboard_period', ['timezone' => $intelligence['timezone']]) }}</p>
        </div>
        <small data-intel-status role="status">{{ __('Updated now') }}</small>
    </header>
    <p>{{ __('Based on completed, saved results. A red result is a potential threat, not independent confirmation of a malicious domain. Failed checks are excluded.') }}</p>

    <div class="admin-chart-grid">
        <article class="admin-chart-panel">
            <h3>{{ __('Threat levels') }}</h3>
            <div class="admin-chart" hidden><canvas data-level-chart aria-label="{{ __('Distribution of threat levels') }}" role="img"></canvas></div>
            <div class="table-wrap" tabindex="0" role="region" aria-label="{{ __('Threat levels') }}">
                <table>
                    <tbody data-level-rows>
                        @foreach($intelligence['levels'] as $level => $count)
                            <tr><th scope="row">{{ __('experience.verdict.'.$level) }}</th><td><bdi>{{ $count }}</bdi></td></tr>
                        @endforeach
                    </tbody>
                </table>
            </div>
        </article>
        <article class="admin-chart-panel">
            <h3>{{ __('Scans per day') }}</h3>
            <div class="admin-chart" hidden><canvas data-daily-chart aria-label="{{ __('timezone.daily_chart') }}" role="img"></canvas></div>
            <details open data-chart-data>
                <summary>{{ __('Daily counts table') }}</summary>
                <div class="table-wrap" tabindex="0" role="region" aria-label="{{ __('Daily counts table') }}">
                    <table>
                        <tbody data-day-rows>
                            @foreach($intelligence['daily'] as $day => $count)
                                <tr><th scope="row"><bdi>{{ $day }}</bdi></th><td><bdi>{{ $count }}</bdi></td></tr>
                            @endforeach
                        </tbody>
                    </table>
                </div>
            </details>
        </article>
    </div>

    <div class="admin-domain-summary">
        <h3>{{ __('Top 5 domains with red results') }}</h3>
        <p>{{ __('Exact hostnames from link / domain scan metadata, ranked by red-result count. Repeated scans count separately. Message contents and email addresses are excluded.') }}</p>
        <div class="table-wrap" tabindex="0" role="region" aria-label="{{ __('Top 5 domains with red results') }}">
            <table>
                <thead><tr><th scope="col">{{ __('Hostname') }}</th><th scope="col">{{ __('Red results') }}</th></tr></thead>
                <tbody data-domain-rows>
                    @forelse($intelligence['domains'] as $host => $count)
                        <tr><th scope="row"><bdi>{{ $host }}</bdi></th><td><bdi>{{ $count }}</bdi></td></tr>
                    @empty
                        <tr><td colspan="2">{{ __('No matching domains in this period.') }}</td></tr>
                    @endforelse
                </tbody>
            </table>
        </div>
    </div>
</section>
<script src="{{ asset('js/vendor/chart.umd.min.js') }}" defer></script>
