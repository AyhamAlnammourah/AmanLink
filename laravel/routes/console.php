<?php
\Illuminate\Support\Facades\Schedule::command('sanctum:prune-expired --hours=24')->dailyAt('00:35')->timezone('Asia/Amman')->withoutOverlapping();
\Illuminate\Support\Facades\Artisan::command('feedback:prune',function(){ $this->info((string)app(\App\Services\ScanFeedbackService::class)->prune()); });
\Illuminate\Support\Facades\Schedule::command('feedback:prune')->dailyAt('00:25')->timezone('Asia/Amman')->withoutOverlapping()->name('feedback-raw-retention');
\Illuminate\Support\Facades\Artisan::command('legal:prune', function () {
    $this->info((string) app(\App\Services\Web\LegalDesk::class)->prune());
})->purpose('Remove categorical contact/rights tickets closed at least 90 days ago; never purge accounts');
\Illuminate\Support\Facades\Schedule::command('legal:prune')->dailyAt('00:20')->timezone('Asia/Amman')->withoutOverlapping()->name('legal-closed-request-cleanup');

\Illuminate\Support\Facades\Artisan::command('directory:check-domains', function () {
    $counts=app(\App\Jobs\RecheckDirectoryDomains::class)->handle(app(\App\Services\Directory\DirectoryMaintenance::class));
    $this->info(__('directory.checked',['checked'=>$counts['checked'],'review'=>$counts['review']]));
})->purpose('Check approved public directory domain health; flag review, never delete or renew verification');
\Illuminate\Support\Facades\Schedule::command('directory:check-domains')->monthlyOn(1,'03:15')->timezone('Asia/Amman')->withoutOverlapping()->name('directory-monthly-health');

/*
|--------------------------------------------------------------------------
| Console Routes
|--------------------------------------------------------------------------
*/

\Illuminate\Support\Facades\Artisan::command('oauth:check', function () {
    $this->info('OAuth configuration (credentials are never printed)');
    $this->line('Application URL: ' . config('app.url'));
    $this->line('Configuration cache: ' . (app()->configurationIsCached() ? 'enabled; run config:clear after .env changes' : 'not cached'));
    foreach (['google', 'facebook'] as $provider) {
        $this->newLine();
        $this->line(ucfirst($provider));
        $configured = (bool) config("services.$provider.client_id") && (bool) config("services.$provider.client_secret");
        $this->line('Credentials: ' . ($configured ? 'both present (not validated by the provider)' : 'missing client ID or secret'));
        $this->line('TLS certificate verification: enabled' . (isset(config("services.$provider.guzzle")['curl']) ? ' (Windows native CA store)' : ' (configured system CA bundle)'));
        $callback = config("services.$provider.redirect");
        $this->line('Register this exact callback in the provider console: ' . $callback);
        $origin = static fn ($url) => strtolower((string) parse_url($url, PHP_URL_SCHEME)) . '://'
            . strtolower((string) parse_url($url, PHP_URL_HOST)) . ':'
            . (parse_url($url, PHP_URL_PORT) ?: (parse_url($url, PHP_URL_SCHEME) === 'https' ? 443 : 80));
        if ($origin($callback) !== $origin(config('app.url'))) {
            $this->warn('APP_URL and callback origins differ. Use the same scheme, host, and port to preserve the OAuth session.');
        }
    }
    $this->newLine();
    $this->line('Session driver: ' . config('session.driver'));
    $this->line('Session domain: ' . (config('session.domain') ?: '(host-only)'));
    if (config('session.secure') && parse_url(config('app.url'), PHP_URL_SCHEME) !== 'https') {
        $this->warn('Secure session cookies cannot be used on a plain HTTP development URL.');
    }
    if (config('session.driver') === 'database') {
        try {
            $this->line('Sessions table: ' . (\Illuminate\Support\Facades\Schema::hasTable('sessions') ? 'available' : 'missing; run php artisan migrate'));
        } catch (\Throwable $e) {
            $this->error('Database unavailable. Check database configuration and migrations.');
            return 1;
        }
    }
    $this->comment('Also check the OAuth web application type, consent screen audience/test users, and the exact callback in Google Cloud. This command cannot inspect your Cloud project.');
    return 0;
})->purpose('Check OAuth callbacks, credential presence, and session storage without revealing secrets');

\Illuminate\Support\Facades\Artisan::command('accounts:purge {--confirm : Permanently remove eligible expired accounts}', function () {
    if (!$this->option('confirm')) {
        $this->warn('No accounts changed. Permanent cleanup requires the explicit --confirm option.');
        return 1;
    }
    $count = 0;
    \App\Models\User::onlyTrashed()->whereNotNull('deletion_requested_at')->where('deletion_requested_at', '<=', now()->subDays(14))->chunkById(100, function ($users) use (&$count) {
        foreach ($users as $user) {
            \Illuminate\Support\Facades\DB::transaction(fn () => $user->forceDelete());
            $count++;
        }
    });
    $this->info('Expired accounts purged: '.$count);
})->purpose('Permanently remove explicitly deleted accounts after the 14-day restoration period');
if (config('amanlink.account_purge_enabled')) {
    \Illuminate\Support\Facades\Schedule::command('accounts:purge --confirm')->everyMinute()->withoutOverlapping();
}
