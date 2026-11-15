@extends('layouts.app')
@section('title', __('saved.title'))
@section('content')
<div class="interface-page">
    <header class="interface-heading">
        <a class="text-link" href="{{ route('cases.index') }}">{{ __('saved.title') }}</a>
        <h1><bdi>{{ $case->title }}</bdi></h1>
        <p><time dir="ltr" datetime="{{ $case->created_at->toIso8601String() }}">{{ $case->created_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</time></p>
    </header>
    <section class="result-banner result-banner--{{ $case->threat_level }}" aria-labelledby="report-result-title">
        <span class="icon-tile"><x-icon name="file" /></span>
        <div><h2 id="report-result-title">{{ __('experience.verdict.'.$case->threat_level) }}</h2><p>{{ $snapshot['summary'] ?? '' }}</p></div>
    </section>
    <div class="action-row">
        <button class="button button-primary" type="button" data-print-report>{{ __('saved.print') }}</button>
        <a class="button button-secondary" href="{{ route('cases.download', $case->id) }}">{{ __('saved.download') }}</a>
    </div>
    <x-fraud-advice :advice="$fraudAdvice" />
    <details class="content-panel" @if($comparison) open @endif>
        <summary>{{ __('saved.compare') }}</summary>
        <p>{{ __('saved.compare_help') }}</p>
        <form method="GET">
            <label for="compare-case">{{ __('saved.select') }}</label>
            <select id="compare-case" name="compare" required>
                <option value="">{{ __('saved.select') }}</option>
                @foreach($choices as $choice)
                    <option value="{{ $choice->id }}" @selected($comparison?->id === $choice->id)>{{ $choice->title }}</option>
                @endforeach
            </select>
            <button class="button button-secondary" type="submit">{{ __('saved.compare') }}</button>
        </form>
        @if($changes)
            <h3><bdi>{{ $comparison->title }}</bdi> <x-icon name="arrow" class="dir-arrow" /> <bdi>{{ $case->title }}</bdi></h3>
            <pre dir="ltr">{{ json_encode($changes, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE) }}</pre>
        @endif
    </details>
    <x-technical-response :result="$snapshot" />
    <p class="page-note">{{ __('saved.privacy') }}</p>
    <form class="content-panel" method="POST" action="{{ route('cases.destroy', $case->id) }}">
        @csrf
        @method('DELETE')
        <label class="consent-label"><input type="checkbox" name="confirm" value="1" required><span>{{ __('saved.delete_confirm') }}</span></label>
        <button class="button button-secondary button-danger" type="submit">{{ __('saved.delete') }}</button>
    </form>
</div>
@endsection
