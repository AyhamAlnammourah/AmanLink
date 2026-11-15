<?php

namespace App\Services;

class EmailScanPrivacy
{
    public static function metadata(array $details): array
    {
        $input = $details['email_metadata'] ?? [];
        $safe = [];
        foreach (['authentication_results_count', 'received_count', 'links_analyzed', 'links_found'] as $key) {
            if (is_int($input[$key] ?? null) && $input[$key] >= 0) $safe[$key] = $input[$key];
        }
        if (is_bool($input['dns_requested'] ?? null)) $safe['dns_requested'] = $input['dns_requested'];
        foreach (['analysis_status', 'spf_dns_status', 'dmarc_dns_status'] as $key) {
            if (in_array($input[$key] ?? null, ['ok', 'inconclusive', 'present', 'absent', 'unavailable', 'invalid', 'not_requested'], true)) {
                $safe[$key] = $input[$key];
            }
        }
        $assessment = $details['authentication_assessment'] ?? [];
        $headerStatus = $assessment['header_claims']['status'] ?? null;
        if (!in_array($headerStatus, ['present_untrusted', 'absent', 'not_assessed'], true)) {
            $headerStatus = ($safe['authentication_results_count'] ?? 0) > 0 ? 'present_untrusted'
                : (in_array($safe['analysis_status'] ?? null, ['ok', 'inconclusive'], true) ? 'absent' : 'not_assessed');
        }
        $safe['header_claims_status'] = $headerStatus;
        $safe['cryptographic_verification_status'] = 'not_performed';
        return ['email_metadata' => $safe, 'authentication_assessment' => [
            'header_claims' => ['status' => $headerStatus, 'explanation' => [
                'en' => \Illuminate\Support\Facades\Lang::get('email.header_claims_explanation.' . $headerStatus, [], 'en'),
                'ar' => \Illuminate\Support\Facades\Lang::get('email.header_claims_explanation.' . $headerStatus, [], 'ar'),
            ]],
            'cryptographic_verification' => ['status' => 'not_performed', 'explanation' => [
                'en' => \Illuminate\Support\Facades\Lang::get('email.cryptographic_verification_limit', [], 'en'),
                'ar' => \Illuminate\Support\Facades\Lang::get('email.cryptographic_verification_limit', [], 'ar'),
            ]],
        ]];
    }

    public static function snapshot(array $result): array
    {
        $level = in_array($result['threat_level'] ?? '', ['no_warning', 'use_caution', 'potential_threat'], true)
            ? $result['threat_level'] : 'use_caution';
        return ['scan_type' => 'email', 'threat_level' => $level, 'summary' => __('email.summary.' . $level),
            'indicators' => [], 'details' => self::metadata($result['details'] ?? [])];
    }
}
