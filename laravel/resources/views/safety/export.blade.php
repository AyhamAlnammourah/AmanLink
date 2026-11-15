@extends('layouts.app')
@section('title', __('History export'))
@section('content')
<div class="interface-page scan-shell">
    <header class="interface-heading interface-heading--actions">
        <div>
            <h1>{{ __('History export') }}</h1>
            <p>{{ __('interface.audit.export_detail', ['count' => $scans->count(), 'time' => now('Asia/Amman')->format('Y-m-d H:i')]) }}</p>
        </div>
        <button class="button button-secondary" type="button" data-print-report>{{ __('Print / Save PDF') }}</button>
    </header>
    <div class="table-wrap content-panel" tabindex="0" role="region" aria-label="{{ __('interface.audit.table') }}">
        <table>
            <thead><tr><th scope="col">{{ __('timezone.label') }}</th><th scope="col">{{ __('Type') }}</th><th scope="col">{{ __('Result') }}</th><th scope="col">{{ __('Summary') }}</th></tr></thead>
            <tbody>
                @foreach($scans as $scan)
                    <tr><td><time dir="ltr" datetime="{{ $scan->created_at->toIso8601String() }}">{{ $scan->created_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</time></td><td>{{ $scan->scan_type_label }}</td><td>{{ $scan->threat_label }}</td><td>{{ $scan->summary }}</td></tr>
                @endforeach
            </tbody>
        </table>
    </div>
</div>
@endsection
