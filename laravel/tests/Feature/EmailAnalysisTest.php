<?php

namespace Tests\Feature;

use App\Models\ScanResult;
use App\Models\ScanCase;
use App\Models\User;
use App\Services\CaseReports;
use App\Services\EmailScanPrivacy;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\Http;

class EmailAnalysisTest extends TestCase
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
        $this->actingAs(User::create(['name' => 'Email Test', 'email' => 'member@example.test']));
        auth()->user()->forceFill(['experience_level' => 'expert', 'experience_level_chosen_at' => now()])->save();
    }

    private function emailResult(): array
    {
        // Test transport data only; never used by production scanning.
        return ['scan_type' => 'email', 'threat_level' => 'use_caution',
            'summary' => 'Some checks are inconclusive.', 'summary_ar' => 'بعض الفحوص غير حاسمة.',
            'indicators' => [], 'evidence' => [['signal' => 'reported_authentication', 'basis' => 'reported_by_receiving_server',
                'source' => 'Authentication-Results / RFC 8601', 'explanation' => ['en' => 'Uploaded claim, not trusted.', 'ar' => 'ادعاء مرفوع غير موثّق.']]],
            'details' => ['sender' => ['address' => 'private-sender@example.com'], 'from_address' => 'private-sender@example.com',
                'reply_to' => 'private-reply@example.net', 'message_id' => '<private-id@example.com>',
                'received_chain' => ['private-hop.example.com'], 'links' => [['url' => 'https://example.com/private-secret']],
                'email_metadata' => ['analysis_status' => 'ok', 'authentication_results_count' => 1,
                    'received_count' => 1, 'links_analyzed' => 1, 'links_found' => 1, 'dns_requested' => false,
                    'spf_dns_status' => 'not_requested', 'dmarc_dns_status' => 'not_requested', 'unexpected' => 'private-secret']]];
    }

    private function upload(): UploadedFile
    {
        return UploadedFile::fake()->createWithContent('fixture.eml', file_get_contents(base_path('../engine/tests/fixtures/email_pass.eml')));
    }

    public function test_expert_view_is_collapsed_escaped_and_history_excludes_email_data(): void
    {
        $result = $this->emailResult();
        $result['details']['received_chain'][] = '<script>alert("email")</script>';
        $sentBody = '';
        Http::fake(function ($request) use ($result, &$sentBody) {
            $sentBody = $request->body(); // Inspect during send; upload streams close immediately afterward.
            return Http::response($result);
        });
        $response = $this->post('/scan/email', ['file' => $this->upload()])->assertOk()
            ->assertSee('Expert mode: full header analysis')->assertSee('Reported by the receiving server')
            ->assertSee('data-email-expert', false)->assertDontSee('data-email-expert open', false)
            ->assertDontSee('<script>alert("email")</script>', false)->assertSee('&lt;script&gt;', false);
        $this->assertStringContainsString('no-store', $response->headers->get('Cache-Control'));
        $this->assertMatchesRegularExpression('/name="dns_consent"\r\n(?:[^\r\n]+\r\n)*\r\n0\r\n/', $sentBody);
        $stored = ScanResult::firstOrFail();
        $saved = json_encode($stored->toArray());
        foreach (['private-sender', 'private-reply', 'private-id', 'private-hop', 'private-secret', '<script>'] as $private) {
            $this->assertStringNotContainsString($private, $saved);
        }
        $this->assertStringContainsString('authentication_results_count', $saved);
        $this->get('/profile/scans/' . $stored->id)->assertOk()->assertDontSee('private-sender');
    }

    public function test_dns_consent_forwarded_and_arabic_view_uses_rtl(): void
    {
        app()->setLocale('ar');
        $this->get('/scan/email')->assertOk()->assertSee('تحليل البريد الإلكتروني')->assertSee('dir="rtl"', false)
            ->assertSee('name="dns_consent"', false);
        $sentBody = '';
        Http::fake(function ($request) use (&$sentBody) {
            $sentBody = $request->body();
            return Http::response($this->emailResult());
        });
        $this->post('/scan/email', ['file' => $this->upload(), 'dns_consent' => '1'])->assertOk()
            ->assertSee('وضع الخبير')->assertSee('ادعاء مرفوع غير موثّق.');
        $this->assertMatchesRegularExpression('/name="dns_consent"\r\n(?:[^\r\n]+\r\n)*\r\n1\r\n/', $sentBody);
    }

    public function test_case_capture_and_store_sanitize_email_even_for_old_signed_capture(): void
    {
        $result = $this->emailResult();
        $payload = CaseReports::capture($result, auth()->id());
        $capture = json_decode(Crypt::decryptString($payload), true);
        $this->assertSame(EmailScanPrivacy::snapshot($result), $capture['snapshot']);
        // Simulate an older still-valid server-signed capture containing headers.
        $capture['snapshot'] = $result;
        $capture['snapshot']['summary'] = 'private-sender@example.com';
        $payload = Crypt::encryptString(json_encode($capture));
        $this->post('/cases', ['case_payload' => $payload, 'title' => 'Email metadata', 'consent' => 1])->assertRedirect();
        $saved = json_encode(ScanCase::firstOrFail()->snapshot);
        foreach (['private-sender', 'private-reply', 'private-id', 'private-hop', 'private-secret'] as $private) {
            $this->assertStringNotContainsString($private, $saved);
        }
        $this->assertStringContainsString('received_count', $saved);
    }
}
