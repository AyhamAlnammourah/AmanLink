<?php

namespace App\Http\Controllers;

use App\Models\ScanCase;
use App\Services\CaseReports;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;

class CaseController extends Controller
{
    private function own(Request $request, int $id): ScanCase
    {
        return ScanCase::where('user_id', $request->user()->id)->findOrFail($id);
    }

    public function index(Request $request)
    {
        return view('cases.index', ['cases' => ScanCase::where('user_id', $request->user()->id)->latest()->paginate(15)]);
    }

    public function store(Request $request)
    {
        abort_if($request->user()->is_suspended, 403);
        $values = $request->validate(['case_payload' => 'required|string|max:500000', 'title' => 'required|string|max:120', 'consent' => 'accepted']);
        try {
            $capture = json_decode(Crypt::decryptString($values['case_payload']), true, 64, JSON_THROW_ON_ERROR);
            if (($capture['user_id'] ?? null) !== $request->user()->id || ($capture['expires_at'] ?? 0) < now()->timestamp
                || !is_array($capture['snapshot'] ?? null) || !\Illuminate\Support\Str::isUuid($capture['capture_id'] ?? '')) throw new \RuntimeException();
        } catch (\Throwable $error) {
            throw ValidationException::withMessages(['title' => 'This result expired or changed. Run the check again to save a case.']);
        }
        $snapshot = $capture['snapshot'];
        if (($snapshot['scan_type'] ?? '') === 'qr') $snapshot = \App\Services\QrPrivacy::snapshot($snapshot);
        if (in_array($snapshot['scan_type'] ?? '', ['sms', 'message'], true)) $snapshot = \App\Services\MessagePrivacy::snapshot($snapshot);
        if (($snapshot['scan_type'] ?? '') === 'breach') $snapshot = \App\Services\BreachPrivacy::snapshot($snapshot);
        if (($snapshot['scan_type'] ?? '') === 'email') $snapshot = \App\Services\EmailScanPrivacy::snapshot($snapshot);
        if (!in_array($snapshot['threat_level'] ?? '', ['no_warning', 'use_caution', 'potential_threat'])
            || !in_array($snapshot['scan_type'] ?? '', ['link', 'file', 'sms', 'qr', 'domain', 'email', 'breach', 'message'])) abort(422);
        $case = DB::transaction(function () use ($request, $capture, $snapshot, $values) {
            \App\Models\User::whereKey($request->user()->id)->lockForUpdate()->firstOrFail();
            $existing = ScanCase::where('user_id', $request->user()->id)->where('capture_id', $capture['capture_id'])->first();
            if ($existing) return $existing;
            if (ScanCase::where('user_id', $request->user()->id)->count() >= 100) throw ValidationException::withMessages(['title' => 'The 100-case limit is reached. Delete an old case before saving another.']);
            return ScanCase::create(['user_id' => $request->user()->id, 'capture_id' => $capture['capture_id'], 'title' => $values['title'],
                'scan_type' => $snapshot['scan_type'], 'threat_level' => $snapshot['threat_level'],
                'snapshot' => $snapshot, 'snapshot_sha256' => CaseReports::digest($snapshot)]);
        });
        return redirect()->route('cases.show', $case->id)->with('success', 'Case saved privately. You can download it, compare it, or delete it.');
    }

    public function show(Request $request, int $case)
    {
        $item = $this->own($request, $case);
        if (!$request->user()->prefersExpertView()) {
            return view('cases.normal', ['case' => $item, 'result' => $item->snapshot,
                'presentation' => app(\App\Services\Web\ScanPresentation::class)->make($item->snapshot, false, true)]);
        }
        $values = $request->validate(['compare' => 'nullable|integer|min:1']);
        $comparison = isset($values['compare']) ? $this->own($request, (int) $values['compare']) : null;
        if ($comparison && $comparison->scan_type !== $item->scan_type) throw ValidationException::withMessages(['compare' => 'Choose a case with the same scan type.']);
        return view('cases.show', ['case' => $item, 'snapshot' => $item->snapshot, 'comparison' => $comparison,
            'fraudAdvice'=>app(\App\Services\Web\FraudAdvice::class)->forResult($item->snapshot),
            'changes' => $comparison ? CaseReports::compare($comparison->snapshot, $item->snapshot) : null,
            'choices' => ScanCase::where('user_id', $request->user()->id)->where('scan_type', $item->scan_type)->where('id', '!=', $item->id)->latest()->get(['id', 'title', 'created_at'])]);
    }

    public function download(Request $request, int $case)
    {
        $item = $this->own($request, $case);
        abort_unless($request->user()->prefersExpertView(), 403);
        $snapshot = app(\App\Services\Web\ScanPresentation::class)->metadataExport($item->snapshot);
        $report = ['format' => 'amanlink-case-v1', 'case_id' => $item->id, 'saved_at' => $item->created_at->toIso8601String(),
            'snapshot_sha256' => $item->snapshot_sha256, 'snapshot' => $snapshot, 'export_scope' => 'metadata_only',
            'limits' => 'SHA-256 identifies this saved snapshot; it is not a signature, an authenticity proof, or a guarantee that the input was malicious. Original files and screenshots are not included.'];
        return response()->streamDownload(function () use ($report) {
            echo json_encode($report, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
        }, 'amanlink-case-'.$item->id.'.json', ['Content-Type' => 'application/json', 'Cache-Control' => 'no-store, private']);
    }

    public function destroy(Request $request, int $case)
    {
        $request->validate(['confirm' => 'accepted']);
        $this->own($request, $case)->delete();
        return redirect()->route('cases.index')->with('success', 'Case and its saved evidence deleted.');
    }
}
