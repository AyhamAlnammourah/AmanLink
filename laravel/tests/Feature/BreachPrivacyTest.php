<?php

namespace Tests\Feature;

use App\Models\ScanCase;
use App\Models\ScanResult;
use App\Models\User;
use App\Services\CaseReports;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\Http;

class BreachPrivacyTest extends TestCase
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
        Http::preventStrayRequests();
        $this->actingAs(User::create(['name' => 'Breach Test', 'email' => 'member@example.test']));
        auth()->user()->forceFill(['experience_level' => 'expert', 'experience_level_chosen_at' => now()])->save();
    }

    private function fixture(): array
    {
        // Synthetic upstream transport data, not a production scanner result.
        return ['scan_type' => 'breach', 'threat_level' => 'potential_threat',
            'summary' => 'Test exposure for private@example.com: PrivateIncident', 'indicators' => [],
            'details' => ['lookup_status' => 'found', 'breach_count' => 1, 'email' => 'private@example.com',
                'breaches' => [['name' => 'PrivateIncident<script>', 'date' => '2024-01-02',
                    'data_classes' => ['PrivateDataClass'], 'IsSpamList' => false]]]];
    }

    public function test_count_only_history_and_attributed_escaped_details(): void
    {
        Http::fake(['*' => Http::response($this->fixture())]);
        $response = $this->post('/scan/breach', ['email' => 'private@example.com', 'consent' => 1])->assertOk()
            ->assertSee('PrivateIncident&lt;script&gt;', false)->assertDontSee('PrivateIncident<script>', false)
            ->assertSee('2024-01-02')->assertSee('PrivateDataClass')->assertSee('Have I Been Pwned')
            ->assertSee('https://haveibeenpwned.com/', false);
        $this->assertStringContainsString('no-store', $response->headers->get('Cache-Control'));
        Http::assertSent(fn ($request) => $request['user_consent'] === true);
        $scan = ScanResult::firstOrFail();
        $metadata = $scan->details;
        if (is_string($metadata)) $metadata = json_decode($metadata, true);
        $this->assertSame(['breach_count' => 1], $metadata);
        $saved = json_encode($scan->toArray());
        foreach (['private@example.com', 'PrivateIncident', 'PrivateDataClass', '2024-01-02'] as $raw) {
            $this->assertStringNotContainsString($raw, $saved);
        }
    }

    public function test_no_consent_remains_inconclusive_with_null_count_and_arabic_rtl(): void
    {
        app()->setLocale('ar');
        Http::fake(['*' => Http::response(['scan_type' => 'breach', 'threat_level' => 'use_caution',
            'summary' => 'Inconclusive', 'summary_ar' => 'الفحص غير حاسم.', 'indicators' => [],
            'details' => ['lookup_status' => 'inconclusive', 'lookup_reason' => 'consent_required', 'breach_count' => null]])]);
        $this->post('/scan/breach', ['email' => 'fixture@example.com'])->assertOk()
            ->assertSee('تلزم موافقة صريحة.')->assertSee('dir="rtl"', false)->assertDontSee('No Clear Warning Signs');
        Http::assertSent(fn ($request) => $request['user_consent'] === false);
        $metadata = ScanResult::firstOrFail()->details;
        if (is_string($metadata)) $metadata = json_decode($metadata, true);
        $this->assertNull($metadata['breach_count']);
    }

    public function test_email_is_not_flashed_to_session_after_validation_failure(): void
    {
        $this->post('/scan/breach', ['email' => 'sensitive-invalid-input'])->assertSessionHasErrors('email')
            ->assertSessionMissing('_old_input.email');
        Http::assertNothingSent();
    }

    public function test_new_and_old_signed_case_captures_only_persist_count(): void
    {
        $result = $this->fixture();
        $capture = json_decode(Crypt::decryptString(CaseReports::capture($result, auth()->id())), true);
        $this->assertSame(['breach_count' => 1], $capture['snapshot']['details']);
        $this->assertStringNotContainsString('PrivateIncident', json_encode($capture));
        // Still-valid older server-signed captures are sanitized again at storage.
        $capture['snapshot'] = $result;
        $this->post('/cases', ['case_payload' => Crypt::encryptString(json_encode($capture)),
            'title' => 'Count metadata', 'consent' => 1])->assertRedirect();
        $saved = ScanCase::firstOrFail()->snapshot;
        $this->assertSame(['breach_count' => 1], $saved['details']);
        foreach (['private@example.com', 'PrivateIncident', 'PrivateDataClass', '2024-01-02'] as $raw) {
            $this->assertStringNotContainsString($raw, json_encode($saved));
        }
    }

    public function test_password_control_starts_disabled_without_raw_password_form_field(): void
    {
        $response = $this->get('/scan/breach')->assertOk()->assertSee('password-exposure.mjs', false)
            ->assertSee('data-password-input', false)->assertSee('disabled required', false)
            ->assertSee('browser hashing')->assertDontSee('name="password"', false)
            ->assertDontSee('name="hash"', false);
        $html = $response->getContent();
        preg_match('/<input type="password"[^>]+>/', $html, $match);
        $this->assertNotEmpty($match);
        $this->assertStringNotContainsString('name=', $match[0]);
        app()->setLocale('ar');
        $this->get('/scan/breach')->assertOk()->assertSee('فحص اختياري لتعرض كلمة المرور')->assertSee('dir="rtl"', false);
    }
}
