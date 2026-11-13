<?php

namespace App\Http\Controllers;

use App\Models\FamilyLink;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;

class FamilyController extends Controller
{
    public function index(Request $request)
    {
        $this->verified($request);
        $user = $request->user();
        return response()->view('family.index', [
            'outgoing' => FamilyLink::with('guardian')->where('user_id', $user->id)->latest()->get(),
            'incoming' => FamilyLink::with('member')->whereRaw('lower(guardian_email) = ?', [strtolower($user->email)])
                ->whereIn('status', ['pending', 'active'])->latest()->get(),
            'alerts' => $user->notifications()->latest()->paginate(20),
        ])->header('Cache-Control', 'no-store, private');
    }

    public function invite(Request $request)
    {
        $this->verified($request);
        $values = $request->validate(['email' => 'required|email|max:255', 'consent' => 'accepted']);
        $email = strtolower(trim($values['email']));
        if ($email === strtolower($request->user()->email)) throw ValidationException::withMessages(['email' => 'Choose another person as your guardian.']);
        DB::transaction(function () use ($request, $email) {
            \App\Models\User::whereKey($request->user()->id)->lockForUpdate()->firstOrFail();
            $existing = FamilyLink::where('user_id', $request->user()->id)->where('guardian_email', $email)->first();
            if ($existing && ($existing->status === 'active' || ($existing->status === 'pending' && $existing->expires_at->isFuture()))) return;
            $count = FamilyLink::where('user_id', $request->user()->id)->where(function ($q) {
                $q->where('status', 'active')->orWhere(fn ($pending) => $pending->where('status', 'pending')->where('expires_at', '>', now()));
            })->count();
            if ($count >= 10) throw ValidationException::withMessages(['email' => 'You can have up to 10 active or pending guardians.']);
            FamilyLink::updateOrCreate(['user_id' => $request->user()->id, 'guardian_email' => $email],
                ['guardian_id' => null, 'status' => 'pending', 'expires_at' => now()->addDays(7)]);
        });
        return back()->with('success', 'Invitation saved for 7 days. Ask your guardian to sign in with this Google email and open Family Circle to accept. No email was sent.');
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
        return back()->with('success', 'Family connection accepted. Future red results will create a private safety alert for you.');
    }

    public function revoke(Request $request, int $link)
    {
        DB::transaction(function () use ($request, $link) {
            $item = FamilyLink::lockForUpdate()->findOrFail($link);
            $invitee = $request->user()->email_verified_at !== null && strcasecmp($item->guardian_email, $request->user()->email) === 0;
            abort_unless($item->user_id === $request->user()->id || $invitee, 404);
            $item->update(['status' => 'revoked']);
        });
        return back()->with('success', 'Connection removed. No further alerts will be shared through it.');
    }

    public function alerts(Request $request)
    {
        $this->verified($request);
        return response()->json(['unread' => $request->user()->unreadNotifications()->count(),
            'latest' => $request->user()->notifications()->latest()->limit(5)->get(['id', 'data', 'created_at', 'read_at'])])
            ->header('Cache-Control', 'no-store, private');
    }

    public function read(Request $request)
    {
        $this->verified($request);
        $request->user()->unreadNotifications()->update(['read_at' => now()]);
        return back()->with('success', 'Alerts marked as read.');
    }

    private function verified(Request $request): void
    {
        abort_unless($request->user()->provider === 'google' && $request->user()->email_verified_at !== null && !$request->user()->is_suspended, 403);
    }
}
