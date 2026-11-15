<?php

namespace App\Http\Controllers;

use App\Models\FamilyLink;
use App\Services\FamilyAlerts;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;

class FamilyController extends Controller
{
    public function index(Request $request, FamilyAlerts $familyAlerts)
    {
        $this->verified($request);
        $user = $request->user();
        $inbox = $familyAlerts->inbox($user);
        return response()->view('family.index', [
            'outgoing' => FamilyLink::with('guardian')->where('user_id', $user->id)->latest()->get(),
            'incoming' => FamilyLink::with('member')->whereRaw('lower(guardian_email) = ?', [strtolower($user->email)])
                ->whereIn('status', ['pending', 'active'])->latest()->get(),
            'alerts' => (clone $inbox)->paginate(20)->through($familyAlerts->display(...)),
            'unreadCount' => $inbox->whereNull('read_at')->count(),
        ])->header('Cache-Control', 'no-store, private');
    }

    public function invite(Request $request)
    {
        $this->verified($request);
        $values = $request->validate(['email' => 'required|email|max:255', 'consent' => 'accepted']);
        $email = strtolower(trim($values['email']));
        if ($email === strtolower($request->user()->email)) throw ValidationException::withMessages(['email' => __('family.self')]);
        DB::transaction(function () use ($request, $email) {
            \App\Models\User::whereKey($request->user()->id)->lockForUpdate()->firstOrFail();
            $existing = FamilyLink::where('user_id', $request->user()->id)->where('guardian_email', $email)->first();
            if ($existing && ($existing->status === 'active' || ($existing->status === 'pending' && $existing->expires_at->isFuture()))) return;
            $count = FamilyLink::where('user_id', $request->user()->id)->where(function ($q) {
                $q->where('status', 'active')->orWhere(fn ($pending) => $pending->where('status', 'pending')->where('expires_at', '>', now()));
            })->count();
            if ($count >= 10) throw ValidationException::withMessages(['email' => __('family.limit')]);
            FamilyLink::updateOrCreate(['user_id' => $request->user()->id, 'guardian_email' => $email],
                ['guardian_id' => null, 'status' => 'pending', 'expires_at' => now()->addDays(7)]);
        });
        return back()->with('success', __('family.invited'));
    }

    public function accept(Request $request, int $link)
    {
        $this->verified($request);
        $request->validate(['consent' => 'accepted']);
        DB::transaction(function () use ($request, $link) {
            $item = FamilyLink::lockForUpdate()->findOrFail($link);
            abort_unless(strcasecmp($item->guardian_email, $request->user()->email) === 0 && $item->user_id !== $request->user()->id, 404);
            abort_unless($item->status === 'pending' && $item->expires_at->isFuture(), 409);
            $item->update(['guardian_id' => $request->user()->id, 'status' => 'active']);
        });
        return back()->with('success', __('family.accepted'));
    }

    public function revoke(Request $request, int $link)
    {
        DB::transaction(function () use ($request, $link) {
            $item = FamilyLink::lockForUpdate()->findOrFail($link);
            $invitee = $request->user()->email_verified_at !== null && strcasecmp($item->guardian_email, $request->user()->email) === 0;
            abort_unless($item->user_id === $request->user()->id || $invitee, 404);
            $item->update(['status' => 'revoked']);
        });
        return back()->with('success', __('family.removed'));
    }

    public function alerts(Request $request, FamilyAlerts $familyAlerts)
    {
        $this->verified($request);
        $inbox = $familyAlerts->inbox($request->user());
        $unread = (clone $inbox)->whereNull('read_at')->count();
        $summary = $request->boolean('summary');
        $rows = $inbox->limit(21)->get($summary ? ['id', 'read_at'] : ['id', 'data', 'created_at', 'read_at']);
        $latest = $rows->take(20)->values();
        return response()->json([
            'unread' => $unread,
            'has_older' => $rows->count() > 20,
            'latest' => $summary
                ? $latest->map(fn ($alert) => ['id' => $alert->id, 'unread' => $alert->read_at === null])
                : $latest->map($familyAlerts->display(...)),
        ])
            ->header('Cache-Control', 'no-store, private');
    }

    public function read(Request $request, FamilyAlerts $familyAlerts)
    {
        $this->verified($request);
        $familyAlerts->inbox($request->user())->whereNull('read_at')->update(['read_at' => now()]);
        return back()->with('success', __('family.read_saved'));
    }

    private function verified(Request $request): void
    {
        abort_unless($request->user()->canUseFamilyCircle(), 403);
    }
}
