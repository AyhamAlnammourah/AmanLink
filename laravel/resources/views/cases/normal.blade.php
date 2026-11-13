@extends('layouts.app')
@section('title', __('experience.result'))
@section('content')
<h2>{{ $case->title }}</h2>
<x-experience-result :result="$result" :presentation="$presentation" />
<form method="POST" action="{{ route('cases.destroy', $case->id) }}">@csrf @method('DELETE')
    <label><input type="checkbox" name="confirm" value="1" required> {{ __('experience.delete_confirm') }}</label>
    <button class="btn btn--ghost">{{ __('experience.delete_case') }}</button>
</form>
@endsection
