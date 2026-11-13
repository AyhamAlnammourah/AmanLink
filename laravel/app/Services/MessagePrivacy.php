<?php

namespace App\Services;

class MessagePrivacy
{
    public static function metadata(array $details): array
    {
        $safe = [];
        $sectors=$details['entity_sectors'] ?? $details['local_packs']['sectors'] ?? [];
        if(is_array($sectors)) $safe['entity_sectors']=array_values(array_intersect($sectors,['bank','government','telecom','delivery','payment','other']));
        foreach (['message_length', 'links_analyzed', 'evidence_count', 'phone_count'] as $key) {
            if (is_int($details[$key] ?? null) && $details[$key] >= 0) $safe[$key] = $details[$key];
        }
        if (is_array($details['evidence'] ?? null)) $safe['evidence_count'] = count($details['evidence']);
        if (is_array($details['phones'] ?? null)) $safe['phone_count'] = count($details['phones']);
        if (in_array($details['analysis_mode'] ?? '', ['message_lab'], true)) $safe['analysis_mode'] = $details['analysis_mode'];
        if (in_array($details['source'] ?? '', ['sms', 'whatsapp', 'messenger', 'other'], true)) $safe['source'] = $details['source'];
        if (in_array($details['qr_comparison'] ?? '', ['not_present', 'same_domain', 'different_domains', 'no_visible_links', 'qr_only', 'limited_coverage'], true)) {
            $safe['qr_comparison'] = $details['qr_comparison'];
        }
        return $safe;
    }

    public static function snapshot(array $result): array
    {
        $type = ($result['scan_type'] ?? '') === 'message' ? 'message' : 'sms';
        $level = in_array($result['threat_level'] ?? '', ['no_warning', 'use_caution', 'potential_threat'], true) ? $result['threat_level'] : 'use_caution';
        return ['scan_type' => $type, 'threat_level' => $level, 'summary' => __('message.saved'),
            'indicators' => [], 'details' => self::metadata($result['details'] ?? [])];
    }
}
