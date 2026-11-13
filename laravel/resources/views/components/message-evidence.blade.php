@props(['result'])
<section lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
    <h2>{{ __('message.sequence') }}</h2>
    <div class="evidence-chain">
    @foreach(\App\Services\MessageHighlights::stages($result['details']['evidence'] ?? []) as $stage => $items)
        <article class="{{ $items ? 'has-evidence' : '' }}"><span>0{{ $loop->iteration }}</span><h3>{{ __('message.' . $stage) }}</h3>
            <p>{{ $items ? __('message.count', ['count' => count($items)]) : __('message.no_evidence') }}</p>
            @foreach($items as $item)<p>{{ app()->getLocale() === 'ar' ? ($item['label_ar'] ?? $item['label'] ?? __('message.' . $stage)) : ($item['label'] ?? __('message.' . $stage)) }}
                @if(!empty($item['explanation'])) · {{ $item['explanation'][app()->getLocale() === 'ar' ? 'ar' : 'en'] }}@endif
            </p>@endforeach
        </article>
    @endforeach
    </div>
    <p class="info-note">{{ __('message.limits') }}</p>
    @if(!empty($result['details']['phone_reference_unavailable']))<p>{{ __('message.phones_unknown') }}</p>@endif
    <p>{{ __('message.gemini') }}: {{ __('message.' . ($result['details']['gemini']['status'] ?? 'not_requested')) }}</p>
</section>
