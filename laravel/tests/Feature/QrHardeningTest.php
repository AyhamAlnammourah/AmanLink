<?php

namespace Tests\Feature;

use App\Models\ScanResult;
use App\Models\ScanCase;
use App\Models\User;
use App\Services\CaseReports;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\Http;

class QrHardeningTest extends TestCase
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
        $this->actingAs(User::create(['name' => 'QR Test', 'email' => 'qr@example.test']));
        auth()->user()->forceFill(['experience_level' => 'expert', 'experience_level_chosen_at' => now()])->save();
    }

    private function fixture(string $url): array
    {
        return ['scan_type' => 'qr', 'threat_level' => 'use_caution', 'summary' => 'QR metadata only.', 'indicators' => [],
            'details' => ['qr_type' => 'URL', 'analysis_status' => 'ok', 'total_codes_found' => 1,
                'unique_payload_count' => 1, 'full_url' => $url, 'extracted_data' => $url, 'host' => 'example.org']];
    }

    public function test_complete_url_escaped_no_navigation_and_count_only_storage(): void
    {
        $url = 'https://example.org/path?long=' . str_repeat('x', 350) . '&item=1#end';
        Http::fake(['*' => Http::response($this->fixture($url))]);
        $this->post('/scan/qr/decoded', ['payload' => $url])->assertOk()->assertSee('Complete decoded URL')
            ->assertSee(e($url), false)->assertSee('data-qr-full-url', false)->assertDontSee('href="'.$url.'"', false);
        $stored = ScanResult::firstOrFail();
        $this->assertStringNotContainsString($url, json_encode($stored->toArray()));
        $metadata = $stored->details;
        if (is_string($metadata)) $metadata = json_decode($metadata, true);
        $this->assertSame(1, $metadata['total_codes_found']);
        $this->assertArrayNotHasKey('host', $metadata);
        app()->setLocale('ar');
        $this->get('/scan/qr')->assertOk()->assertSee('فحص رموز QR')->assertSee('dir="rtl"', false);
    }

    public function test_qr_case_scrubs_old_and_new_captures(): void
    {
        $result = $this->fixture('https://example.org/private-qr-destination');
        $result['details']['ssid'] = 'PRIVATE_NETWORK';
        $result['details']['codes'] = [['details' => ['extracted_data' => 'PRIVATE_CONTACT']]];
        $capture = json_decode(Crypt::decryptString(CaseReports::capture($result, auth()->id())), true);
        $this->assertStringNotContainsString('private-qr-destination', json_encode($capture));
        $capture['snapshot'] = $result;
        $this->post('/cases', ['case_payload' => Crypt::encryptString(json_encode($capture)), 'title' => 'QR metadata', 'consent' => 1])->assertRedirect();
        $saved = json_encode(ScanCase::firstOrFail()->snapshot);
        foreach (['private-qr-destination', 'PRIVATE_NETWORK', 'PRIVATE_CONTACT'] as $text) $this->assertStringNotContainsString($text, $saved);
    }

    public function test_multiple_results_and_partial_state_render_without_open_links(): void
    {
        $result = $this->fixture('https://example.org/first');
        $result['details']['codes'] = [$this->fixture('https://example.org/first'), $this->fixture('https://example.net/second')];
        $result['details']['total_codes_found'] = 2;
        $result['details']['qr_type'] = 'MULTIPLE';
        $result['details']['analysis_status'] = 'inconclusive';
        Http::fake(['*' => Http::response($result)]);
        $this->post('/scan/qr/decoded', ['payload' => 'synthetic'])->assertOk()
            ->assertSee('https://example.org/first')->assertSee('https://example.net/second')
            ->assertSee('QR inspection inconclusive or partial');
        $this->assertSame('Multiple QR contents', __('qr.types.MULTIPLE'));
        app()->setLocale('ar');
        $this->assertSame('محتويات QR متعددة', __('qr.types.MULTIPLE'));
    }
}
