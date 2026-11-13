<?php

namespace Tests\Feature;

use App\Http\Middleware\ScanQuota;
use App\Models\User;
use App\Services\UsageSummary;
use App\Services\DisplayTime;
use Carbon\CarbonImmutable;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Http\Request;
use Illuminate\Support\ViewErrorBag;
use PHPUnit\Framework\Attributes\DataProvider;

class AmmanDailyResetTest extends TestCase
{
    public function createApplication()
    {
        $app = require __DIR__ . '/../../bootstrap/app.php';
        $app->make(Kernel::class)->bootstrap();
        return $app;
    }

    protected function setUp(): void
    {
        parent::setUp();
        $this->assertIsolatedDatabase();
        $this->app->make(Kernel::class)->call('migrate', ['--force' => true]);
        view()->share('errors', new ViewErrorBag);
    }

    public static function localMidnights(): array
    {
        return [
            'current calendar rules' => ['2026-11-12'],
            'historical winter rules' => ['2021-01-15'],
        ];
    }

    #[DataProvider('localMidnights')]
    public function test_daily_allowance_resets_exactly_at_amman_midnight(string $date): void
    {
        $this->assertSame('Asia/Amman', config('amanlink.quota_timezone'));
        $midnight = CarbonImmutable::parse($date . ' 00:00:00', 'Asia/Amman');
        $user = User::create(['name' => 'Quota Boundary', 'email' => 'boundary@example.test']);
        $user->forceFill(['scan_credits' => 3, 'daily_scan_limit' => 1])->save();
        $this->actingAs($user);

        // Exercise the actual quota middleware without manufacturing scan verdicts.
        $submit = function () use ($user) {
            $request = Request::create('/scan/link', 'POST');
            $request->setUserResolver(fn () => $user);
            return app(ScanQuota::class)->handle($request, fn () => response('', 204));
        };

        $this->travelTo($midnight->subSecond()->utc());
        $this->assertSame(204, $submit()->getStatusCode());
        $this->assertSame(429, $submit()->getStatusCode());
        $before = app(UsageSummary::class)->forUser($user->fresh());
        $this->assertSame(1, $before['completed_today']);
        $this->assertSame(0, $before['daily_remaining']);
        $this->assertTrue($before['resets_at']->equalTo($midnight));

        $this->travelTo($midnight->utc());
        $atBoundary = app(UsageSummary::class)->forUser($user->fresh());
        $this->assertSame(0, $atBoundary['completed_today']);
        $this->assertSame(1, $atBoundary['daily_remaining']);
        $this->assertSame(204, $submit()->getStatusCode());
        $this->assertSame(429, $submit()->getStatusCode());
        $after = app(UsageSummary::class)->forUser($user->fresh());
        $this->assertSame(1, $after['completed_today']);
        $this->assertSame(0, $after['daily_remaining']);
        $this->assertTrue($after['resets_at']->equalTo($midnight->addDay()));
        $this->assertSame(1, $user->fresh()->scan_credits);
    }

    public function test_displayed_evidence_dates_convert_from_utc_and_tolerate_legacy_missing_values(): void
    {
        $local = CarbonImmutable::parse('2021-01-15 00:00:00', 'Asia/Amman');
        $this->assertSame($local->toIso8601String(), DisplayTime::iso8601($local->utc()->toIso8601String()));
        foreach ([null, '', [], 'not-a-timestamp'] as $value) {
            $this->assertNull(DisplayTime::iso8601($value));
        }
        $this->assertStringContainsString('عمّان', __('timezone.label', [], 'ar'));
        $this->assertStringContainsString('Amman', __('timezone.label', [], 'en'));
    }
}
