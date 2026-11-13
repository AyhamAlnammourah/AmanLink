<?php

namespace App\Services\Scan;

final class ScanFailure extends \RuntimeException
{
    public function __construct(public readonly string $translationKey, public readonly int $httpStatus = 503)
    {
        parent::__construct(__($translationKey));
    }
}
