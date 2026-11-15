@extends('layouts.app')
@section('title', __('saved.title'))
@section('content')
<div class="interface-page reports-page">
    <header class="interface-heading interface-heading--actions">
        <div>
            <h1>{{ __('saved.title') }}</h1>
            <p>{{ __('saved.intro') }}</p>
        </div>
        <a class="button button-primary" href="{{ route('scan.index') }}">{{ __('product.scan_now') }} <x-icon name="arrow" class="dir-arrow" /></a>
    </header>

    @if($cases->isEmpty())
        <div class="content-panel empty-state">
            <span class="icon-tile icon-tile--peach"><x-icon name="file" /></span>
            <h2>{{ __('interface.report.empty') }}</h2>
            <p>{{ __('saved.empty') }}</p>
        </div>
    @else
        <p class="page-note">{{ __('interface.report.total', ['count' => $cases->total()]) }}</p>
        <div class="records-list">
            @foreach($cases as $case)
                <a class="record-link" href="{{ route('cases.show', $case->id) }}">
                    <span class="icon-tile icon-tile--peach"><x-icon name="file" /></span>
                    <div>
                        <strong><bdi>{{ $case->title }}</bdi></strong>
                        <p>{{ __('catalog.'.($case->scan_type === 'message' ? 'sms' : $case->scan_type).'.name') }}</p>
                        <small><time dir="ltr" datetime="{{ $case->created_at->toIso8601String() }}">{{ $case->created_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</time></small>
                    </div>
                    <span class="risk-label risk-label--{{ $case->threat_level }}">{{ __('experience.verdict.'.$case->threat_level) }}</span>
                </a>
            @endforeach
        </div>
        {{ $cases->links('pagination.links') }}
    @endif
</div>
@endsection
