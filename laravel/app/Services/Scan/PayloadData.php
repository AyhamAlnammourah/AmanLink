<?php

namespace App\Services\Scan;

/** Request-only non-verdict response, such as OCR extraction or phone parsing. */
final readonly class PayloadData implements \JsonSerializable
{
    public function __construct(public array $data) {}
    public function toArray(): array { return $this->data; }
    public function jsonSerialize(): array { return $this->data; }
}
