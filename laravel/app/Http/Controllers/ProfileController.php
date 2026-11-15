<?php

namespace App\Http\Controllers;

use App\Services\UsageSummary;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;

class ProfileController extends Controller
{
    private const TYPES = ['link', 'file', 'sms', 'qr', 'domain', 'email', 'breach'];
    private const LEVELS = ['no_warning', 'use_caution', 'potential_threat'];

    private function filters(Request $request): array
    {
        $toRules = ['nullable', 'date_format:Y-m-d'];
        if ($request->filled('from')) $toRules[] = 'after_or_equal:from';
        return $request->validate([
            'type' => ['nullable', Rule::in(self::TYPES)],
            'level' => ['nullable', Rule::in(self::LEVELS)],
            'from' => 'nullable|date_format:Y-m-d',
            'to' => $toRules,
            'q' => ['nullable', 'string', 'max:100'],
            'sort' => ['nullable', Rule::in(['newest', 'oldest'])],
        ]);
    }

    private function history(Request $request, array $filters)
    {
        $timezone = config('amanlink.quota_timezone', 'Asia/Amman');
        $direction = ($filters['sort'] ?? null) === 'oldest' ? 'asc' : 'desc';
        $term = $filters['q'] ?? '';
        $literal = strtr($term, ['!' => '!!', '%' => '!%', '_' => '!_']);

        return $request->user()->scanResults()
            ->when($term !== '', fn ($query) => $query->whereRaw("summary LIKE ? ESCAPE '!'", ['%'.$literal.'%']))
            ->when($filters['type'] ?? null, fn ($query, $type) => $query->where('scan_type', $type))
            ->when($filters['level'] ?? null, fn ($query, $level) => $query->where('threat_level', $level))
            ->when($filters['from'] ?? null, fn ($query, $date) => $query->where('created_at', '>=', \Carbon\Carbon::parse($date, $timezone)->startOfDay()->utc()))
            ->when($filters['to'] ?? null, fn ($query, $date) => $query->where('created_at', '<', \Carbon\Carbon::parse($date, $timezone)->addDay()->startOfDay()->utc()))
            ->orderBy('created_at', $direction)->orderBy('id', $direction);
    }

    public function index(Request $request, UsageSummary $usage)
    {
        $filters = $this->filters($request);
        $user = $request->user();
        $counts = $user->scanResults()->selectRaw('threat_level, COUNT(*) AS total')->groupBy('threat_level')->pluck('total', 'threat_level');
        return response()->view('profile.index', [
            'user' => $user, 'usage' => $usage->forUser($user), 'filters' => $filters,
            'counts' => $counts, 'totalScans' => $counts->sum(),
            'scans' => $this->history($request, $filters)->paginate(10)->withQueryString(),
            'lastScan' => $user->scanResults()->latest()->first(),
        ])->header('Cache-Control', 'private, no-store');
    }

    public function showScan(Request $request, int $scan)
    {
        $result = $request->user()->scanResults()->findOrFail($scan);
        $details = $result->details;
        // Older records were JSON-encoded twice by the original bridge.
        if (is_string($details)) $details = json_decode($details, true);
        $payload = ['scan_type' => $result->scan_type, 'threat_level' => $result->threat_level,
            'summary' => $result->summary, 'indicators' => [], 'details' => is_array($details) ? $details : []];
        return response()->view('profile.scan', ['scan' => $result, 'result' => $payload,
            'presentation' => app(\App\Services\Web\ScanPresentation::class)->make($payload, $request->user()->prefersExpertView(), true)])
            ->header('Cache-Control', 'private, no-store');
    }

    public function export(Request $request)
    {
        $filters = $this->filters($request);
        $query = $this->history($request, $filters)->limit(10000);
        $timezone = config('amanlink.quota_timezone', 'Asia/Amman');
        return response()->streamDownload(function () use ($query, $timezone) {
            $stream = fopen('php://output', 'w');
            fwrite($stream, "\xEF\xBB\xBF");
            fputcsv($stream, ['Scan ID', 'Type', 'Result', 'Summary', __('timezone.csv_date', ['zone' => $timezone])], ',', '"', '');
            foreach ($query->cursor() as $scan) {
                  $row = [(string) $scan->id, $scan->scan_type_label, $scan->threat_label, __('experience.summary.'.$scan->threat_level), $scan->created_at->timezone($timezone)->format('Y-m-d H:i:s')];
                $row = array_map(static fn ($value) => preg_match('/^[\s\x{FEFF}]*[=+@\-\t\r\n]/u', $value) ? "'" . $value : $value, $row);
                fputcsv($stream, $row, ',', '"', '');
            }
            fclose($stream);
        }, 'amanlink-history-' . now($timezone)->format('Y-m-d') . '.csv', ['Content-Type' => 'text/csv; charset=UTF-8', 'Cache-Control' => 'private, no-store', 'X-Content-Type-Options' => 'nosniff']);
    }
}
