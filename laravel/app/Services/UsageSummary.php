<?php

namespace App\Services;

use App\Models\User;
use Illuminate\Support\Facades\DB;

class UsageSummary
{
    public function forUser(User $user): array
    {
        $timezone = config('amanlink.quota_timezone', 'Asia/Amman');
        $today = now($timezone)->startOfDay();
        $statuses = DB::table('scan_usages')->where('user_id', $user->id)
            ->where('created_at', '>=', $today->copy()->utc())
            ->selectRaw('status, COUNT(*) AS total')->groupBy('status')->pluck('total', 'status');
        $completed = (int) ($statuses['completed'] ?? 0);
        $reserved = (int) ($statuses['reserved'] ?? 0);
        $remaining = max(0, $user->daily_scan_limit - $completed - $reserved);
        $activity = [];
        for ($offset = 6; $offset >= 0; $offset--) {
            $day = $today->copy()->subDays($offset);
            $activity[$day->toDateString()] = ['label' => $day->format('D'), 'date' => $day->format('M j'), 'count' => 0];
        }
        $dates = DB::table('scan_usages')->where('user_id', $user->id)->where('status', 'completed')
            ->where('created_at', '>=', $today->copy()->subDays(6)->utc())->pluck('created_at');
        foreach ($dates as $date) {
            $key = \Carbon\Carbon::parse($date, 'UTC')->timezone($timezone)->toDateString();
            if (isset($activity[$key])) $activity[$key]['count']++;
        }
        return [
            'credits' => $user->scan_credits, 'daily_limit' => $user->daily_scan_limit,
            'completed_today' => $completed, 'in_progress' => $reserved, 'daily_remaining' => $remaining,
            'available_now' => $user->is_suspended ? 0 : min($remaining, $user->scan_credits),
            'refunded_today' => (int) ($statuses['failed'] ?? 0),
            'resets_at' => $today->copy()->addDay(), 'timezone' => $timezone,
            'activity' => array_values($activity),
        ];
    }
}
