@extends('layouts.app')
@section('title',__('saved.title'))
@section('content')
<header class="page-heading"><div><span class="eyebrow">{{ __('product.account') }}</span><h1>{{ __('saved.title') }}</h1><p>{{ __('saved.intro') }}</p></div><a href="{{ route('scan.index') }}" class="btn btn--primary">{{ __('product.scan_now') }}</a></header>
<section class="saved-list">@forelse($cases as $case)<a href="{{ route('cases.show',$case->id) }}" class="saved-row"><x-icon name="file" /><div><h2>{{ $case->title }}</h2><p>{{ __('catalog.'.($case->scan_type==='message'?'sms':$case->scan_type).'.name') }} · <time datetime="{{ $case->created_at->toIso8601String() }}">{{ $case->created_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</time></p></div><span class="risk-label risk-label--{{ $case->threat_level }}">{{ __('experience.verdict.'.$case->threat_level) }}</span><x-icon name="arrow" /></a>@empty<div class="empty-state"><x-icon name="file" /><h2>{{ __('saved.title') }}</h2><p>{{ __('saved.empty') }}</p></div>@endforelse{{ $cases->links() }}</section>
@endsection
