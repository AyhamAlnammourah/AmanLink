@extends('layouts.app')
@section('title', __('experience.result'))
@section('content')
<div class="interface-page">
    <div class="action-row">
        <a class="text-link tool-back" href="{{ route('cases.index') }}">{{ __('saved.title') }}</a>
        <p><bdi>{{ $case->title }}</bdi></p>
    </div>
    <x-experience-result :result="$result" :presentation="$presentation" />
    <form class="content-panel" method="POST" action="{{ route('cases.destroy', $case->id) }}">
        @csrf
        @method('DELETE')
        <label class="consent-label">
            <input type="checkbox" name="confirm" value="1" required>
            <span>{{ __('experience.delete_confirm') }}</span>
        </label>
        <button class="button button-secondary button-danger" type="submit">{{ __('experience.delete_case') }}</button>
    </form>
</div>
@endsection
