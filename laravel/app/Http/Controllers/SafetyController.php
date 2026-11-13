<?php

namespace App\Http\Controllers;

use App\Models\CommunityReport;
use App\Services\OutputSafety;
use App\Services\SafetyLearning;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;

class SafetyController extends Controller
{
    public function index() { return view('safety.index'); }
    public function settings() { return view('safety.settings'); }
    public function caregiver() { return view('safety.caregiver'); }
    public function voice() { return view('safety.voice'); }
    public function phone() { return view('safety.phone'); }
    public function report() { return view('safety.report'); }
    public function takedown() { return view('safety.takedown'); }

    public function saveSettings(Request $request)
    {
        $values = $request->validate([
            'font_scale' => 'required|integer|min:100|max:200',
            'simple_mode' => 'nullable|boolean',
            'auto_read' => 'nullable|boolean',
            'caregiver' => 'nullable|boolean',
        ]);
        $caregiver = $request->boolean('caregiver');
        if ($caregiver) $request->validate(['setup_consent' => 'accepted']);
        $request->user()->forceFill([
            'font_scale' => $caregiver ? 200 : $values['font_scale'],
            'simple_mode' => $caregiver || $request->boolean('simple_mode'),
            'auto_read' => $caregiver || $request->boolean('auto_read'),
            'caregiver_complete' => $caregiver || $request->user()->caregiver_complete,
        ])->save();
        return back()->with('success', 'Reading preferences saved to your account.');
    }

    public function lookupPhone(Request $request, \App\Services\Scan\PhoneScan $scanner)
    {
        $values = $request->validate(['phone' => 'required|string|max:30']);
        try {
            return response()->view('safety.phone', [...$scanner->scan($values['phone'])->toArray(),
                'fraudAdvice'=>app(\App\Services\Web\FraudAdvice::class)->forResult(['details'=>[]])])->header('Cache-Control', 'no-store, private');
        } catch (\App\Services\Scan\ScanFailure $error) {
            return back()->with('error', $error->getMessage());
        } catch (\Throwable) { return back()->with('error', __('scan_service.unavailable')); }
    }

    public static function targetHash(string $target): string
    {
        return hash_hmac('sha256', strtolower(trim($target)), config('app.key'));
    }

    public function submitReport(Request $request)
    {
        $values = $request->validate([
            'category' => 'required|in:phone,url,message',
            'target' => 'required|string|max:2000',
            'description' => 'required|string|min:15|max:3000',
            'consent' => 'accepted',
        ]);
        $target = trim($values['target']);
        if ($values['category'] === 'phone') {
            $target = preg_replace('/[\s().-]/', '', $target);
            if (!preg_match('/^\+[1-9][0-9]{7,14}$/D', $target)) {
                throw ValidationException::withMessages(['target' => 'Use international phone format beginning with +.']);
            }
        }
        CommunityReport::create([
            'category' => $values['category'], 'target' => $target,
            'target_hash' => self::targetHash($target), 'description' => $values['description'],
        ]);
        return back()->with('success', 'Report saved without an account ID. It remains private and pending until reviewed by the administrator.');
    }

    public function reports()
    {
        return view('safety.moderation', ['reports' => CommunityReport::latest()->paginate(15)]);
    }

    public function moderate(Request $request, int $report)
    {
        $values = $request->validate(['status' => 'required|in:approved,rejected,pending']);
        CommunityReport::findOrFail($report)->update($values);
        return back()->with('success', 'Review status updated. Approval records a community report, not confirmed fraud.');
    }

    public function game(Request $request)
    {
        $attempts = DB::table('learning_attempts')->where('user_id', $request->user()->id)->get();
        $question = collect(SafetyLearning::questions())->first(fn ($item) => !$attempts->contains('question_id', $item['id']));
        if ($question) unset($question['scam'], $question['why']);
        $streak = 0;
        foreach ($attempts->sortByDesc('id') as $attempt) {
            if (!$attempt->correct) break;
            $streak++;
        }
        return view('safety.game', [
            'question' => $question, 'answered' => $attempts->count(),
            'correct' => $attempts->where('correct', true)->count(), 'streak' => $streak,
        ]);
    }

    public function answer(Request $request)
    {
        $values = $request->validate(['question' => 'required|string', 'answer' => 'required|in:scam,safe']);
        $question = collect(SafetyLearning::questions())->firstWhere('id', $values['question']);
        abort_unless($question, 404);
        $correct = ($values['answer'] === 'scam') === $question['scam'];
        // Each question can award progress only once, including concurrent submissions.
        DB::table('learning_attempts')->insertOrIgnore([
            'user_id' => $request->user()->id, 'question_id' => $question['id'],
            'correct' => $correct, 'created_at' => now(), 'updated_at' => now(),
        ]);
        return back()->with('lesson', ($correct ? 'Correct. ' : 'Review this one. ').$question['why']);
    }

    public function takedownDraft(Request $request)
    {
        $values = $request->validate(['target' => 'required|string|max:2000', 'reason' => 'required|string|min:10|max:2000']);
        $draft = "SIMULATION ONLY — NOT SENT\n\nSubject: Request to review suspected phishing content\nTarget: "
            .OutputSafety::defang($values['target'])."\nObserved concern: ".$values['reason']
            ."\n\nPlease independently verify this report under your abuse policies. This draft does not establish maliciousness.";
        return view('safety.takedown', compact('draft'));
    }

    public function export(Request $request)
    {
        $values = $request->validate(['format' => 'nullable|in:json,print']);
        $rows = $request->user()->scanResults()->latest()->limit(10000)
            ->get(['id', 'scan_type', 'threat_level', 'summary', 'created_at']);
        foreach($rows as $scan)$scan->summary=__('experience.summary.'.$scan->threat_level);
        if (($values['format'] ?? 'json') === 'print') return view('safety.export', ['scans' => $rows]);
        return response()->streamDownload(function () use ($rows) {
            echo json_encode(['format' => 'amanlink-history-v1', 'exported_at' => now()->toIso8601String(), 'scans' => $rows],
                JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        }, 'amanlink-history.json', ['Content-Type' => 'application/json', 'Cache-Control' => 'no-store, private']);
    }

    public function deleteAccount(Request $request)
    {
        $validator=\Illuminate\Support\Facades\Validator::make($request->only(['confirm','phrase']),['confirm'=>'accepted','phrase'=>'required|in:DELETE'],['confirm.*'=>__('rights.delete_invalid'),'phrase.*'=>__('rights.delete_invalid')]);
        $request->replace([]);$request->query->replace([]);$validator->validate();
        if ($request->user()->isAdmin()) return back()->with('error', __('rights.admin_blocked'));
        abort_unless($request->user()->provider === 'google' && $request->user()->email_verified_at, 403);
        DB::transaction(function () use ($request) {
            $request->user()->forceFill(['deletion_requested_at' => now()])->save();
            $request->user()->delete();
        });
        Auth::logout();
        $request->session()->invalidate();
        $request->session()->regenerateToken();
        return redirect('/')->with('success', __('rights.delete_success'));
    }
}
