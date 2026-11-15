<?php

namespace Tests\Feature;

use App\Models\ScanResult;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\DB;
use Laravel\Socialite\Facades\Socialite;
use Laravel\Socialite\Two\GoogleProvider;
use Laravel\Socialite\Two\User as SocialUser;

class ProfileTest extends TestCase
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
    }

    private function member(string $email = 'member@example.com'): User
    {
        return User::create(['name' => 'Profile Member', 'email' => $email, 'provider' => 'google', 'provider_id' => $email, 'avatar' => 'https://lh3.googleusercontent.com/a/test-photo'])->refresh();
    }

    private function scan(User $user, string $summary, string $type = 'link', string $level = 'no_warning', ?string $createdAt = null): ScanResult
    {
        $scan = new ScanResult(['user_id' => $user->id, 'scan_type' => $type, 'threat_level' => $level, 'summary' => $summary, 'details' => ['host' => 'example.com']]);
        if ($createdAt) $scan->forceFill(['created_at' => $createdAt]);
        $scan->save();
        return $scan;
    }

    public function test_profile_and_download_require_authentication(): void
    {
        $this->get('/profile')->assertRedirect('/');
        $this->get('/profile/history.csv')->assertRedirect('/');
    }

    public function test_profile_shows_google_photo_and_only_the_signed_in_users_history(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $other = $this->member('other@example.com');
        $this->scan($user, 'OWN HISTORY');
        $this->scan($other, 'OTHER PRIVATE HISTORY');
        $this->actingAs($user)->get('/profile')->assertOk()->assertSee('member@example.com')
            ->assertSee('https://lh3.googleusercontent.com/a/test-photo', false)->assertSee('OWN HISTORY')
            ->assertDontSee('OTHER PRIVATE HISTORY')->assertDontSee('other@example.com')
            ->assertViewHas('totalScans', 1)->assertViewHas('usage', fn ($usage) => $usage['credits'] === 100)
            ->assertHeader('Cache-Control', 'no-store, private');
        $this->get('/history')->assertOk()->assertViewIs('profile.index');
    }

    public function test_history_filters_work_together_and_export_uses_the_same_filters(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $this->scan($user, 'MATCHED', 'link', 'use_caution', '2026-11-08 10:00:00');
        $this->scan($user, 'WRONG TYPE', 'file', 'use_caution', '2026-11-08 10:00:00');
        $this->scan($user, 'WRONG LEVEL', 'link', 'no_warning', '2026-11-08 10:00:00');
        $this->scan($user, 'WRONG DATE', 'link', 'use_caution', '2026-11-06 10:00:00');
        $query = '?type=link&level=use_caution&from=2026-11-08&to=2026-11-08';
        $this->actingAs($user)->get('/profile' . $query)->assertOk()->assertSee('MATCHED')->assertDontSee('WRONG TYPE')->assertDontSee('WRONG LEVEL')->assertDontSee('WRONG DATE');
        $this->verifiedExportSession($user);
        $content = $this->get('/profile/history.csv' . $query)->assertOk()->streamedContent();
        $this->assertStringContainsString(__('experience.summary.use_caution'), $content);
        $this->assertCount(2, array_filter(explode("\n",trim($content))));
        $this->assertStringNotContainsString('WRONG', $content);
    }

    public function test_history_search_matches_literal_summary_and_can_sort_oldest_first(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $first = $this->scan($user, '%_ filtered oldest', 'link', 'no_warning', '2026-11-04 12:00:00');
        $second = $this->scan($user, '%_ filtered newest', 'link', 'no_warning', '2026-11-05 12:00:00');
        $this->scan($user, 'XY filtered wildcard');
        $this->scan($this->member('other@example.com'), '%_ other account');
        $query = '?q=%25_&sort=oldest';
        $this->actingAs($user)->get('/profile'.$query)->assertOk()
            ->assertSeeInOrder(['%_ filtered oldest', '%_ filtered newest'])
            ->assertDontSee('XY filtered wildcard')->assertDontSee('%_ other account');
        $this->verifiedExportSession($user);
        $rows = explode("\n", trim($this->get('/profile/history.csv'.$query)->assertOk()->streamedContent()));
        $this->assertCount(3, $rows);
        $this->assertSame((string) $first->id, str_getcsv($rows[1], ',', '"', '')[0]);
        $this->assertSame((string) $second->id, str_getcsv($rows[2], ',', '"', '')[0]);
    }

    public function test_end_date_without_start_date_is_valid_and_uses_amman_boundary(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $boundary = \Carbon\CarbonImmutable::parse('2026-11-09 00:00:00', 'Asia/Amman');
        $this->scan($user, 'END OF LOCAL DAY', 'link', 'no_warning', $boundary->subSecond()->utc()->toDateTimeString());
        $this->scan($user, 'NEXT LOCAL DAY', 'link', 'no_warning', $boundary->utc()->toDateTimeString());
        $this->actingAs($user)->get('/profile?to=2026-11-08')->assertOk()->assertSee('END OF LOCAL DAY')->assertDontSee('NEXT LOCAL DAY');
    }

    public function test_history_display_filters_and_csv_use_amman_timezone(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $local = \Carbon\CarbonImmutable::parse('2021-01-15 00:00:00', 'Asia/Amman');
        $scan = $this->scan($user, 'AMMAN MIDNIGHT', 'link', 'no_warning', $local->utc()->toDateTimeString());
        $this->scan($user, 'PREVIOUS LOCAL DAY', 'link', 'no_warning', $local->subSecond()->utc()->toDateTimeString());
        $this->actingAs($user)->get('/profile?from=2021-01-15&to=2021-01-15')
            ->assertOk()->assertSee('AMMAN MIDNIGHT')->assertDontSee('PREVIOUS LOCAL DAY')
            ->assertSee($local->format('Y-m-d H:i'));
        $this->get('/profile/scans/' . $scan->id)->assertOk()
            ->assertSee($local->format('Y-m-d H:i'))->assertSee('Asia/Amman');
        $this->verifiedExportSession($user);
        $csv = $this->get('/profile/history.csv?from=2021-01-15&to=2021-01-15')->assertOk()->streamedContent();
        $this->assertStringContainsString('Scanned at (Asia/Amman)', $csv);
        $this->assertStringContainsString($local->format('Y-m-d H:i:s'), $csv);
        $this->assertStringNotContainsString('PREVIOUS LOCAL DAY', $csv);
    }

    public function test_scan_detail_cannot_be_read_by_another_user(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $other = $this->member('other@example.com');
        $own = $this->scan($user, 'OWN DETAIL');
        $private = $this->scan($other, 'PRIVATE DETAIL');
        $this->actingAs($user)->get('/profile/scans/' . $own->id)->assertOk()->assertSee('OWN DETAIL')->assertSee('example.com');
        $this->get('/profile/scans/' . $private->id)->assertNotFound();
    }

    public function test_csv_excludes_other_users_and_raw_metadata_and_neutralizes_formulas(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $scan = $this->scan($user, '=HYPERLINK("https://example.com")');
        $scan->details = ['private_field' => 'NOT FOR EXPORT'];
        $scan->save();
        $this->scan($this->member('other@example.com'), 'NOT MY DATA');
        $this->verifiedExportSession($user);
        $content = $this->actingAs($user)->get('/profile/history.csv')->assertOk()->streamedContent();
        $this->assertStringNotContainsString('HYPERLINK', $content);
        $this->assertStringNotContainsString('NOT FOR EXPORT', $content);
        $this->assertStringNotContainsString('NOT MY DATA', $content);
    }

    public function test_quota_summary_counts_reserved_requests_and_refunds_at_the_local_day_boundary(): void
    {
        $this->travelTo(\Carbon\Carbon::parse('2026-11-08 10:00:00', 'UTC'));
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $user->forceFill(['scan_credits' => 1, 'daily_scan_limit' => 5])->save();
        $start = \Carbon\CarbonImmutable::parse('2026-11-08 00:00:00', 'Asia/Amman');
        foreach ([
            ['completed', $start->subSecond()->utc()->toDateTimeString()],
            ['completed', $start->utc()->toDateTimeString()],
            ['completed', $start->addHours(2)->utc()->toDateTimeString()],
            ['reserved', $start->addHours(3)->utc()->toDateTimeString()],
            ['failed', $start->addHours(4)->utc()->toDateTimeString()],
        ] as [$status, $date]) {
            DB::table('scan_usages')->insert(['user_id' => $user->id, 'status' => $status, 'scan_type' => 'scan/link', 'created_at' => $date, 'updated_at' => $date]);
        }
        $this->actingAs($user)->get('/profile')->assertOk()->assertViewHas('usage', fn ($usage) => $usage['completed_today'] === 2 && $usage['in_progress'] === 1 && $usage['daily_remaining'] === 2 && $usage['available_now'] === 1 && $usage['refunded_today'] === 1);
    }

    public function test_untrusted_or_non_google_avatar_is_not_rendered(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $user->avatar = 'https://googleusercontent.com.attacker.example/photo';
        $user->save();
        $this->actingAs($user)->get('/profile')->assertOk()->assertDontSee('attacker.example');
        $this->post('/profile', ['avatar' => 'https://example.com/upload'])->assertStatus(405);
    }

    public function test_google_login_refreshes_existing_account_picture_and_name(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $social = (new SocialUser)->setRaw(['email_verified' => true])->map(['id' => $user->provider_id, 'email' => $user->email, 'name' => 'Updated Google Name', 'avatar' => 'https://lh3.googleusercontent.com/a/new-photo']);
        $provider = $this->createMock(GoogleProvider::class);
        $provider->method('user')->willReturn($social);
        Socialite::swap(new class($provider) { public function __construct(private $provider) {} public function driver($name) { return $this->provider; } });
        $this->get('/auth/google/callback?code=synthetic')->assertRedirect('/scan');
        $this->assertSame('https://lh3.googleusercontent.com/a/new-photo', $user->fresh()->avatar);
        $this->assertSame('Updated Google Name', $user->fresh()->name);
    }

    public function test_message_lab_history_is_labeled_without_changing_legacy_sms_records(): void
    {
        $user = $this->member();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $lab = $this->scan($user, 'Message lab result', 'sms');
        $lab->details = ['analysis_mode' => 'message_lab'];
        $lab->save();
        $sms = $this->scan($user, 'Traditional SMS result', 'sms');
        $this->assertSame('Message Lab', $lab->scan_type_label);
        $this->assertSame('SMS / Message', $sms->scan_type_label);
        $this->actingAs($user)->get('/profile?type=sms')->assertOk()->assertSee('Message Lab')->assertSee('SMS / Message');
    }
}
