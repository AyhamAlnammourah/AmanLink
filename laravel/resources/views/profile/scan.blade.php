@extends('layouts.app')
@section('title', __('experience.result'))
@section('content')
<div class="interface-page">
<p><time datetime="{{ $scan->created_at->toIso8601String() }}">{{ $scan->created_at->timezone(config('amanlink.quota_timezone'))->format('Y-m-d H:i') }}</time> · {{ __('timezone.label') }}</p>
<x-experience-result :result="$result" :presentation="$presentation" />
</div>
@endsection
