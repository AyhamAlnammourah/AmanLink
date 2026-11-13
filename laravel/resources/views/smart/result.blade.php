@extends('layouts.app')
@section('title',__('smart.result'))
@section('content')
<section class="result-section"><h1>{{ __('smart.result') }}</h1><h2>{{ $presentation['title'] }}</h2><p>{{ $presentation['summary'] }}</p><p><strong>{{ $presentation['action'] }}</strong></p><p>{{ __('smart.result_guidance') }}</p><a href="{{ route('smart.index') }}">{{ __('smart.again') }}</a></section>
<x-fraud-advice :advice="$presentation['fraud_advice']" />
<section class="result-section"><h2>{{ __('smart.parts') }}</h2>@foreach($parts as $part)<article class="result-section"><h3>{{ $part['label'] }}</h3><p>{{ $part['view']['summary'][app()->getLocale()] }}</p><p>{{ $part['view']['recommended_action'][app()->getLocale()] }}</p><ul>@foreach($part['view']['evidence'] as $e)<li>{{ $e['explanation'][app()->getLocale()] }}</li>@endforeach</ul>
@foreach($part['view']['qr_urls'] as $url)<p dir="ltr" style="overflow-wrap:anywhere"><code>{{ $url }}</code></p>@endforeach
@isset($part['view']['attribution'])<p>{{ $part['view']['attribution'] }}</p>@endisset
@foreach($part['view']['breaches']??[] as $breach)<p>{{ $breach['name']??'' }} · <bdi>{{ $breach['date']??'' }}</bdi></p><ul>@foreach($breach['data_classes']??[] as $class)<li>{{ $class }}</li>@endforeach</ul>@endforeach
</article>@endforeach</section>
@if($expert)<section class="result-section"><h2>{{ __('smart.expert') }}</h2><p>{{ __('smart.confidence') }}: {{ __('smart.confidence_values.'.$detection['confidence']) }}</p><p>{{ __('smart.confidence_note') }}</p><ul>@foreach($detection['evidence'] as $e)<li>{{ $e['explanation'][app()->getLocale()] }} <small>{{ $e['source'] }}</small></li>@endforeach</ul><details><summary>{{ __('smart.technical') }}</summary><pre class="technical-response"><code>{{ $technical }}</code></pre></details></section>@endif
@endsection
