@extends('layouts.app')
@section('title',__('product.home_kicker'))
@section('content')
<section class="hero"><div><span class="eyebrow">{{ __('product.home_kicker') }}</span><h1>{{ __('product.home_title') }}</h1><p>{{ __('product.home_intro') }}</p><div class="hero__actions" id="sign-in"><a href="{{ auth()->check()?route('scan.index'):route('auth.google') }}" class="btn btn--primary btn--lg">{{ __('product.scan_now') }} <x-icon name="arrow" /></a></div>@guest<p class="field-hint">{{ __('legal.oauth_notice') }} <a href="{{ route('legal.page',['page'=>'privacy']) }}">{{ __('legal.pages.privacy.title') }}</a></p>@endguest</div>
<aside class="hero-proof"><div><h2><x-icon name="lock" />{{ __('product.privacy_title') }}</h2><p>{{ __('product.privacy_text') }}</p></div><div><h2><x-icon name="check" />{{ __('product.control_title') }}</h2><p>{{ __('product.control_text') }}</p></div></aside></section>
<section class="how-it-works" id="how-it-works"><div class="section-heading"><h2>{{ __('product.how') }}</h2></div><div class="steps">@foreach([1,2,3] as $step)<article><span>0{{ $step }}</span><h3>{{ __('product.step'.$step) }}</h3><p>{{ __('product.step'.$step.'_text') }}</p></article>@endforeach</div></section>
<section class="toolkit" id="tools"><div class="section-heading"><h2>{{ __('product.tools') }}</h2><p>{{ __('product.tools_intro') }}</p></div><x-scan-cards :types="$scanTypes" /></section>
<aside class="trust-strip"><h2>{{ __('product.trust_title') }}</h2><p>{{ __('product.trust_text') }}</p></aside>
@endsection
