@props(['result'])
<section class="result-section" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <h2>{{ __('file.status') }}: {{ __('file.' . ($result['details']['inspection_status'] ?? 'inconclusive')) }}</h2>
    <p>{{ __('file.limits') }}</p><p>{{ __('file.limit_note') }}</p>
    <dl class="profile-saved-details">
    @foreach(['sha256', 'file_size_bytes', 'file_extension', 'detected_mime', 'declared_mime', 'detected_kind', 'extension_mismatch', 'mime_mismatch', 'double_extension'] as $key)
        <div><dt>{{ __('file.fields.' . $key) }}</dt><dd dir="auto">{{ is_bool($result['details'][$key] ?? null) ? ($result['details'][$key] ? __('file.yes') : __('file.no')) : ($result['details'][$key] ?? __('file.unknown')) }}</dd></div>
    @endforeach
    </dl>
    <h3>{{ __('file.reputation') }}</h3>
    <p>{{ __('file.' . ($result['details']['reputation']['status'] ?? 'not_requested')) }}</p>
    @if(!empty($result['details']['reputation']['reason']))<p>{{ __('file.reason.' . $result['details']['reputation']['reason']) }}</p>@endif
    @if(!empty($result['details']['reputation']['retry_after_seconds']))<p>{{ __('file.retry', ['seconds' => $result['details']['reputation']['retry_after_seconds']]) }}</p>@endif
    @foreach(['archive', 'pdf'] as $key)
        @if(isset($result['details'][$key]))
            <h3>{{ __('file.' . $key) }}</h3>
            <pre tabindex="0" dir="ltr" style="white-space:pre-wrap;overflow-wrap:anywhere"><code>{{ json_encode($result['details'][$key], JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE) }}</code></pre>
        @endif
    @endforeach
    <p class="privacy-notice">{{ __('file.privacy') }}</p>
</section>
