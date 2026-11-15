@extends('layouts.app')
@section('title', __('qr.title'))
@section('content')
<div class="interface-page scan-shell">
  <header class="interface-heading">
    <a class="text-link tool-back" href="{{ route('scan.index') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interface.checks.workspace') }}</a>
    <h1>{{ __('qr.title') }}</h1>
    <p>{{ __('qr.description') }}</p>
  </header>

  <div class="tool-columns">

    <section>
      <div>

        <div>
          <h2>{{ __('qr.upload') }}</h2>
          <span>{{ app()->getLocale() === 'ar' ? 'رفع صورة لرمز الباركود أو لقطة شاشة' : 'Upload QR screenshot or photo' }}</span>
        </div>
      </div>

      <form class="scan-form" method="POST" action="/scan/qr" enctype="multipart/form-data">
        @csrf

        <x-file-picker id="qr-image-input" name="image" :label="__('qr.choose')" :hint="__('interaction.upload.formats_image')" accept="image/png,image/jpeg,image/webp" :limit="5242880" required />

        <div>
          <label class="consent-label">
            <input type="checkbox" name="consent" value="1">
            <span>
              {{ __('qr.consent') }}
            </span>
          </label>
        </div>

        <button class="button button-primary" type="submit">

          <span>{{ __('qr.submit') }}</span>
        </button>
      </form>
    </section>

    <section data-qr-camera data-camera-messages="{{ json_encode(__('qr.camera_messages')) }}">
      <div>

        <div>
          <h2>{{ __('qr.camera') }}</h2>
          <span>{{ __('qr.camera_description') }}</span>
        </div>
      </div>

      <div>
        <video playsinline muted data-qr-video hidden></video>
        <canvas data-qr-canvas hidden></canvas>
        <p data-camera-status role="status">
          {{ __('qr.camera_idle') }}
        </p>
      </div>

      <div>
        <button type="button" data-camera-start>

          <span>{{ __('qr.camera_start') }}</span>
        </button>
        <button type="button" data-camera-stop>

          <span>{{ __('qr.camera_stop') }}</span>
        </button>
        <button type="button" data-camera-torch hidden>

          <span>{{ __('qr.camera_torch') }}</span>
        </button>
      </div>

      <pre data-qr-preview dir="auto"></pre>

      <form method="POST" action="{{ url('/scan/qr/decoded') }}" data-qr-submit hidden>
        @csrf
        <input type="hidden" name="payload">
        <button class="button button-primary" type="submit">

          <span>{{ __('qr.camera_submit') }}</span>
        </button>
      </form>
    </section>
  </div>

  <div>
    <div>

      <span>{{ __('qr.privacy') }}</span>
    </div>
  </div>
</div>
@endsection

@push('scripts')
<script src="{{ asset('js/vendor/jsQR.js') }}" defer></script>
@endpush
