<?php

namespace App\Services\Scan;

use App\Models\ScanResult;
use App\Models\User;
use App\Services\{BreachPrivacy, EmailScanPrivacy, MessagePrivacy, QrPrivacy};
use Illuminate\Support\Facades\DB;

class ScanRecorder
{
    public function record(string $type, ScanResultData $scan, ?User $actor, ?array $metadata = null): void
    {
        if ($actor === null) return;
        $record = $this->snapshot($type, $scan->toArray(), $metadata);
        DB::transaction(fn () => ScanResult::create(['user_id' => $actor->id, ...$record]));
    }

    public function snapshot(string $type, array $result, ?array $metadata = null): array
    {
        $details = $metadata ?? $result['details'];
        $summary = $result['summary'];
        switch ($type) {
            case 'email': $details = EmailScanPrivacy::metadata($details); $summary = __('email.summary.'.$result['threat_level']); break;
            case 'breach': $details = BreachPrivacy::metadata($details); $summary = __('breach.saved'); break;
            case 'sms': $details = MessagePrivacy::metadata($details); $summary = __('message.saved'); break;
            case 'qr': $details = QrPrivacy::metadata($details); $summary = __('qr.saved'); break;
        }
        $safe = array_intersect_key($details, array_flip([
            'host', 'scheme', 'sha256', 'file_extension', 'file_size_bytes', 'creation_date',
            'age_days', 'registrar', 'validated', 'checked_externally', 'qr_type',
            'external_apis_used', 'detected_mime', 'detected_kind', 'registered_domain',
            'lookup_status', 'lookup_reason', 'retry_after_seconds', 'lookup_method', 'source',
            'expiration_date', 'last_changed', 'name_servers', 'status', 'fetched_at',
            'cache_hit', 'verdict_available', 'registration_signals', 'email_metadata',
            'breach_count', 'message_length', 'evidence_count', 'links_analyzed', 'phone_count',
            'total_codes_found', 'unique_payload_count', 'detected_regions', 'analysis_status',
            'analysis_mode', 'qr_comparison', 'authentication_assessment',
            'entity_sectors', 'inspection_status', 'local_inspection_status',
        ]));
        return ['scan_type' => $type, 'threat_level' => $result['threat_level'],
            'summary' => $summary, 'details' => $safe ?: null];
    }
}
