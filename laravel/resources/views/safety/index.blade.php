@extends('layouts.app')
@section('title', __('interface.safety'))
@section('content')
<div class="interface-page safety-page">
    <header class="interface-heading"><h1>{{ __('interface.safety') }}</h1></header>

    @foreach([
        'lookup' => [
            ['safety.phone', 'search', 'mint', __('interaction.safety.phone_title'), __('interaction.safety.phone_card')],
            ['reports.create', 'alert', 'yellow', __('interaction.safety.report_title'), __('interaction.safety.report_description')],
        ],
        'learn' => [
            ['safety.game', 'check', 'mint', __('interface.practice'), __('interface.practice_intro')],
            ['safety.takedown', 'file', 'lilac', __('Takedown simulator'), __('Prepare a fictional abuse-request draft. Nothing is sent.')],
        ],
        'prepare' => [
            ['privacy.image', 'lock', 'lilac', __('Image privacy'), __('Inspect hidden image metadata and download a clean copy.')],
            ['safety.voice', 'message', 'mint', __('Speak a message'), __('Dictate, review the transcription, then analyze it.')],
            ['safety.settings', 'grid', 'mint', __('Reading & account settings'), __('Text size, spoken guidance, data export, and account deletion.')],
        ],
    ] as $purpose => $tools)
        <div class="safety-group" role="group" aria-labelledby="safety-{{ $purpose }}">
            <h2 id="safety-{{ $purpose }}">{{ __('interaction.safety.'.$purpose) }}</h2>
            <div class="safety-grid">
                @foreach($tools as [$destination, $icon, $tone, $title, $description])
                    <a class="content-panel safety-card" href="{{ route($destination) }}">
                        <span class="icon-tile icon-tile--{{ $tone }}"><x-icon :name="$icon" /></span>
                        <div><h3>{{ $title }}</h3><p>{{ $description }}</p></div>
                        <x-icon name="arrow" class="dir-arrow safety-card__arrow" />
                    </a>
                @endforeach
            </div>
        </div>
    @endforeach
</div>
@endsection
