<?php

namespace Tests\Integration;

use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Http\UploadedFile;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\Attributes\Group;

#[Group('live-engine')]
class LiveEngineTest extends TestCase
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
        if (getenv('AMANLINK_LIVE_ENGINE') !== '1') {
            $this->markTestSkipped('Set AMANLINK_LIVE_ENGINE=1 with the local Python engine running.');
        }
        // Live opt-in uses the existing bridge configuration instead of the HTTP fixture credential.
        config(['services.engine_secret' => env('ENGINE_API_SECRET')]);
        $this->assertIsolatedDatabase();
        $this->assertSame(0, $this->app->make(Kernel::class)->call('migrate', ['--force' => true]));
        $this->actingAs(User::create(['name' => 'Live Engine Test', 'email' => 'live-test@example.com']));
    }

    public static function scanTypes(): array
    {
        return array_map(fn ($type) => [$type], ['link', 'file', 'sms', 'qr', 'domain', 'email', 'breach']);
    }

    public function test_local_link_file_and_email_results_report_observed_coverage(): void
    {
        $this->post('/scan/link', ['url' => 'https://example.com'])
            ->assertOk()->assertViewMissing('error')
            ->assertViewHas('result', fn ($result) => $result['details']['host'] === 'example.com'
                && empty($result['details']['external_apis_used']))
            ->assertSee('data-fraud-advice', false);

        $this->post('/scan/file', [
            'file' => new UploadedFile(base_path('tests/Fixtures/message-screenshot.png'), 'sample.png', 'image/png', null, true),
        ])->assertOk()->assertViewMissing('error')->assertSee('Limited static checks completed')
            ->assertSee('External lookup not requested')
            ->assertViewHas('result', fn ($result) => $result['details']['detected_mime'] === 'image/png');

        $this->post('/scan/file', [
            'file' => UploadedFile::fake()->createWithContent('sample.txt', 'Inert text for local inspection.'),
        ])->assertOk()->assertViewMissing('error')->assertSee('No supported file signature matched these bytes')
            ->assertViewHas('result', fn ($result) => !empty($result['details']['sha256']));

        $this->post('/scan/email', [
            'file' => UploadedFile::fake()->createWithContent('sample.eml', "From: sender@example.test\r\nTo: recipient@example.test\r\nSubject: Sample\r\n\r\nSynthetic body."),
        ])->assertOk()->assertViewMissing('error')->assertSee('data-email-authentication-scope', false);
    }

    public function test_camera_payload_image_scrub_and_phone_lookup_use_the_real_engine(): void
    {
        $this->post('/scan/qr/decoded', ['payload' => 'WIFI:T:WPA;S:Demo;P:SYNTHETIC-WIFI-SECRET;;'])
            ->assertOk()->assertViewHas('result', fn ($result) => $result['details']['qr_type'] === 'WIFI')
            ->assertDontSee('SYNTHETIC-WIFI-SECRET');
        $stored = \App\Models\ScanResult::latest('id')->firstOrFail();
        $this->assertStringNotContainsString('SYNTHETIC-WIFI-SECRET', json_encode($stored->details));
        $image = fn () => new UploadedFile(base_path('tests/Fixtures/message-screenshot.png'), 'image.png', 'image/png', null, true);
        $this->post('/privacy/image', ['image' => $image(), 'action' => 'inspect'])->assertOk()->assertSee('What the image carries');
        $download = $this->post('/privacy/image', ['image' => $image(), 'action' => 'scrub'])->assertOk()->assertHeader('Content-Type', 'image/png');
        $this->assertStringStartsWith("\x89PNG\r\n\x1a\n", $download->getContent());
        $this->post('/safety/phone', ['phone' => '+12025550199'])->assertOk()->assertSee('Local lookup result')->assertDontSee('Demonstration fixture');
    }

    public function test_evaluation_lab_uses_real_engine_and_does_not_store_original_messages(): void
    {
        $user = auth()->user();
        $user->forceFill(['provider' => 'google', 'email_verified_at' => now()])->save();
        config(['amanlink.admin_email' => $user->email]);
        $this->post('/admin/evaluation', ['name' => 'Synthetic integration benchmark', 'source' => 'Hand-labeled synthetic demonstration cases', 'consent' => 1,
            'dataset' => new UploadedFile(database_path('fixtures/evaluation-demo.csv'), 'demo.csv', 'text/csv', null, true)])->assertRedirect();
        $run = \App\Models\EvaluationRun::firstOrFail();
        $this->assertSame(10, $run->report['sample_count']);
        $this->assertSame(10, $run->report['origins']['synthetic']);
        $this->assertStringNotContainsString('Send your OTP now', json_encode($run->report));
        $this->get('/admin/evaluation/'.$run->id)->assertOk()->assertSee('Red-only threshold')->assertSee('N/A');
        $this->get('/admin/evaluation/'.$run->id.'/download')->assertOk();
    }

    #[DataProvider('scanTypes')]
    public function test_actual_engine_result_renders_and_is_saved(string $type): void
    {
        $input = match ($type) {
            'link' => ['url' => 'google.com'],
            'sms' => ['message' => 'URGENT: verify your password at http://example.com'],
            'domain' => ['domain' => 'example.com'],
            'breach' => ['email' => 'synthetic-test@example.com'],
            'file' => ['file' => UploadedFile::fake()->createWithContent('sample.txt', 'Synthetic harmless file.')],
            'email' => ['file' => UploadedFile::fake()->createWithContent('sample.eml', "From: sender@example.com\r\nTo: receiver@example.com\r\nSubject: Test\r\nAuthentication-Results: example.com; spf=pass; dkim=pass; dmarc=pass\r\n\r\nSynthetic body.")],
            'qr' => ['image' => new UploadedFile(base_path('tests/Fixtures/sample-qr.png'), 'sample-qr.png', 'image/png', null, true)],
        };
        $response = $this->post('/scan/' . $type, $input)->assertOk()->assertViewMissing('error')
            ->assertViewHas('result', fn ($result) => $result['scan_type'] === $type && is_array($result['indicators']))
            ->assertSee('Run another check');
        if ($type === 'link') {
            $response->assertViewHas('result', fn ($result) => $result['threat_level'] === 'no_warning'
                && $result['details']['url'] === 'https://google.com'
                && $result['details']['scheme_inferred'] === true)
                ->assertSee('HTTPS was assumed for analysis');
        }
        $this->assertDatabaseHas('scan_results', ['scan_type' => $type, 'user_id' => auth()->id()]);
        $this->get('/history')->assertOk();
    }

    public function test_real_screenshot_extraction_to_message_report(): void
    {
        $image = new UploadedFile(base_path('tests/Fixtures/message-screenshot.png'), 'message-screenshot.png', 'image/png', null, true);
        $extracted = $this->post('/message/extract', ['image' => $image], ['Accept' => 'application/json'])->assertOk();
        $text = $extracted->json('text');
        $this->assertStringContainsString('verification code', strtolower($text));
        $this->post('/message/analyze', ['text' => $text, 'source' => 'whatsapp'])->assertOk()
            ->assertViewHas('result', fn ($result) => $result['threat_level'] === 'potential_threat' && count($result['details']['evidence']) > 0)
            ->assertSee('FOLLOW THE EVIDENCE');
        $this->assertDatabaseCount('scan_results', 1);
        $this->assertSame(99, auth()->user()->fresh()->scan_credits);
    }

    public function test_screenshot_qr_destination_is_compared_with_reviewed_text(): void
    {
        $image = new UploadedFile(base_path('tests/Fixtures/message-qr-comparison.png'), 'comparison.png', 'image/png', null, true);
        $extracted = $this->post('/message/extract', ['image' => $image], ['Accept' => 'application/json'])->assertOk();
        $this->assertSame(['https://destination.example.net/pay'], $extracted->json('qr_urls'));
        $this->assertNotEmpty($extracted->json('qr_evidence'));
        $this->post('/message/analyze', ['text' => 'Visit https://visible.example.com', 'source' => 'whatsapp', 'qr_evidence' => $extracted->json('qr_evidence')])
            ->assertOk()->assertSee('TEXT × QR CROSS-CHECK')
            ->assertViewHas('result', fn ($result) => $result['details']['qr_comparison']['status'] === 'different_domains' && $result['threat_level'] === 'use_caution');
        $this->assertDatabaseCount('scan_results', 1);
        $this->assertStringNotContainsString('destination.example.net', \Illuminate\Support\Facades\DB::table('scan_results')->value('details'));
    }
}
