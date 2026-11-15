<?php

namespace Tests\Feature;

use App\Models\ScanCase;
use App\Services\CaseReports;
use App\Services\EngineClient;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;

class ReportsAndEvaluationTest extends TestCase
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
    private function member(string $email = 'member@example.com')
    {
        $user = \App\Models\User::create(['name' => 'Member', 'email' => $email, 'provider' => 'google', 'provider_id' => $email]);
        $user->forceFill(['email_verified_at' => now(), 'experience_level' => 'expert'])->save();
        return $user;
    }
    private function snapshot(): array
    {
        return ['scan_type' => 'sms', 'threat_level' => 'potential_threat', 'summary' => 'Private case summary',
            'indicators' => [['label' => 'Secret request', 'severity' => 'potential_threat', 'detail' => 'Observed OTP request']],
            'details' => ['evidence' => [['quote' => 'PRIVATE EVIDENCE']], 'external_apis_used' => [], 'api_key' => 'SYNTHETIC-SECRET'],
            'analysis' => ['rules_sha256' => str_repeat('a', 64), 'analyzed_at' => '2026-11-08T10:00:00Z']];
    }
    private function saveCase($user, ?array $snapshot = null): ScanCase
    {
        $payload = CaseReports::capture($snapshot ?? $this->snapshot(), $user->id);
        $this->actingAs($user)->post('/cases', ['case_payload' => $payload, 'title' => 'My private case', 'consent' => 1])->assertRedirect();
        return ScanCase::latest('id')->firstOrFail();
    }

    public function test_cases_require_explicit_consent_encrypt_evidence_and_do_not_spend_credits(): void
    {
        $user = $this->member();
        $payload = CaseReports::capture($this->snapshot(), $user->id);
        $this->actingAs($user)->post('/cases', ['case_payload' => $payload, 'title' => 'Case'])->assertSessionHasErrors('consent');
        $this->assertSame(0, ScanCase::count());
        $this->post('/cases', ['case_payload' => $payload, 'title' => 'Case', 'consent' => 1])->assertRedirect();
        $case = ScanCase::firstOrFail();
        $this->assertStringNotContainsString('PRIVATE EVIDENCE', DB::table('scan_cases')->value('snapshot'));
        $this->assertArrayNotHasKey('api_key', $case->snapshot['details']);
        $this->assertSame(CaseReports::digest($case->snapshot), $case->snapshot_sha256);
        $this->assertSame(100, $user->refresh()->scan_credits);
        $this->get('/cases/'.$case->id)->assertOk()->assertDontSee('PRIVATE EVIDENCE')->assertSee('Print / Save PDF')->assertDontSee('SYNTHETIC-SECRET')->assertHeader('Cache-Control', 'no-store, private');
        $this->verifiedExportSession($user);
        $report = json_decode($this->get('/cases/'.$case->id.'/download')->assertOk()->streamedContent(), true);
        $this->assertSame('amanlink-case-v1', $report['format']);
        $this->post('/cases', ['case_payload' => $payload, 'title' => 'Double click', 'consent' => 1])->assertRedirect();
        $this->assertSame(1, ScanCase::count());
    }

    public function test_link_case_snapshots_and_exports_store_metadata_without_raw_urls(): void
    {
        $user = $this->member();
        $rawUrl = 'https://login.example.test/account?session=private-marker-7fd123';
        $result = [
            'scan_type' => 'link',
            'threat_level' => 'use_caution',
            'summary' => 'Review the destination before continuing.',
            'indicators' => [[
                'signal' => 'shortener',
                'label' => 'Shortened URL',
                'detail' => 'The submitted link uses a shortener.',
                'severity' => 'use_caution',
                'source' => 'Local lexical rule',
                'observed' => ['service' => 'short.example'],
            ]],
            'details' => [
                'url' => $rawUrl,
                'original_url' => $rawUrl,
                'host' => 'login.example.test',
                'nested' => ['original_url' => $rawUrl],
            ],
        ];

        $payload = CaseReports::capture($result, $user->id);
        $capture = json_decode(Crypt::decryptString($payload), true, 64, JSON_THROW_ON_ERROR);
        $snapshotJson = json_encode($capture['snapshot'], JSON_THROW_ON_ERROR);
        $this->assertStringNotContainsString($rawUrl, $snapshotJson);
        $this->assertArrayNotHasKey('url', $capture['snapshot']['details']);
        $this->assertArrayNotHasKey('original_url', $capture['snapshot']['details']);
        $this->assertArrayNotHasKey('original_url', $capture['snapshot']['details']['nested']);

        $this->actingAs($user)->post('/cases', [
            'case_payload' => $payload,
            'title' => 'Metadata only link case',
            'consent' => 1,
        ])->assertRedirect();

        $case = ScanCase::firstOrFail();
        $this->assertStringNotContainsString($rawUrl, json_encode($case->snapshot, JSON_THROW_ON_ERROR));
        $this->assertStringNotContainsString($rawUrl, DB::table('scan_cases')->value('snapshot'));
        $this->verifiedExportSession($user);
        $report = $this->get('/cases/'.$case->id.'/download')->assertOk()->streamedContent();
        $this->assertStringNotContainsString($rawUrl, $report);
        $this->assertStringNotContainsString('private-marker-7fd123', $report);
    }

    public function test_other_users_cannot_access_replay_compare_download_or_delete_cases(): void
    {
        $user = $this->member();
        $case = $this->saveCase($user);
        $other = $this->member('other@example.com');
        $this->actingAs($other)->get('/cases/'.$case->id)->assertNotFound();
        $this->verifiedExportSession($other);
        $this->get('/cases/'.$case->id.'/download')->assertNotFound();
        $this->delete('/cases/'.$case->id, ['confirm' => 1])->assertNotFound();
        $this->get('/cases')->assertOk()->assertDontSee('My private case');
        $this->post('/cases', ['case_payload' => CaseReports::capture($this->snapshot(), $user->id), 'title' => 'Replay', 'consent' => 1])->assertSessionHasErrors('title');
        $own = $this->saveCase($other);
        $this->get('/cases/'.$own->id.'?compare='.$case->id)->assertNotFound();
    }

    public function test_expired_tampered_captures_and_unconfirmed_deletion_are_rejected(): void
    {
        $user = $this->member();
        $payload = CaseReports::capture($this->snapshot(), $user->id);
        $decoded = json_decode(Crypt::decryptString($payload), true);
        $decoded['expires_at'] = now()->subMinute()->timestamp;
        $this->actingAs($user)->post('/cases', ['case_payload' => Crypt::encryptString(json_encode($decoded)), 'title' => 'Expired', 'consent' => 1])->assertSessionHasErrors('title');
        $this->post('/cases', ['case_payload' => $payload.'tamper', 'title' => 'Tamper', 'consent' => 1])->assertSessionHasErrors('title');
        $case = $this->saveCase($user);
        $this->delete('/cases/'.$case->id)->assertSessionHasErrors('confirm');
        $this->delete('/cases/'.$case->id, ['confirm' => 1])->assertRedirect('/cases');
        $this->assertSame(0, ScanCase::count());
    }

    public function test_comparison_reports_versions_findings_and_provider_changes(): void
    {
        $before = $this->snapshot();
        $after = $before;
        $after['analysis']['rules_sha256'] = str_repeat('b', 64);
        $after['threat_level'] = 'use_caution';
        $after['indicators'] = [['label' => 'Changed finding']];
        $after['details']['external_apis_used'] = ['gemini'];
        $changes = CaseReports::compare($before, $after);
        $this->assertTrue($changes['rules_changed']);
        $this->assertSame(['Changed finding'], $changes['added_indicators']);
        $this->assertSame(['Secret request'], $changes['removed_indicators']);
        $this->assertSame(['gemini'], $changes['added_providers']);
        $changedDetail = $before;
        $changedDetail['indicators'][0]['severity'] = 'use_caution';
        $this->assertSame(['Secret request'], CaseReports::compare($before, $changedDetail)['changed_indicators']);
        $user = $this->member();
        $first = $this->saveCase($user, $before);
        $second = $this->saveCase($user, $after);
        $this->get('/cases/'.$second->id.'?compare='.$first->id)->assertOk()->assertSee('Compare saved findings')->assertDontSee('Changed finding');
    }

    public function test_evaluation_is_admin_only_and_invalid_csv_is_rejected_locally(): void
    {
        $user = $this->member();
        $this->actingAs($user)->get('/admin/evaluation')->assertForbidden();
        $this->get('/admin/evaluation/template')->assertForbidden();
        $this->post('/admin/evaluation')->assertForbidden();
        config(['amanlink.admin_email' => $user->email]);
        $this->get('/admin/evaluation')->assertOk()->assertSee('Run a labeled benchmark');
        $this->get('/admin/evaluation/template')->assertOk();
        $this->post('/admin/evaluation', ['name' => 'Test', 'source' => 'Manual labels', 'consent' => 1,
            'dataset' => UploadedFile::fake()->createWithContent('bad.csv', "wrong,columns\n1,test")])->assertSessionHasErrors('dataset');
        $this->post('/admin/evaluation', ['name' => 'Test', 'source' => 'Manual labels', 'consent' => 1,
            'dataset' => UploadedFile::fake()->createWithContent('bad.csv', "id,text,label,origin\n1,private text,spam,real\n2,other text,benign,real")])->assertSessionHasErrors('dataset');
        Http::assertNothingSent();
    }
}
