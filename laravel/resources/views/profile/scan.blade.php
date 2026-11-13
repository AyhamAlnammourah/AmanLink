@extends('layouts.app')
@section('title', __('experience.result'))
@section('content')
<p><time datetime="{{ $scan->created_at->toIso8601String() }}">{{ $scan->created_at->timezone(config('amanlink.quota_timezone'))->format('M j, Y · H:i') }}</time> · {{ __('timezone.label') }}</p>
<x-experience-result :result="$result" :presentation="$presentation" />
@endsection
