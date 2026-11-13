<?php

namespace App\Services\Scan;

use App\Models\User;

abstract class ScanService
{
    public function __construct(protected ScanGateway $gateway, protected ScanRecorder $recorder) {}

    protected function consent(?User $actor,string $type,bool $granted):void
    {
        app(\App\Services\Web\ConsentLedger::class)->providers($actor,$type,$granted);
    }

    protected function complete(string $type, array $payload, ?User $actor, ?array $metadata = null, array $fragments = [], array $feedbackRaw = []): ScanResultData
    {
        new ScanResultData($payload); // Validate before creating any signed capture.
        $capture = $actor ? \App\Services\CaseReports::capture($payload, $actor->id) : null;
        $feedback=$actor?app(\App\Services\ScanFeedbackService::class)->capture($payload,$actor,$feedbackRaw):null;
        $scan = new ScanResultData($payload, $fragments, $capture,$feedback);
        $this->recorder->record($type, $scan, $actor, $metadata);
        return $scan;
    }
}
