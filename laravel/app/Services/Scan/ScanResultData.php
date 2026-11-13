<?php

namespace App\Services\Scan;

/** Request-only result. Never serialize this DTO to a database, session or log. */
final readonly class ScanResultData implements \JsonSerializable
{
    public function __construct(public array $result, public array $fragments = [], public ?string $casePayload = null, public ?string $feedbackPayload = null)
    {
        if (!is_string($result['summary'] ?? null)
            || !in_array($result['threat_level'] ?? null, ['no_warning', 'use_caution', 'potential_threat'], true)
            || !is_array($result['indicators'] ?? null) || !is_array($result['details'] ?? null)) {
            throw new ScanFailure('scan_service.unreadable', 502);
        }
    }

    public function toArray(): array { return $this->result; }
    public function jsonSerialize(): array { return $this->toArray(); }
}
