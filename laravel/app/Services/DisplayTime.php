<?php

namespace App\Services;

use Carbon\CarbonImmutable;
use Carbon\Exceptions\InvalidFormatException;

class DisplayTime
{
    public static function iso8601(mixed $value): ?string
    {
        if (!is_string($value) || trim($value) === '') {
            return null;
        }

        try {
            return CarbonImmutable::parse($value, 'UTC')
                ->timezone(config('amanlink.quota_timezone', 'Asia/Amman'))
                ->toIso8601String();
        } catch (InvalidFormatException $error) {
            return null;
        }
    }
}
