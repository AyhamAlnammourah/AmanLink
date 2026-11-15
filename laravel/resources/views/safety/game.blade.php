@extends('layouts.app')
@section('title', __('interface.practice'))
@section('content')
<div class="interface-page practice-page">
    <header class="interface-heading">
        <h1>{{ __('interface.practice') }}</h1>
        <p>{{ __('interface.practice_intro') }}</p>
    </header>

    <div class="practice-grid">
        <div class="content-panel practice-card">
            @if(session('lesson'))
                <p class="notice" role="status">{{ session('lesson') }}</p>
            @endif
            @if($question)
                <h2>{{ __('interface.practice_question') }}</h2>
                <figure class="practice-message">
                    <figcaption><x-icon name="message" /> {{ __('interface.message_example') }}</figcaption>
                    <blockquote class="message-transcript" dir="auto">{{ \App\Services\OutputSafety::defang($question['text']) }}</blockquote>
                </figure>
                <form method="POST" action="{{ route('safety.game.answer') }}">
                    @csrf
                    <input type="hidden" name="question" value="{{ $question['id'] }}">
                    <div class="action-row">
                        <button class="button button-primary" type="submit" name="answer" value="scam">{{ __('Scam signal') }}</button>
                        <button class="button button-secondary" type="submit" name="answer" value="safe">{{ __('No scam signal') }}</button>
                    </div>
                </form>
            @else
                <h2>{{ __('Practice complete.') }}</h2>
                <p>{{ __('Review the same habits with family: verify the sender, never share codes, and inspect the actual destination.') }}</p>
                <a class="text-link" href="{{ route('family.index') }}">{{ __('family.title') }} <x-icon name="arrow" class="dir-arrow" /></a>
            @endif
        </div>

        <aside class="content-panel practice-progress">
            <h2>{{ __('interface.practice_progress') }}</h2>
            <progress max="6" value="{{ $answered }}" aria-label="{{ __('Answered') }}"></progress>
            <dl>
                <div><dt>{{ __('Answered') }}</dt><dd><bdi>{{ $answered }}/6</bdi></dd></div>
                <div><dt>{{ __('Correct') }}</dt><dd>{{ $correct }}</dd></div>
                <div><dt>{{ __('Current streak') }}</dt><dd>{{ $streak }}</dd></div>
            </dl>
            @if($correct === 6)
                <p>{{ __('Badge earned: Practice champion') }}</p>
            @elseif($correct >= 3)
                <p>{{ __('Badge earned: Thoughtful checker') }}</p>
            @endif
        </aside>
    </div>
</div>
@endsection
