<?php

namespace Tests\Feature;

use App\Models\ScanResult;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\Http;

class DomainRegistrationTest extends TestCase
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
        $this->actingAs(User::create(['name' => 'Registry Test', 'email' => 'registry@example.test']));
        auth()->user()->forceFill(['experience_level' => 'expert', 'experience_level_chosen_at' => now()])->save();
    }

    public function test_recorded_domain_metadata_renders_and_survives_history_storage(): void
    {
        $fixture = json_decode(file_get_contents(base_path('../engine/tests/fixtures/rdap_recorded.json')), true)['example'];
        $record = $fixture['body'];
        $details = [
            'host' => 'example.com', 'registered_domain' => 'example.com',
            'lookup_status' => 'ok', 'lookup_method' => 'rdap', 'verdict_available' => false,
            'creation_date' => $record['events'][0]['eventDate'],
            'expiration_date' => $record['events'][1]['eventDate'],
            'last_changed' => $record['events'][2]['eventDate'],
            'registrar' => $record['entities'][0]['vcardArray'][1][1][3],
            'name_servers' => array_column($record['nameservers'], 'ldhName'),
            'status' => $record['status'], 'age_days' => null,
            'source' => $fixture['provenance']['url'], 'registration_signals' => [],
        ];
        Http::fake(['*' => Http::response([
            'scan_type' => 'domain', 'threat_level' => 'no_warning',
            'summary' => 'Registration metadata only.', 'indicators' => [], 'details' => $details,
        ])]);
        auth()->user()->forceFill(['experience_level' => 'normal'])->save();
        $this->post('/scan/domain', ['domain' => 'example.com'])->assertOk()
            ->assertSee('data-tone="information"', false)
            ->assertSee('data-registration-record', false)
            ->assertDontSee('Some checks were incomplete')
            ->assertDontSee('data-expert-tools', false)
            ->assertSee('Registration data retrieved')->assertSee('Last changed')
            ->assertSee('RESERVED-Internet Assigned Numbers Authority')
            ->assertSee('ELLIOTT.NS.CLOUDFLARE.COM')->assertDontSee('No Clear Warning Signs')
            ->assertDontSee('result-banner--no_warning');
        $scan = ScanResult::firstOrFail();
        $metadata = $scan->details;
        if (is_string($metadata)) $metadata = json_decode($metadata, true);
        $this->assertSame('ok', $metadata['lookup_status']);
        $this->assertSame($details['expiration_date'], $metadata['expiration_date']);
        $this->get('/profile/scans/' . $scan->id)->assertOk()->assertSee('Registration data retrieved');
    }

    public function test_inconclusive_is_displayed_in_both_languages_without_a_clean_verdict(): void
    {
        Http::fake(['*' => Http::response([
            'scan_type' => 'domain', 'threat_level' => 'use_caution',
            'summary' => 'Registration lookup is inconclusive.', 'summary_ar' => 'استعلام التسجيل غير حاسم.',
            'indicators' => [], 'details' => ['host' => 'example.com', 'lookup_status' => 'inconclusive',
                'lookup_reason' => 'rate_limited', 'retry_after_seconds' => 30, 'verdict_available' => false],
        ])]);
        $this->post('/scan/domain', ['domain' => 'example.com'])->assertOk()
            ->assertSee('Registration lookup inconclusive')->assertSee('The registry is rate limiting requests')
            ->assertSee('30 seconds')->assertDontSee('Some checks were incomplete')
            ->assertDontSee('No Clear Warning Signs')->assertDontSee('Potential Threat Detected');
        app()->setLocale('ar');
        $this->post('/scan/domain', ['domain' => 'example.com'])->assertOk()
            ->assertSee('استعلام التسجيل غير حاسم')->assertSee('dir="rtl"', false)
            ->assertDontSee('No Clear Warning Signs');
    }
}
