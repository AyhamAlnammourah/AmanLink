<?php

namespace App\Services\Scan;

/** Request-only image result. Cleaned image bytes are never written by this service. */
final readonly class ImageData
{
    public function __construct(public ?array $inspection = null, public ?string $bytes = null) {}
}
