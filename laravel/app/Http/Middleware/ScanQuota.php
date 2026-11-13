<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;

class ScanQuota
{
    public function handle(Request $request, Closure $next)
    {
        if (!$request->isMethod('POST')) {
            return $next($request);
        }
        $start = now(config('amanlink.quota_timezone'))->startOfDay()->utc();
        $usageId = DB::transaction(function () use ($request, $start) {
            $user = \App\Models\User::lockForUpdate()->findOrFail($request->user()->id);
            abort_if($user->is_suspended, 403, 'This account is suspended.');
            $used = DB::table('scan_usages')->where('user_id', $user->id)->where('created_at', '>=', $start)->whereIn('status', ['reserved', 'completed'])->count();
            if ($user->scan_credits < 1 || $used >= $user->daily_scan_limit) {
                return null;
            }
            $debited = \App\Models\User::whereKey($user->id)->where('scan_credits', '>', 0)->decrement('scan_credits');
            if (!$debited) return null;
            return DB::table('scan_usages')->insertGetId([
                'user_id' => $user->id, 'status' => 'reserved', 'scan_type' => $request->path(),
                'created_at' => now(), 'updated_at' => now(),
            ]);
        });
        if (!$usageId) {
            if($request->is('api/v1/*'))return \App\Services\Mobile\ApiResponse::error('quota_exceeded',429);
            return response()->view('scan.quota', [], 429);
        }
        $request->user()->refresh();
        try {
            $response = $next($request);
            $this->finish($usageId, $request->user()->id, $response->getStatusCode() >= 200 && $response->getStatusCode() < 300);
            return $response;
        } catch (\Throwable $error) {
            $this->finish($usageId, $request->user()->id, false);
            throw $error;
        }
    }

    private function finish(int $usageId, int $userId, bool $success): void
    {
        DB::transaction(function () use ($usageId, $userId, $success) {
            $changed = DB::table('scan_usages')->where('id', $usageId)->where('status', 'reserved')->update([
                'status' => $success ? 'completed' : 'failed', 'updated_at' => now(),
            ]);
            if ($changed && !$success) \App\Models\User::whereKey($userId)->increment('scan_credits');
        });
    }
}
