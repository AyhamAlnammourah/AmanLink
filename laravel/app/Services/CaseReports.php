<?php

namespace App\Services;

use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Str;

class CaseReports
{
    public static function capture(array $result, int $userId): ?string
    {
        if (($result['scan_type'] ?? '') === 'qr') $result = QrPrivacy::snapshot($result);
        if (in_array($result['scan_type'] ?? '', ['sms', 'message'], true)) $result = MessagePrivacy::snapshot($result);
        if (($result['scan_type'] ?? '') === 'breach') $result = BreachPrivacy::snapshot($result);
        if (($result['scan_type'] ?? '') === 'link') $result = self::withoutRawUrls($result);
        $snapshot = TechnicalResponse::redact(($result['scan_type'] ?? '') === 'email'
            ? EmailScanPrivacy::snapshot($result) : $result);
        if (strlen(json_encode($snapshot, JSON_INVALID_UTF8_SUBSTITUTE)) > 200000) return null;
        return Crypt::encryptString(json_encode(['user_id' => $userId, 'capture_id' => (string) Str::uuid(),
            'expires_at' => now()->addMinutes(30)->timestamp, 'snapshot' => $snapshot], JSON_THROW_ON_ERROR));
    }

    public static function digest(array $snapshot): string
    {
        $canonical = function (array $value) use (&$canonical): array {
            if (!array_is_list($value)) ksort($value);
            foreach ($value as $key => $item) if (is_array($item)) $value[$key] = $canonical($item);
            return $value;
        };
        return hash('sha256', json_encode($canonical($snapshot), JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR));
    }

    public static function compare(array $before, array $after): array
    {
        $labels = fn ($snapshot) => array_values(array_unique(array_column($snapshot['indicators'] ?? [], 'label')));
        $providers = fn ($snapshot) => $snapshot['details']['external_apis_used'] ?? [];
        $beforeIndicators = collect($before['indicators'] ?? [])->keyBy('label');
        $changedIndicators = [];
        foreach ($after['indicators'] ?? [] as $indicator) {
            $label = $indicator['label'] ?? '';
            if ($beforeIndicators->has($label) && self::digest($beforeIndicators->get($label)) !== self::digest($indicator)) $changedIndicators[] = $label;
        }
        return ['before_level' => $before['threat_level'] ?? 'unknown', 'after_level' => $after['threat_level'] ?? 'unknown',
            'rules_changed' => isset($before['analysis']['rules_sha256'], $after['analysis']['rules_sha256'])
                ? $before['analysis']['rules_sha256'] !== $after['analysis']['rules_sha256'] : null,
            'added_indicators' => array_values(array_diff($labels($after), $labels($before))),
            'removed_indicators' => array_values(array_diff($labels($before), $labels($after))),
            'changed_indicators' => array_values(array_unique($changedIndicators)),
            'added_providers' => array_values(array_diff($providers($after), $providers($before))),
            'removed_providers' => array_values(array_diff($providers($before), $providers($after))),
            'evidence_changed' => self::digest(['details' => $before['details'] ?? []]) !== self::digest(['details' => $after['details'] ?? []])];
    }

    private static function withoutRawUrls(array $value): array
    {
        foreach ($value as $key => $item) {
            if (in_array(strtolower((string) $key), ['url', 'original_url'], true)) {
                unset($value[$key]);
            } elseif (is_array($item)) {
                $value[$key] = self::withoutRawUrls($item);
            }
        }
        return $value;
    }
}
