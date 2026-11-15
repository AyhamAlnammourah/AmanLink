<?php

namespace Tests\Feature;

use App\Models\ScanResult;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;

class FileInspectionTest extends TestCase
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
        $this->actingAs(User::create(['name' => 'File Test', 'email' => 'file@example.test']));
        auth()->user()->forceFill(['experience_level' => 'expert', 'experience_level_chosen_at' => now()])->save();
    }

    public function test_streamed_bridge_inconclusive_vt_status_and_metadata_only_storage(): void
    {
        $body = 'Inert upload fixture, never executable.';
        $sent = null;
        Http::fake(function ($request) use (&$sent) {
            $sent = $request->body(); // Read only during the synthetic send, before closure.
            return Http::response(['scan_type' => 'file', 'threat_level' => 'use_caution',
                'summary' => 'The reputation lookup is inconclusive.', 'indicators' => [],
                'details' => ['inspection_status' => 'inconclusive', 'sha256' => hash('sha256', 'Inert upload fixture, never executable.'),
                    'file_size_bytes' => 38, 'file_extension' => '.bin', 'detected_mime' => 'application/octet-stream',
                    'reputation' => ['status' => 'not_found', 'reason' => 'not_found'],
                    'archive' => ['status' => 'inconclusive', 'encrypted' => true]]]);
        });
        $response = $this->post('/scan/file', ['file' => UploadedFile::fake()->createWithContent('fixture.bin', $body)])->assertOk()
            ->assertSee('File inspection inconclusive')->assertSee('No VirusTotal report exists')
            ->assertDontSee('No Clear Warning Signs')->assertDontSee('VirusTotal: Clean');
        $this->assertStringContainsString($body, $sent);
        $this->assertStringContainsString('no-store', $response->headers->get('Cache-Control'));
        $this->assertStringNotContainsString($body, json_encode(ScanResult::firstOrFail()->toArray()));
        $this->assertStringContainsString('sha256', json_encode(ScanResult::firstOrFail()->details));
    }

    public function test_arabic_file_form_and_inconclusive_view_are_rtl(): void
    {
        app()->setLocale('ar');
        $this->get('/scan/file')->assertOk()->assertSee('الفحص الساكن للملفات')->assertSee('dir="rtl"', false)
            ->assertSee('name="consent"', false)->assertSee('16777216');
        Http::fake(['*' => Http::response(['scan_type' => 'file', 'threat_level' => 'use_caution',
            'summary' => 'Incomplete', 'summary_ar' => 'الفحص غير مكتمل.', 'indicators' => [],
            'details' => ['inspection_status' => 'inconclusive', 'reputation' => ['status' => 'inconclusive', 'reason' => 'rate_limited', 'retry_after_seconds' => 30]]])]);
        $this->post('/scan/file', ['file' => UploadedFile::fake()->createWithContent('fixture.txt', 'Inert test')])->assertOk()
            ->assertSee('فحص الملف غير حاسم')->assertSee('بلغت طلبات VirusTotal الحد المسموح.')->assertSee('30');
    }

    public function test_normal_view_distinguishes_local_inspection_from_unavailable_reputation(): void
    {
        auth()->user()->forceFill(['experience_level' => 'normal'])->save();
        Http::fake(['*' => Http::response(['scan_type' => 'file', 'threat_level' => 'use_caution',
            'summary' => 'Provider unavailable.', 'indicators' => [],
            'details' => ['inspection_status' => 'inconclusive', 'local_inspection_status' => 'ok',
                'detected_mime' => 'image/png', 'file_size_bytes' => 68, 'sha256' => str_repeat('a', 64),
                'reputation' => ['status' => 'inconclusive', 'reason' => 'not_configured']]])]);

        $this->post('/scan/file', ['file' => UploadedFile::fake()->createWithContent('fixture.png', 'Inert test')])
            ->assertOk()->assertSee('Local checks completed. Reputation is unavailable')
            ->assertSee('Limited static checks completed')->assertSee('image/png')
            ->assertSee('VirusTotal is not configured or enabled')
            ->assertSee('What should I do now?')->assertSee('data-speech-toggle', false)
            ->assertDontSee('data-fraud-advice open', false)
            ->assertDontSee('Technical tools are available on the website only');
    }

    public function test_upload_limit_rejected_before_engine_request(): void
    {
        $this->post('/scan/file', ['file' => UploadedFile::fake()->create('large.bin', 16385)])
            ->assertSessionHasErrors('file');
        Http::assertNothingSent();
    }
}
