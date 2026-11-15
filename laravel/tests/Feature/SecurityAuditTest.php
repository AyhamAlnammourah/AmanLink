<?php

namespace Tests\Feature;

use App\Services\SecurityAudit;
use Illuminate\Http\Request;
use Tests\TestCase;

class SecurityAuditTest extends TestCase
{
    public function test_structured_audit_is_allowlisted_and_uses_a_pseudonymous_ip_and_request_id(): void
    {
        config(['app.key' => 'audit-test-key']);
        $request = Request::create('/scan/link', 'POST', [], [], [], ['REMOTE_ADDR' => '192.0.2.10']);
        $request->attributes->set('request_id', '11111111-2222-4333-8444-555555555555');
        $this->app->instance('request', $request);

        $logPath = storage_path('framework/testing/security-audit-test.log');
        @unlink($logPath);
        config(['logging.channels.security' => [
            'driver' => 'single', 'path' => $logPath, 'level' => 'debug',
            'formatter' => \Monolog\Formatter\JsonFormatter::class,
        ]]);
        app('log')->forgetChannel('security');

        app(SecurityAudit::class)->record('scan.failed', 'notice', [
            'scan_type' => 'link', 'http_status' => 503,
            'url' => 'https://private.example/?token=RAW_INPUT', 'raw_input' => 'RAW_INPUT',
        ], 7);

        $logged = file_get_contents($logPath);
        $this->assertIsString($logged);
        $entry = json_decode(trim($logged), true, flags: JSON_THROW_ON_ERROR);
        $this->assertSame('scan.failed', $entry['context']['event_type']);
        $this->assertSame('notice', $entry['context']['severity']);
        $this->assertSame('11111111-2222-4333-8444-555555555555', $entry['context']['request_id']);
        $this->assertSame(hash_hmac('sha256', '192.0.2.10', 'audit-test-key'), $entry['context']['ip_fingerprint']);
        $this->assertSame(['scan_type' => 'link', 'http_status' => 503], $entry['context']['metadata']);
        $this->assertStringNotContainsString('RAW_INPUT', $logged);
        $this->assertStringNotContainsString('private.example', $logged);
        @unlink($logPath);
    }

    public function test_request_id_is_returned_and_changes_per_request(): void
    {
        $first = $this->get('/up')->assertOk()->assertHeader('X-Request-ID');
        $second = $this->get('/up')->assertOk()->assertHeader('X-Request-ID');
        $this->assertNotSame($first->headers->get('X-Request-ID'), $second->headers->get('X-Request-ID'));
        $this->assertMatchesRegularExpression('/^[0-9a-f-]{36}$/', $first->headers->get('X-Request-ID'));
    }
}
