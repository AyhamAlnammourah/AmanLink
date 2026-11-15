<?php

namespace App\Services;

use App\Models\FamilyLink;
use App\Models\ScanResult;
use App\Models\User;
use App\Notifications\FamilyThreatDetected;
use Illuminate\Database\Eloquent\Relations\MorphMany;
use Illuminate\Notifications\DatabaseNotification;
use Illuminate\Support\Facades\DB;

class FamilyAlerts
{
    public function inbox(User $recipient): MorphMany
    {
        return $recipient->notifications()->where('type', FamilyThreatDetected::class)
            ->reorder('created_at', 'desc')->orderByDesc('id');
    }

    public function display(DatabaseNotification $notification): array
    {
        $type = $notification->data['scan_type'] ?? null;
        $label = match ($type) {
            'link', 'Link / Website' => 'link',
            'file', 'File Scan' => 'file',
            'sms', 'SMS / Message', 'Message Lab' => 'sms',
            'qr', 'QR Code' => 'qr',
            'domain', __('domain.title', [], 'en'), __('domain.title', [], 'ar') => 'domain',
            'email', 'Email Header' => 'email',
            'breach', 'Data Breach Check' => 'breach',
            default => null,
        };

        return [
            'id' => $notification->id,
            'member' => $notification->data['member_name'] ?? __('family.unavailable_member'),
            'check' => $label ? __('family.check_types.'.$label) : null,
            'datetime' => $notification->created_at->toIso8601String(),
            'time' => $notification->created_at->timezone(config('amanlink.quota_timezone', 'Asia/Amman'))->format('Y-m-d H:i'),
            'unread' => $notification->read_at === null,
        ];
    }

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
                if ($guardian?->canUseFamilyCircle() && strcasecmp($guardian->email, $link->guardian_email) === 0) {
                    $guardian->notify(new FamilyThreatDetected($scan));
                }
            }
        });
    }
}
