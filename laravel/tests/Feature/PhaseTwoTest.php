<?php

namespace Tests\Feature;

use App\Models\FamilyLink;
use App\Models\ScanResult;
use App\Models\User;
use App\Services\MessageHighlights;
use App\Services\TechnicalResponse;
use App\Services\ThreatIntelligence;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\Http;

class PhaseTwoTest extends TestCase
{
    public function createApplication()
    {
        $app = require __DIR__.'/../../bootstrap/app.php';
        $app->make(Kernel::class)->bootstrap();
        return $app;
    }

    protected function setUp(): void
    {
        parent::setUp();
        $this->assertIsolatedDatabase();
        $this->app->make(Kernel::class)->call('migrate', ['--force' => true]);
        Http::preventStrayRequests();
    }

    private function member(string $email): User
    {
        $user = User::create(['name' => 'Member '.$email, 'email' => $email, 'provider' => 'google', 'provider_id' => $email]);
        $user->forceFill(['email_verified_at' => now()])->save();
        return $user->refresh();
    }

    private function scan(User $user, string $level = 'potential_threat', string $host = 'warning.example'): ScanResult
    {
        return ScanResult::create(['user_id' => $user->id, 'scan_type' => 'link', 'threat_level' => $level,
            'summary' => 'PRIVATE SUMMARY', 'details' => ['host' => $host]]);
    }

    public function test_invitation_requires_two_party_consent_and_alerts_only_after_acceptance(): void
    {
        $parent = $this->member('parent@example.com');
        $parent->forceFill(['experience_level' => 'expert'])->save();
        $guardian = $this->member('guardian@example.com');
        $this->actingAs($parent)->post('/family/invite', ['email' => $guardian->email])->assertSessionHasErrors('consent');
        $this->post('/family/invite', ['email' => 'GUARDIAN@example.com', 'consent' => 1])->assertRedirect();
        $link = FamilyLink::firstOrFail();
        $this->scan($parent);
        $this->assertSame(0, $guardian->notifications()->count());
        $this->actingAs($guardian)->post('/family/'.$link->id.'/accept', ['consent' => 1])->assertRedirect();
        $this->scan($parent, 'no_warning');
        $this->assertSame(0, $guardian->notifications()->count());
        $this->scan($parent);
        $notification = $guardian->notifications()->firstOrFail();
        $this->assertSame('potential_threat', $notification->data['threat_level']);
        $this->assertStringNotContainsString('PRIVATE SUMMARY', json_encode($notification->data));
        $this->assertStringNotContainsString('warning.example', json_encode($notification->data));
        $this->get('/family')->assertOk()->assertSee('Safety alerts')->assertHeader('Cache-Control', 'no-store, private');
        $this->get('/family/alerts')->assertJsonPath('unread', 1)
            ->assertJsonPath('latest.0.id', $notification->id)
            ->assertJsonPath('latest.0.member', $parent->name)
            ->assertJsonPath('latest.0.check', 'Link')
            ->assertJsonPath('latest.0.unread', true)
            ->assertHeader('Cache-Control', 'no-store, private')
            ->assertDontSee('PRIVATE SUMMARY')->assertDontSee('warning.example');
        $this->get('/family/alerts?summary=1')->assertExactJson([
            'unread' => 1, 'has_older' => false,
            'latest' => [['id' => $notification->id, 'unread' => true]],
        ]);
        $this->post('/family/alerts/read')->assertRedirect();
        $this->get('/family/alerts')->assertJsonPath('unread', 0);
        $this->delete('/family/'.$link->id)->assertRedirect();
        $this->scan($parent);
        $this->assertSame(1, $guardian->notifications()->count());
    }

