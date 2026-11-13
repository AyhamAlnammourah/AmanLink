@extends('layouts.app')

@section('title', 'Scan History')

@section('content')
<div class="page-header">
    <h1>Scan History</h1>
    <p>Your past scan results. Only metadata is stored — no raw input data.</p>
</div>

@if($scans->isEmpty())
    <div class="empty-state">
        <div class="empty-state__icon"><x-icon name="history" /></div>
        <h3>No scans yet</h3>
        <p>Start your first scan to see results here.</p>
        <a href="/scan" class="btn btn--primary btn--lg">Start Scanning</a>
    </div>
@else
    <div class="history-list">
        @foreach($scans as $scan)
            <div class="history-item history-item--{{ $scan->threat_level }}">
                <div class="history-item__badge history-item__badge--{{ $scan->threat_level }}">
                    @if($scan->threat_level === 'potential_threat') ●
                    @elseif($scan->threat_level === 'use_caution') ●
                    @else ✓
                    @endif
                </div>
                <div class="history-item__content">
                    <div class="history-item__header">
                        <span class="history-item__type">{{ $scan->scan_type_label }}</span>
                        <span class="history-item__date">{{ $scan->created_at->timezone(config('amanlink.quota_timezone'))->format('M d, Y \a\t H:i') }}</span>
                    </div>
                    <p class="history-item__summary">{{ $scan->summary }}</p>
                    <span class="history-item__level history-item__level--{{ $scan->threat_color }}">
                        {{ $scan->threat_label }}
                    </span>
                </div>
            </div>
        @endforeach
    </div>

    <div class="pagination">
        {{ $scans->links() }}
    </div>
@endif
@endsection
