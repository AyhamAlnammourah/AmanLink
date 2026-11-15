<?php

namespace App\Services;

use Illuminate\Support\Facades\Log;

class SecurityAudit
{
    private const ALLOWED_METADATA = [
        'status', 'exception_class', 'provider', 'operation', 'scan_type',
        'result_status', 'actor_role', 'target_type', 'enabled', 'key_replaced',
        'count', 'http_status',
    ];

    public function record(string $eventType, string $severity = 'info', array $metadata = [], ?int $actorId = null): void
    {
        if (! preg_match('/^[a-z][a-z0-9_.-]{1,79}$/D', $eventType)) {
            $eventType = 'security.event';
        }
        if (! in_array($severity, ['debug', 'info', 'notice', 'warning', 'error', 'critical'], true)) {
            $severity = 'notice';
        }

        $safeMetadata = [];
        foreach ($metadata as $key => $value) {
            if (! in_array($key, self::ALLOWED_METADATA, true)) {
                continue;
            }
            if (is_bool($value) || is_int($value)) {
                $safeMetadata[$key] = $value;
            } elseif (is_string($value) && strlen($value) <= 120 && preg_match('/^[A-Za-z0-9_.\\\\-]+$/D', $value)) {
                $safeMetadata[$key] = $value;
            }
        }

        $request = request();
        $appKey = (string) config('app.key');
        $ipFingerprint = $appKey !== '' && $request->ip()
            ? hash_hmac('sha256', $request->ip(), $appKey)
            : null;
        $context = [
            'event_type' => $eventType,
            'severity' => $severity,
            'request_id' => $request->attributes->get('request_id'),
            'actor_id' => $actorId,
            'ip_fingerprint' => $ipFingerprint,
            'metadata' => $safeMetadata,
        ];

        Log::channel('security')->log($severity, $eventType, $context);
    }
}
