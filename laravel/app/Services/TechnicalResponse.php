<?php

namespace App\Services;

class TechnicalResponse
{
    public static function redact(array $response): array
    {
        foreach ($response as $key => $value) {
            if (preg_match('/(?:secret|token|password|authorization|cookie|api[_-]?key|prompt)/i', (string) $key)) {
                $response[$key] = '[redacted]';
            } elseif (is_array($value)) {
                $response[$key] = self::redact($value);
            } elseif (is_string($value)) {
                $response[$key] = self::redactText($value);
            }
        }
        return $response;
    }

    private static function redactText(string $value): string
    {
        $value = preg_replace('/\b(Authorization|Proxy-Authorization|X-API-Key|Cookie|Set-Cookie)\s*:[^\r\n]*/i', '$1: [redacted]', $value);
        $value = preg_replace('/\bBearer\s+[^\s<>]+/i', 'Bearer [redacted]', $value);
        $value = preg_replace('~(https?://)[^\s/<>]+@~i', '$1[redacted]@', $value);
        return preg_replace('/([?&#](?:password|passwd|secret|token|access_token|api_key|apikey|otp|authorization)=)[^&#\s<>\x22\x27]*/i', '$1[redacted]', $value);
    }
}
