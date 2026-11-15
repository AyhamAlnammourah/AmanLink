@props(['target', 'label' => __('experience.listen'), 'auto' => false, 'mask' => false])
<div class="speech-control" data-speech-control data-speech-target="{{ $target }}" @if($auto) data-speech-auto @endif @if($mask) data-speech-mask @endif>
    <button {{ $attributes->class(['button', 'button-secondary']) }} type="button" data-speech-toggle
            data-speech-stop-label="{{ __('experience.stop_playback') }}"
            data-speech-error="{{ __('fraud.speech_error') }}"
            data-speech-unavailable="{{ __('fraud.speech_unavailable') }}"
            data-speech-playing="{{ __('experience.listening') }}">{{ $label }}</button>
    <span data-speech-status role="status"></span>
</div>
@once
    @push('scripts')
        <script type="module" src="{{ asset('js/fraud-speech.mjs') }}?v={{ filemtime(public_path('js/fraud-speech.mjs')) }}"></script>
    @endpush
@endonce
