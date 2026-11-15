<?php

namespace Tests\Feature;

use App\Models\ServiceCredential;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Laravel\Socialite\Facades\Socialite;
use Laravel\Socialite\Two\GoogleProvider;
use Laravel\Socialite\Two\User as SocialUser;

class AdminAndMessageTest extends TestCase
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
        config(['amanlink.admin_email' => 'admin@example.com']);
        Http::preventStrayRequests();
    }

    private function account(bool $admin = false): User
    {
        $user = User::create(['name' => $admin ? 'Administrator' : 'Member', 'email' => $admin ? 'admin@example.com' : 'member@example.com', 'provider' => 'google', 'provider_id' => $admin ? 'g-admin' : 'g-member']);
        if ($admin) $user->forceFill(['email_verified_at' => now()])->save();
        return $user->refresh();
    }

    private function fakeResult(): array
    {
        return ['scan_type' => 'link', 'threat_level' => 'no_warning', 'summary' => 'Test result.', 'indicators' => [], 'details' => []];
    }

    public function test_only_verified_configured_google_account_can_administer(): void
    {
        $member = $this->account();
        $this->actingAs($member)->get('/admin')->assertForbidden();
        $this->put('/admin/users/' . $member->id, ['scan_credits' => 999, 'daily_scan_limit' => 999])->assertForbidden();
        $admin = $this->account(true);
        $admin->forceFill(['email_verified_at' => null])->save();
        $this->actingAs($admin)->get('/admin')->assertForbidden();
        $admin->forceFill(['email_verified_at' => now(), 'provider' => 'facebook'])->save();
        $this->actingAs($admin)->get('/admin')->assertForbidden();
    }

    public function test_dashboard_displays_counts_and_never_reveals_credentials(): void
    {
        $admin = $this->account(true);
        ServiceCredential::create(['provider' => 'gemini', 'secret' => 'synthetic-secret-123', 'enabled' => true]);
        Http::fake(['*' => Http::response(['status' => 'ok', 'providers' => []])]);
        $this->actingAs($admin)->get('/admin')->assertOk()
            ->assertSeeInOrder(['id="admin-overview"', 'id="admin-review"', 'id="admin-analytics"',
                'id="admin-integrations"', 'id="admin-accounts"', 'id="admin-events"'], false)
            ->assertSee('Service integrations')->assertSee('Key configured')
            ->assertViewHas('providers', fn (array $providers) => $providers['gemini'] === [
                'label' => config('amanlink.providers.gemini.label'), 'enabled' => true, 'state' => 'configured',
            ])
            ->assertDontSee('synthetic-secret-123')->assertHeader('Cache-Control', 'no-store, private');
    }

    public function test_provider_updates_are_encrypted_audited_and_used_on_next_request(): void
    {
        $admin=$this->account(true);$this->verifiedExportSession($admin);
        $this->actingAs($admin)->put('/admin/providers/gemini', ['secret' => 'synthetic-secret-123', 'enabled' => '1'])->assertRedirect();
        $stored = DB::table('service_credentials')->where('provider', 'gemini')->value('secret');
        $this->assertNotSame('synthetic-secret-123', $stored);
        $this->assertSame('synthetic-secret-123', ServiceCredential::first()->secret);
        $this->assertStringNotContainsString('synthetic-secret-123', DB::table('admin_events')->value('metadata'));
        Http::fake(['*' => Http::response($this->fakeResult())]);
        $this->post('/scan/link', ['url' => 'example.com'])->assertOk();
        Http::assertSent(function ($request) {
            $config = json_decode(base64_decode($request->header('X-Provider-Config')[0]), true);
            return ($config['gemini_api_key'] ?? null) === 'synthetic-secret-123';
        });
        $this->put('/admin/providers/gemini', ['secret' => '', 'enabled' => '1'])->assertRedirect();
        $this->assertSame('synthetic-secret-123', ServiceCredential::first()->secret);
    }

    public function test_member_cannot_modify_provider_keys(): void
    {
        $this->actingAs($this->account())->put('/admin/providers/gemini', ['secret' => 'synthetic-secret-123', 'enabled' => '1'])->assertForbidden();
        $this->assertDatabaseCount('service_credentials', 0);
    }

    public function test_blank_provider_key_keeps_environment_fallback_and_validation_never_flashes_secret(): void
    {
        $admin=$this->account(true);$this->verifiedExportSession($admin);
        $this->actingAs($admin)->put('/admin/providers/gemini', ['secret' => '', 'enabled' => '1'])->assertRedirect();
        Http::fake(['*' => Http::response($this->fakeResult())]);
        $this->post('/scan/link', ['url' => 'example.com'])->assertOk();
        Http::assertSent(function ($request) {
            $decoded = json_decode(base64_decode($request->header('X-Provider-Config')[0]));
            return is_object($decoded) && !property_exists($decoded, 'gemini_api_key');
        });
        $this->put('/admin/providers/gemini', ['secret' => 'short', 'enabled' => '1'])->assertSessionHasErrors('secret')->assertSessionMissing('_old_input.secret');
    }

    public function test_success_costs_one_credit_and_daily_limit_is_enforced(): void
    {
        $user = $this->account();
        $user->forceFill(['scan_credits' => 3, 'daily_scan_limit' => 1])->save();
        Http::fake(['*' => Http::response($this->fakeResult())]);
        $this->actingAs($user)->post('/scan/link', ['url' => 'example.com'])->assertOk();
        $this->assertSame(2, $user->fresh()->scan_credits);
        $this->post('/scan/link', ['url' => 'example.com'])->assertStatus(429);
        $this->assertSame(2, $user->fresh()->scan_credits);
        Http::assertSentCount(1);
    }

    public function test_failed_scan_and_validation_error_refund_the_credit(): void
    {
        $user = $this->account();
        Http::fake(['*' => Http::response([], 500)]);
        $this->actingAs($user)->post('/scan/link', ['url' => 'example.com'])->assertStatus(502);
        $this->assertSame(100, $user->fresh()->scan_credits);
        $this->post('/scan/link', ['url' => ''])->assertRedirect();
        $this->assertSame(100, $user->fresh()->scan_credits);
        $this->assertSame(0, DB::table('scan_usages')->where('status', 'completed')->count());
    }

    public function test_suspended_accounts_cannot_scan(): void
    {
        $user = $this->account();
        $user->forceFill(['is_suspended' => true])->save();
        $this->actingAs($user)->post('/scan/link', ['url' => 'example.com'])->assertForbidden();
        Http::assertNothingSent();
    }

    public function test_message_result_is_escaped_and_history_contains_no_raw_text(): void
    {
        $text = '<script>alert(1)</script> Send your OTP';
        $result = ['scan_type' => 'message', 'threat_level' => 'potential_threat', 'summary' => 'Strong warning signals.', 'indicators' => [], 'details' => ['evidence' => [['kind' => 'sensitive_request', 'start' => 26, 'end' => 39]], 'links' => [], 'language' => 'English', 'links_found' => 0, 'links_analyzed' => 0, 'limitations' => ['Identity not verified.']]];
        Http::fake(['*' => Http::response($result)]);
        $member = $this->account();
        $member->forceFill(['experience_level' => 'expert'])->save();
        $this->actingAs($member)->post('/message/analyze', ['text' => $text, 'source' => 'whatsapp'])
            ->assertOk()->assertDontSee('<script>alert(1)</script>', false)->assertSee('&lt;script&gt;', false);
        $this->assertStringNotContainsString('Send your OTP', DB::table('scan_results')->value('details'));
        $this->assertStringNotContainsString('<script>', DB::table('scan_results')->value('details'));
        $this->assertDatabaseCount('scan_results', 1);
    }

    public function test_verified_google_admin_callback_lands_in_dashboard(): void
    {
        $socialUser = (new SocialUser)->setRaw(['email_verified' => true])->map(['id' => 'admin-google', 'email' => 'admin@example.com', 'name' => 'Admin', 'avatar' => null]);
        $provider = $this->createMock(GoogleProvider::class);
        $provider->method('user')->willReturn($socialUser);
        Socialite::swap(new class($provider) { public function __construct(private $provider) {} public function driver($name) { return $this->provider; } });
        $this->get('/auth/google/callback?code=synthetic')->assertRedirect('/admin');
        $this->assertTrue(auth()->user()->isAdmin());
    }

    public function test_qr_extraction_evidence_cannot_be_reused_by_another_account(): void
    {
        $owner = $this->account();
        $evidence = \Illuminate\Support\Facades\Crypt::encryptString(json_encode(['user_id' => $owner->id, 'expires_at' => now()->addMinutes(30)->timestamp, 'urls' => ['https://example.com']]));
        $other = User::create(['name' => 'Other', 'email' => 'other@example.com']);
        $this->actingAs($other)->post('/message/analyze', ['text' => 'Reviewed message.', 'source' => 'other', 'qr_evidence' => $evidence])
            ->assertSessionHasErrors('text');
        $this->assertSame(100, $other->fresh()->scan_credits);
        Http::assertNothingSent();
    }

    public function test_expired_qr_evidence_is_rejected_and_refunded(): void
    {
        $user = $this->account();
        $evidence = \Illuminate\Support\Facades\Crypt::encryptString(json_encode(['user_id' => $user->id, 'expires_at' => now()->subMinute()->timestamp, 'urls' => ['https://example.com']]));
        $this->actingAs($user)->post('/message/analyze', ['text' => 'Reviewed message.', 'source' => 'other', 'qr_evidence' => $evidence])
            ->assertSessionHasErrors('text');
        $this->assertSame(100, $user->fresh()->scan_credits);
        Http::assertNothingSent();
    }
}
