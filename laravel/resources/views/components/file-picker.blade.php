@props(['id', 'label', 'hint', 'name' => 'file', 'accept' => null, 'limit' => null, 'required' => false, 'managed' => false])

@once
    @push('scripts')
        <script src="{{ asset('js/upload.js') }}?v={{ filemtime(public_path('js/upload.js')) }}" defer></script>
    @endpush
@endonce

<div class="upload-field" data-upload-field data-upload-messages="{{ json_encode(__('interaction.upload'), JSON_UNESCAPED_UNICODE) }}">
    <label class="upload-zone" data-upload-zone @if($managed) data-smart-drop @endif for="{{ $id }}">
        <span class="upload-zone__icon"><x-icon name="upload" /></span>
        <span class="upload-zone__content">
            <strong>{{ $label }}</strong>
            <span>{{ __('interaction.upload.drop') }} <span class="upload-zone__browse">{{ __('interaction.upload.action') }}</span></span>
            <small id="{{ $id }}-hint">{{ $hint }}</small>
        </span>
        <input {{ $attributes->class('upload-zone__input') }} type="file" id="{{ $id }}" name="{{ $name }}"
               aria-label="{{ $label }}" aria-describedby="{{ $id }}-hint {{ $id }}-upload-error"
               @if($accept) accept="{{ $accept }}" @endif
               @if($limit) data-upload-limit="{{ $limit }}" @endif
               @if($required) required @endif>
    </label>
    <div class="upload-selection" aria-live="polite">
        <span class="upload-filename" dir="auto" @if($managed) data-smart-filename @else data-upload-filename @endif></span>
        <button class="button button-secondary button-small" type="button" @if($managed) data-smart-remove @else data-upload-remove @endif hidden>
            {{ __('interaction.upload.remove') }}
        </button>
    </div>
    <p class="field-error" id="{{ $id }}-upload-error" role="status" data-upload-error></p>
</div>
