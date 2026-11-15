@extends('layouts.app')
@section('title', __('Community report review'))
@section('content')
<div class="interface-page scan-shell">
    <header class="interface-heading">
        <h1>{{ __('Community report review') }}</h1>
        <p>{{ __('Approving a report makes its count available in local lookups. It does not establish confirmed fraud.') }}</p>
    </header>
    @forelse($reports as $report)
        <section>
            <h2>{{ __('interface.audit.category.'.$report->category) }} <bdi>#{{ $report->id }}</bdi></h2>
            <p>{{ __('product.metadata_report') }}</p>
            <form method="POST" action="{{ route('reports.moderate', $report->id) }}">
                @csrf
                @method('PUT')
                <label for="status-{{ $report->id }}">{{ __('Review status') }}</label>
                <select id="status-{{ $report->id }}" name="status">
                    @foreach(['pending', 'approved', 'rejected'] as $status)
                        <option value="{{ $status }}" @selected($report->status === $status)>{{ __('interface.audit.status.'.$status) }}</option>
                    @endforeach
                </select>
                <button class="button button-primary" type="submit">{{ __('Save review') }}</button>
            </form>
        </section>
    @empty
        <p>{{ __('No reports submitted yet.') }}</p>
    @endforelse
    {{ $reports->links('pagination.links') }}
</div>
@endsection