    public function test_family_alerts_are_localized_and_ordered_with_the_inbox_first(): void
    {
        $parent = $this->member('parent@example.com');
        $guardian = $this->member('guardian@example.com');
        FamilyLink::create(['user_id' => $parent->id, 'guardian_id' => $guardian->id,
            'guardian_email' => $guardian->email, 'status' => 'active', 'expires_at' => now()->addDay()]);
        foreach (range(1, 21) as $index) $this->scan($parent);
        $this->actingAs($guardian)->withSession(['web_locale' => 'ar']);
        $this->get('/family')->assertOk()->assertSeeInOrder([
            'id="family-alerts"', 'id="family-invite"', 'id="family-incoming"',
        ], false)->assertSee('data-family-bell', false)->assertSee('التنبيهات الأقدم');
        $page = $this->get('/family/alerts')->assertOk()
            ->assertJsonPath('latest.0.check', 'رابط')->assertJsonPath('unread', 21)
            ->assertJsonPath('has_older', true)->assertJsonCount(20, 'latest');
        $this->assertCount(20, array_unique(array_column($page->json('latest'), 'id')));
        $this->get('/family?page=2')->assertOk()->assertSee('data-family-alert-id', false)
            ->assertDontSee('data-family-template', false);
        $guardian->forceFill(['is_suspended' => true])->save();
        $this->get('/family/alerts')->assertForbidden();
    }

    public function test_wrong_expired_and_unverified_recipients_cannot_accept_or_read_alerts(): void
    {
        $parent = $this->member('parent@example.com');
        $parent->forceFill(['experience_level' => 'expert'])->save();
        $guardian = $this->member('guardian@example.com');
        $other = $this->member('other@example.com');
        $link = FamilyLink::create(['user_id' => $parent->id, 'guardian_email' => $guardian->email, 'expires_at' => now()->subDay()]);
        $this->actingAs($other)->post('/family/'.$link->id.'/accept', ['consent' => 1])->assertNotFound();
        $this->delete('/family/'.$link->id)->assertNotFound();
        $this->actingAs($guardian)->post('/family/'.$link->id.'/accept', ['consent' => 1])->assertStatus(409);
        $guardian->forceFill(['email_verified_at' => null])->save();
        $this->post('/family/'.$link->id.'/accept', ['consent' => 1])->assertForbidden();
        $this->get('/family/alerts')->assertForbidden();
        $this->actingAs($other)->get('/family/alerts')->assertJsonPath('unread', 0);
    }

    public function test_invite_can_precede_google_registration_and_self_invites_are_rejected(): void
    {
        $parent = $this->member('parent@example.com');
        $this->actingAs($parent)->post('/family/invite', ['email' => $parent->email, 'consent' => 1])->assertSessionHasErrors('email');
        $this->post('/family/invite', ['email' => 'future@example.com', 'consent' => 1])->assertRedirect();
        $link = FamilyLink::firstOrFail();
        $guardian = $this->member('future@example.com');
        $this->actingAs($guardian)->get('/family')->assertOk()->assertSee($parent->email);
        $this->post('/family/'.$link->id.'/accept', ['consent' => 1])->assertRedirect();
        $this->assertSame($guardian->id, $link->refresh()->guardian_id);
    }

    public function test_real_scan_bridge_creates_guardian_alert_and_renders_safe_evidence(): void
    {
        $parent = $this->member('parent@example.com');
        $parent->forceFill(['experience_level' => 'expert'])->save();
        $guardian = $this->member('guardian@example.com');
        FamilyLink::create(['user_id' => $parent->id, 'guardian_id' => $guardian->id, 'guardian_email' => $guardian->email, 'status' => 'active', 'expires_at' => now()->addDay()]);
        Http::fake(['*' => Http::response(['scan_type' => 'sms', 'threat_level' => 'potential_threat', 'summary' => 'Warning',
            'indicators' => [], 'details' => ['flagged_keywords' => ['OTP'], 'api_key' => 'NEVER-RENDER-THIS']])]);
        $this->actingAs($parent)->post('/scan/sms', ['message' => 'Send OTP <script>alert(1)</script>'])->assertOk()
            ->assertSee('<mark>OTP</mark>', false)->assertDontSee('<script>alert(1)</script>', false)
            ->assertSee('Recommended next step')->assertSee('Developer / Technical View')
            ->assertDontSee('NEVER-RENDER-THIS')->assertHeader('Cache-Control', 'no-store, private');
        $this->assertSame(1, $guardian->notifications()->count());
    }

