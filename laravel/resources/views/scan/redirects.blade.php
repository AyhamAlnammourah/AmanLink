@extends('layouts.app')
@section('title', __('redirects.title'))
@section('content')
<div class="interface-page scan-shell">
    <header class="interface-heading">
        <a class="text-link tool-back" href="{{ route('scan.link') }}"><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('redirects.back') }}</a>
        <h1>{{ __('redirects.title') }}</h1>
        <p>{{ __('redirects.description') }}</p>
    </header>

    @isset($error)<div class="notice notice-error" role="alert">{{ $error }}</div>@endisset
    @isset($report)
        <section aria-labelledby="redirect-result">
            <h2 id="redirect-result">{{ __('redirects.'.$report['status']) }}</h2>
            <p>{{ __('redirects.reasons.'.$report['reason']) }}</p>
            <p>{{ __('redirects.guidance') }}</p>
            <p>{{ __('redirects.final') }} <bdi>{{ $report['final_registered_domain'] ?? __('redirects.none') }}</bdi></p>
            @if($report['hops'])
                <ol>
                    @foreach($report['hops'] as $hop)
                        <li>
                            <h3>{{ __('redirects.hop') }} {{ $loop->iteration }}</h3>
                            <p>{{ __('redirects.http') }} <bdi>{{ $hop['http_status'] }}</bdi></p>
                            <p><code dir="ltr" class="ltr-data">{{ $hop['url'] }}</code></p>
                            <p>{{ __('redirects.domain') }} <bdi>{{ $hop['registered_domain'] ?? __('redirects.none') }}</bdi></p>
                            @if(!empty($hop['technology_hints']))
                                <details>
                                    <summary>{{ __('redirects.technology_hints') }}</summary>
                                    <ul>
                                        @foreach($hop['technology_hints'] as $hint)
                                            <li>{{ __('redirects.technologies.'.$hint['technology']) }} ({{ __('redirects.header_sources.'.$hint['source_header']) }})</li>
                                        @endforeach
                                    </ul>
                                    <p>{{ __('redirects.technology_limit') }}</p>
                                </details>
                            @endif
                        </li>
                    @endforeach
                </ol>
            @else
                <p>{{ __('redirects.empty') }}</p>
            @endif
            <a class="button button-secondary" href="{{ route('redirects.index') }}">{{ __('redirects.again') }}</a>
        </section>
    @else
        <form class="scan-form" method="POST" action="{{ route('redirects.analyze') }}" data-loading-text="{{ __('redirects.loading') }}" autocomplete="off">
            @csrf
            <label for="redirect-url">{{ __('redirects.url') }}</label>
            <input id="redirect-url" name="url" type="url" dir="ltr" maxlength="2000" required spellcheck="false" autocapitalize="none" placeholder="https://example.com" aria-describedby="redirect-consent">
            <label class="consent-label" id="redirect-consent"><input type="checkbox" name="consent" value="1" required><span>{{ __('redirects.consent') }}</span></label>
            <button class="button button-primary" type="submit"><span>{{ __('redirects.run') }}</span><span hidden aria-hidden="true">…</span></button>
        </form>
    @endisset
</div>
@endsection
