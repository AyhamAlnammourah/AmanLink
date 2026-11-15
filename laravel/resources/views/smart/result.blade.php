@extends('layouts.app')
@section('title', __('smart.result'))
@section('content')
<section class="interface-page result-workspace" data-tone="{{ $presentation['tone'] }}">
    <div class="result-summary-card" data-result-spoken>
        <div class="result-heading">
            <span class="result-state-mark" aria-hidden="true">{{ match($presentation['tone']) { 'potential_threat' => '!', 'use_caution' => '•', 'no_warning' => '✓', 'information' => 'i', default => '?' } }}</span>
            <div><span class="eyebrow">{{ __('smart.result') }}</span><h1>{{ $presentation['title'] }}</h1></div>
        </div>
        <p class="result-summary" data-result-summary>{{ $presentation['summary'] }}</p>
        <div class="recommended-action"><strong>{{ __('experience.recommended') }}</strong><p>{{ $presentation['action'] }}</p></div>
    </div>
    <x-speech-control target="[data-result-spoken]" :auto="(bool) auth()->user()?->auto_read" />
    @if($presentation['registration'])
        <x-domain-registration :registration="$presentation['registration']" />
    @endif
    @if($presentation['file_coverage'])
        <x-file-coverage :coverage="$presentation['file_coverage']" />
    @endif
    @if($presentation['fraud_advice'])
        <x-fraud-advice :advice="$presentation['fraud_advice']" :speech="false" />
    @endif

    @if(!$presentation['registration'] || count($parts) > 1)
<section class="result-facts">
    <h2>{{ __('smart.parts') }}</h2>
    @foreach($parts as $part)
        <article>
            <h3>{{ $part['label'] }}</h3>
            <p>{{ $part['view']['summary'][app()->getLocale()] }}</p>
            <div>
                <strong>{{ __('experience.recommended') }}:</strong>
                <p>{{ $part['view']['recommended_action'][app()->getLocale()] }}</p>
            </div>
            <ul>
                @foreach($part['view']['evidence'] as $e)
                    <li>{{ $e['explanation'][app()->getLocale()] }}</li>
                @endforeach
            </ul>
            @foreach($part['view']['qr_urls'] as $url)
                <p dir="ltr"><code>{{ $url }}</code></p>
            @endforeach
            @isset($part['view']['attribution'])
                <p>{{ $part['view']['attribution'] }}</p>
            @endisset
            @foreach($part['view']['breaches']??[] as $breach)
                <p><strong>{{ $breach['name']??'' }}</strong> · <bdi>{{ $breach['date']??'' }}</bdi></p>
                <ul>@foreach($breach['data_classes']??[] as $class)<li>{{ $class }}</li>@endforeach</ul>
            @endforeach
        </article>
    @endforeach
</section>
    @endif

    @if($expert)
        <details class="result-disclosure" data-expert-tools>
            <summary>{{ __('experience.expert_tools') }}</summary>
            <div class="result-disclosure__body">
                <p>{{ __('smart.confidence') }} <strong>{{ __('smart.confidence_values.'.$detection['confidence']) }}</strong></p>
                <p>{{ __('smart.confidence_note') }}</p>
                <ul>
                    @foreach($detection['evidence'] as $e)
                        <li>{{ $e['explanation'][app()->getLocale()] }} <small>{{ $e['source'] }}</small></li>
                    @endforeach
                </ul>
                <details>
                    <summary>{{ __('smart.technical') }}</summary>
                    <pre class="technical-response" dir="ltr" tabindex="0"><code>{{ $technical }}</code></pre>
                </details>
            </div>
        </details>
    @endif
    <div class="action-row"><a class="button button-secondary" href="{{ route('smart.index') }}">{{ __('smart.again') }}</a></div>
</section>
@endsection
