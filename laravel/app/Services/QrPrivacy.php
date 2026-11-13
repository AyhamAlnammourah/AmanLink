<?php

namespace App\Services;

class QrPrivacy
{
    public static function metadata(array $details): array
    {
        $safe = [];
        foreach (['total_codes_found', 'unique_payload_count', 'detected_regions'] as $key) {
            if (is_int($details[$key] ?? null) && $details[$key] >= 0) $safe[$key] = $details[$key];
        }
        if (in_array($details['qr_type'] ?? '', ['URL', 'WIFI', 'VCARD', 'SMS', 'TEL', 'PAYMENT', 'AUTHENTICATOR', 'TEXT', 'DANGEROUS_URI', 'UNKNOWN', 'MULTIPLE'], true)) $safe['qr_type'] = $details['qr_type'];
        if (in_array($details['analysis_status'] ?? '', ['ok', 'inconclusive'], true)) $safe['analysis_status'] = $details['analysis_status'];
        return $safe;
    }

    public static function snapshot(array $result): array
    {
        $level = in_array($result['threat_level'] ?? '', ['no_warning', 'use_caution', 'potential_threat'], true) ? $result['threat_level'] : 'use_caution';
        return ['scan_type' => 'qr', 'threat_level' => $level, 'summary' => __('qr.saved'),
            'indicators' => [], 'details' => self::metadata($result['details'] ?? [])];
    }
}
