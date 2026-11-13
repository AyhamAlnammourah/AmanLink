<?php

namespace App\Services;

use App\Models\FamilyLink;
use App\Models\ScanResult;
use App\Notifications\FamilyThreatDetected;
use Illuminate\Support\Facades\DB;

class FamilyAlerts
{
    public function removeMemberAlerts(int $memberId): void
    {
        // Laravel's notification data column is TEXT, not a native JSON column.
        // Decode bounded batches rather than applying driver-specific JSON casts.
        DB::table('notifications')->where('type', FamilyThreatDetected::class)->select(['id', 'data'])
            ->chunkById(200, function ($rows) use ($memberId) {
                $ids = [];
                foreach ($rows as $row) {
                    $data = json_decode($row->data, true);
                    $value = is_array($data) ? ($data['member_id'] ?? null) : null;
                    if ((is_int($value) || is_string($value)) && (string) $value === (string) $memberId) $ids[] = $row->id;
                }
                if ($ids) DB::table('notifications')->whereIn('id', $ids)->delete();
            });
    }

    public function send(ScanResult $scan): void
    {
        if ($scan->threat_level !== 'potential_threat' || !$scan->user) return;
        // Recheck consent under the same lock used by revocation.
        DB::transaction(function () use ($scan) {
            $links = FamilyLink::where('user_id', $scan->user_id)->where('status', 'active')->lockForUpdate()->get();
            foreach ($links as $link) {
                $guardian = $link->guardian;
                if ($guardian && !$guardian->is_suspended && $guardian->email_verified_at !== null
                    && strcasecmp($guardian->email, $link->guardian_email) === 0) {
                    $guardian->notify(new FamilyThreatDetected($scan));
                }
            }
        });
    }
}
