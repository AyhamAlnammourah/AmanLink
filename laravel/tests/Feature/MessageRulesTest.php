<?php

namespace Tests\Feature;

use App\Models\User;
use App\Models\ScanCase;
use App\Models\ScanResult;
use App\Models\EvaluationRun;
use App\Services\CaseReports;
use App\Services\MessageHighlights;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\Http;

class MessageRulesTest extends TestCase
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
        $user = User::create(['name' => 'Message Test', 'email' => 'message@example.test', 'provider' => 'google', 'provider_id' => 'test-message']);
        $user->forceFill(['email_verified_at' => now(), 'experience_level' => 'expert'])->save();
        $this->actingAs($user);
    }

    public function test_highlights_union_stage_ordered_and_overlapping_codepoint_spans(): void
    {
        $text = '👋 بَنك عاجل ابعــتلي الرمز';
        $evidence = [
            ['start' => 11, 'end' => mb_strlen($text), 'quote' => mb_substr($text, 11)],
            ['start' => 2, 'end' => 6, 'quote' => mb_substr($text, 2, 4)],
            ['start' => 7, 'end' => 12, 'quote' => mb_substr($text, 7, 5)],
            ['start' => -1, 'end' => -1], ['start' => 1000, 'end' => 1001],
        ];
        $parts = MessageHighlights::fromEvidence($text, $evidence);
        $this->assertSame($text, implode('', array_column($parts, 'text')));
        $this->assertCount(2, array_filter($parts, fn ($part) => $part['marked']));
    }

    public function test_message_case_never_keeps_raw_text_phone_quote_or_destination(): void
    {
        $result = ['scan_type' => 'message', 'threat_level' => 'use_caution', 'summary' => 'private raw text',
            'details' => ['evidence' => [['quote' => 'private quote']], 'phones' => [['phone' => '+12025550123']],
                'links' => [['url' => 'https://example.org/private']], 'links_analyzed' => 1],
            'indicators' => [['detail' => 'private raw text']]];
        $capture = json_decode(Crypt::decryptString(CaseReports::capture($result, auth()->id())), true);
        $this->assertStringNotContainsString('private quote', json_encode($capture));
        $capture['snapshot'] = $result; // Older still-valid capture: scrub again at storage.
        $this->post('/cases', ['case_payload' => Crypt::encryptString(json_encode($capture)), 'title' => 'Metadata', 'consent' => 1])->assertRedirect();
        $saved = json_encode(ScanCase::firstOrFail()->snapshot);
        foreach (['private raw text', 'private quote', '+12025550123', 'example.org/private'] as $value) $this->assertStringNotContainsString($value, $saved);
        $this->assertStringContainsString('evidence_count', $saved);
    }

    public function test_message_consent_forwarding_original_highlights_and_metadata_only_history(): void
    {
        app()->setLocale('ar');
        $text = '👋 ابعــتلي الرمز هسا';
        Http::fake(['*' => Http::response(['scan_type' => 'message', 'threat_level' => 'potential_threat',
            'summary' => 'Guidance only', 'summary_ar' => 'إرشاد فقط؛ لا نتحقق من هوية المرسل.', 'indicators' => [],
            'details' => ['evidence' => [['kind' => 'pressure', 'stage' => 'pressure', 'label' => 'Pressure', 'label_ar' => 'الضغط',
                'start' => mb_strlen($text)-3, 'end' => mb_strlen($text), 'quote' => 'هسا',
                'explanation' => ['en' => 'Pressure wording.', 'ar' => 'صياغة ضغط.']]],
                'links' => [], 'links_analyzed' => 0, 'qr_comparison' => ['status' => 'not_present'], 'gemini' => ['status' => 'not_requested']]])]);
        $this->post('/message/analyze', ['text' => $text, 'source' => 'sms', 'consent' => 1])->assertOk()
            ->assertSee('تسلسل الأدلة')->assertSee('<mark>هسا</mark>', false)->assertSee('dir="rtl"', false);
        Http::assertSent(fn ($request) => $request['user_consent'] === true);
        $this->assertStringNotContainsString('ابعــتلي', json_encode(ScanResult::firstOrFail()->toArray(), JSON_UNESCAPED_UNICODE));
    }

    public function test_bundled_evaluation_controls_require_admin_and_store_report_only(): void
    {
        $this->get('/admin/evaluation/messages.csv')->assertForbidden();
        $this->post('/admin/evaluation/messages-benchmark', ['consent' => 1])->assertForbidden();
        config(['amanlink.admin_email' => auth()->user()->email]);
        $this->get('/admin/evaluation')->assertOk()->assertSee('120-message');
        $this->get('/admin/evaluation/messages.csv')->assertOk();
        $this->post('/admin/evaluation/messages-benchmark')->assertSessionHasErrors('consent');
        $report = ['format' => 'amanlink-evaluation-v1', 'sample_count' => 120, 'variants' => []];
        Http::fake(['*' => Http::response($report)]);
        $this->post('/admin/evaluation/messages-benchmark', ['consent' => 1])->assertRedirect();
        $this->assertSame(120, EvaluationRun::firstOrFail()->report['sample_count']);
        Http::assertSent(fn ($request) => str_ends_with($request->url(), '/internal/evaluate/messages-benchmark'));
    }
}
