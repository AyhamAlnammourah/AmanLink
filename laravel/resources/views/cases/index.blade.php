@extends('layouts.app')
@section('title', 'Evidence cases')
@section('content')
<div class="workspace-header"><div><span class="eyebrow">YOUR PRIVATE EVIDENCE LIBRARY</span><h1>A record you can explain.</h1><p>Cases you explicitly chose to save. Download a structured report, print it, or compare two checks.</p></div><a href="{{ route('scan.index') }}" class="btn btn--primary">Run a check</a></div>
<section class="result-section">@forelse($cases as $case)<article class="family-row"><div><a href="{{ route('cases.show', $case->id) }}"><strong>{{ $case->title }}</strong></a><p>{{ $case->scan_type }} · {{ $case->created_at->timezone(config('amanlink.quota_timezone'))->format('M j, Y H:i') }} · {{ __('timezone.label') }}</p></div><span class="tag">{{ str_replace('_', ' ', $case->threat_level) }}</span></article>@empty<p>No detailed cases saved yet. After a scan, open “Keep an evidence report” and choose whether to save it.</p>@endforelse{{ $cases->links() }}</section>
@endsection
