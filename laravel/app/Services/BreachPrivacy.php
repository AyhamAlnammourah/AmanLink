<?php

namespace App\Services;

class BreachPrivacy
{
    public static function metadata(array $details): array
    {
        $count = $details['breach_count'] ?? null;
        return ['breach_count' => is_int($count) && $count >= 0 ? $count : null];
    }

    public static function snapshot(array $result): array
    {
        $level = in_array($result['threat_level'] ?? '', ['no_warning', 'use_caution', 'potential_threat'], true)
            ? $result['threat_level'] : 'use_caution';
        return ['scan_type' => 'breach', 'threat_level' => $level, 'summary' => __('breach.saved'),
            'attribution' => 'Have I Been Pwned / https://haveibeenpwned.com/ / CC BY 4.0',
            'indicators' => [], 'details' => self::metadata($result['details'] ?? [])];
    }
}