    public function test_technical_redaction_and_unicode_keyword_matching(): void
    {
        $clean = TechnicalResponse::redact(['nested' => ['api_key' => 'hidden', 'host' => 'example.com'], 'prompt' => 'private']);
        $this->assertSame('[redacted]', $clean['nested']['api_key']);
        $this->assertSame('example.com', $clean['nested']['host']);
        $parts = MessageHighlights::fragments('أرسل رمز التحقق ثم OTP', ['رمز التحقق', 'OTP', '<img>']);
        $this->assertSame(['رمز التحقق', 'OTP'], array_values(array_column(array_filter($parts, fn ($item) => $item['marked']), 'text')));
    }

    public function test_duplicate_invites_and_alert_ownership_and_member_revocation(): void
    {
        $parent = $this->member('parent@example.com');
        $parent->forceFill(['experience_level' => 'expert'])->save();
        $guardian = $this->member('guardian@example.com');
        $other = $this->member('other@example.com');
        $this->actingAs($parent)->post('/family/invite', ['email' => $guardian->email, 'consent' => 1]);
        $this->post('/family/invite', ['email' => $guardian->email, 'consent' => 1]);
        $this->assertSame(1, FamilyLink::count());
        $link = FamilyLink::firstOrFail();
        $this->actingAs($guardian)->post('/family/'.$link->id.'/accept', ['consent' => 1])->assertRedirect();
        $this->scan($parent);
        $this->actingAs($other)->get('/family/alerts')->assertJsonPath('unread', 0);
        $this->post('/family/alerts/read');
        $this->assertSame(1, $guardian->unreadNotifications()->count());
        $this->actingAs($parent)->delete('/family/'.$link->id)->assertRedirect();
        $this->scan($parent);
        $this->assertSame(1, $guardian->notifications()->count());
    }

    public function test_suspended_guardian_receives_no_new_alerts(): void
    {
        $parent = $this->member('parent@example.com');
        $parent->forceFill(['experience_level' => 'expert'])->save();
        $guardian = $this->member('guardian@example.com');
        FamilyLink::create(['user_id' => $parent->id, 'guardian_id' => $guardian->id, 'guardian_email' => $guardian->email, 'status' => 'active', 'expires_at' => now()->addDay()]);
        $guardian->forceFill(['is_suspended' => true])->save();
        $this->scan($parent);
        $this->assertSame(0, $guardian->notifications()->count());
    }

    public function test_intelligence_counts_real_data_and_requires_admin(): void
    {
        $user = $this->member('member@example.com');
        $this->scan($user); $this->scan($user); $this->scan($user, 'no_warning');
        $this->scan($user, 'potential_threat', '<script>invalid</script>');
        $old = $this->scan($user, 'potential_threat', 'old.example');
        $old->forceFill(['created_at' => now()->subDays(31)])->save();
        $stats = app(ThreatIntelligence::class)->summary();
        $this->assertSame(3, $stats['levels']['potential_threat']);
        $this->assertSame(['warning.example' => 2], $stats['domains']);
        $this->assertSame(4, array_sum($stats['daily']));
        $this->assertCount(30, $stats['daily']);
        $this->actingAs($user)->get('/admin/intelligence')->assertForbidden();
        config(['amanlink.admin_email' => $user->email]);
        $this->get('/admin/intelligence')->assertOk()->assertJsonPath('levels.potential_threat', 3)->assertHeader('Cache-Control', 'no-store, private');
    }
}
