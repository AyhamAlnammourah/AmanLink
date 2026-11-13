<?php

namespace Tests\Feature;

use App\Models\{ScanResult, ServiceCredential, User};
use App\Services\Scan\{LinkScan, FileScan, SmsScan, QrScan, DomainScan, EmailScan, BreachScan, MessageScan, ScanFailure, ScanResultData};
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\{DB, Http};
use Tests\TestCase;

class ScanServiceArchitectureTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();
        $this->app->make(Kernel::class)->call('migrate', ['--force' => true]);
        Http::preventStrayRequests();
    }

    private function scanFixture(string $type): array
    {
        return ['scan_type' => $type, 'threat_level' => 'use_caution', 'summary' => 'Synthetic transport fixture only.',
            'indicators' => [], 'details' => ['host' => 'example.org', 'raw_message' => 'PRIVATE_RAW',
                'full_url' => 'https://example.org/PRIVATE_RAW', 'evidence' => [], 'links_analyzed' => 0,
                'total_codes_found' => 1, 'qr_type' => 'URL']];
    }

    public function test_every_scan_service_returns_a_dto_without_http_auth_or_persistence(): void
    {
        Http::fake(fn ($request) => Http::response($this->scanFixture(basename($request->url()))));
        $file = UploadedFile::fake()->createWithContent('harmless.txt', 'Harmless synthetic content.');
        $image = new UploadedFile(base_path('tests/Fixtures/sample-qr.png'), 'qr.png', 'image/png', null, true);
        $email = UploadedFile::fake()->createWithContent('harmless.eml', "From: fixture@example.org\r\n\r\nTest");
        $calls = [
            fn () => app(LinkScan::class)->scan('example.org'),
            fn () => app(FileScan::class)->scan($file),
            fn () => app(SmsScan::class)->scan('Harmless message'),
            fn () => app(QrScan::class)->scan($image),
            fn () => app(QrScan::class)->decoded('https://example.org'),
            fn () => app(DomainScan::class)->scan('example.org'),
            fn () => app(EmailScan::class)->scan($email),
            fn () => app(BreachScan::class)->scan('fixture@example.org'),
            fn () => app(MessageScan::class)->scan('Harmless message', 'sms'),
        ];
        foreach ($calls as $call) {
            $dto = $call();
            $this->assertInstanceOf(ScanResultData::class, $dto);
            $this->assertSame($dto->toArray(), $dto->jsonSerialize());
        }
        $this->assertDatabaseCount('scan_results', 0);
        Http::assertSentCount(9);
        Http::assertSent(fn ($request) => str_ends_with($request->url(), '/scan/breach') && $request['user_consent'] === false);
    }

    public function test_actor_is_explicit_and_metadata_json_is_encoded_once(): void
    {
        $actor = User::create(['name' => 'Service actor', 'email' => 'actor@example.test']);
        $other = User::create(['name' => 'Other', 'email' => 'other@example.test']);
        $this->actingAs($other);
        Http::fake(['*' => Http::response($this->scanFixture('link'))]);
        $dto = app(LinkScan::class)->scan('example.org', false, $actor);
        $capture = json_decode(\Illuminate\Support\Facades\Crypt::decryptString($dto->casePayload), true);
        $this->assertSame($actor->id, $capture['user_id']);
        $scan = ScanResult::firstOrFail();
        $this->assertSame($actor->id, $scan->user_id);
        $this->assertIsArray(json_decode(DB::table('scan_results')->value('details'), true));
        $this->assertSame('example.org', $scan->details['host']);
        $this->assertArrayNotHasKey('raw_message', $scan->details);
        $this->assertSame(1, ScanResult::where('details->host', 'example.org')->count());
    }

    public function test_message_service_keeps_only_bounded_comparison_metadata(): void
    {
        $actor = User::create(['name' => 'Message actor', 'email' => 'message-actor@example.test']);
        $fixture = $this->scanFixture('message');
        $fixture['details']['qr_comparison'] = ['status' => 'same_domain', 'qr_links' => ['https://example.org/PRIVATE_RAW']];
        Http::fake(['*' => Http::response($fixture)]);
        app(MessageScan::class)->scan('PRIVATE_RAW', 'whatsapp', false, $actor);
        $stored = ScanResult::firstOrFail();
        $this->assertSame('same_domain', $stored->details['qr_comparison']);
        $this->assertStringNotContainsString('PRIVATE_RAW', json_encode($stored->toArray()));
    }

    public function test_unavailable_response_throws_safe_bilingual_failure_without_saving(): void
    {
        Http::fake(['*' => Http::response(['detail' => 'PRIVATE_PROVIDER_DETAIL'], 500)]);
        app()->setLocale('ar');
        try {
            app(LinkScan::class)->scan('example.org');
            $this->fail('Expected explicit failure.');
        } catch (ScanFailure $error) {
            $this->assertSame(502, $error->httpStatus);
            $this->assertSame(__('scan_service.engine_failed'), $error->getMessage());
            $this->assertStringNotContainsString('PRIVATE_PROVIDER_DETAIL', $error->getMessage());
        }
        $this->assertDatabaseCount('scan_results', 0);
    }

    public function test_raw_ciphertext_copy_stays_readable_under_unchanged_test_key(): void
    {
        $key = config('app.key');
        $credential = ServiceCredential::create(['provider' => 'gemini', 'secret' => 'synthetic-copy-fixture', 'enabled' => true]);
        $raw = DB::table('service_credentials')->where('id', $credential->id)->first();
        $this->assertNotSame('synthetic-copy-fixture', $raw->secret);
        $copy = (array) $raw;
        unset($copy['id']);
        $copy['provider'] = 'virustotal';
        DB::table('service_credentials')->insert($copy);
        $this->assertSame('synthetic-copy-fixture', ServiceCredential::where('provider', 'virustotal')->firstOrFail()->secret);
        $this->assertSame($key, config('app.key'));
    }

    public function test_schema_migrations_roll_back_and_rebuild_on_either_driver(): void
    {
        $this->assertSame(0, $this->app->make(Kernel::class)->call('migrate:rollback', ['--force' => true]));
        $this->assertFalse(\Illuminate\Support\Facades\Schema::hasTable('users'));
        $this->assertSame(0, $this->app->make(Kernel::class)->call('migrate', ['--force' => true]));
        $this->assertTrue(\Illuminate\Support\Facades\Schema::hasTable('scan_results'));
    }

    public function test_member_purge_removes_related_text_json_alerts_portably(): void
    {
        $member = User::create(['name' => 'Member', 'email' => 'member@example.test']);
        $guardian = User::create(['name' => 'Guardian', 'email' => 'guardian@example.test']);
        foreach ([$member->id, 9999] as $index => $id) {
            DB::table('notifications')->insert(['id' => (string) \Illuminate\Support\Str::uuid(),
                'type' => \App\Notifications\FamilyThreatDetected::class,
                'notifiable_type' => User::class, 'notifiable_id' => $guardian->id,
                'data' => json_encode(['member_id' => $id]), 'created_at' => now(), 'updated_at' => now()]);
        }
        $member->forceDelete();
        $this->assertSame(1, DB::table('notifications')->count());
        $this->assertSame(9999, json_decode(DB::table('notifications')->value('data'), true)['member_id']);
    }
}
