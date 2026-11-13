@extends('layouts.app')
@section('title','History export')
@section('content')
<div class="workspace-header"><h1>Your scan history.</h1><button class="btn btn--primary" data-print-report>Print / Save PDF</button></div><p>Latest {{ $scans->count() }} entries · generated {{ now(config('amanlink.quota_timezone'))->toIso8601String() }} · brief history only.</p><div class="table-scroll"><table class="headers-table"><thead><tr><th>{{ __('timezone.label') }}</th><th>Type</th><th>Result</th><th>Summary</th></tr></thead><tbody>@foreach($scans as $scan)<tr><td>{{ $scan->created_at->timezone(config('amanlink.quota_timezone'))->toIso8601String() }}</td><td>{{ $scan->scan_type }}</td><td>{{ $scan->threat_level }}</td><td>{{ \App\Services\OutputSafety::defang($scan->summary) }}</td></tr>@endforeach</tbody></table></div>
@endsection
