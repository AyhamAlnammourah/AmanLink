@extends('layouts.app')
@section('title', 'A little clarity before you click')
@section('content')
<x-smart-entry id="home-smart" />
<section class="hero">
    <div class="hero__content">
        <div class="eyebrow"><span class="status-dot"></span> YOUR EVERYDAY SECURITY TOOLKIT</div>
        <h1>A little clarity.<br>Before you <em>click.</em></h1>
        <p class="hero__subtitle">That unexpected message. That unfamiliar link.<br class="desktop-break"> Take a moment to check it, then move forward with confidence.</p>
        <div id="sign-in" class="hero__auth">
            @guest
                {{-- TODO-LEGAL-REVIEW: Google profile collection precedes the post-login acknowledgment. --}}
                <p class="field-hint">{{ __('legal.oauth_notice') }} <a href="{{ route('legal.page',['page'=>'privacy','lang'=>app()->getLocale()]) }}">{{ __('legal.pages.privacy.title') }}</a></p>
                <a href="{{ route('auth.google') }}" class="btn btn--google btn--lg"><x-icon name="google" /> Continue with Google <x-icon name="arrow" /></a>
                @if(config('services.facebook.client_id') && config('services.facebook.client_secret'))
                    <a href="{{ route('auth.facebook') }}" class="secondary-auth">Or continue with Facebook</a>
                @endif
                <span class="auth-note"><x-icon name="lock" /> A secure sign-in. No new password to remember.</span>
            @else
                <a href="{{ route('scan.index') }}" class="btn btn--primary btn--lg">Open your workspace <x-icon name="arrow" /></a>
                <a href="{{ route('scan.history') }}" class="secondary-auth">View your scan history</a>
            @endguest
        </div>
        @if(app()->environment('local') && config('app.debug') && auth()->guest())
            <details class="dev-login"><summary>Local development</summary><form method="POST" action="{{ route('auth.dev-login') }}">@csrf<button type="submit" class="btn btn--ghost btn--sm">Open testing workspace <x-icon name="arrow" /></button></form><p>Available only in local debug mode.</p></details>
        @endif
        <div class="hero__footnote"><span class="mini-shields"><x-icon name="shield" /><x-icon name="lock" /></span> Thoughtful checks. Privacy by default.</div>
    </div>
    <div class="hero__visual" aria-label="Illustration of an example link analysis">
        <div class="visual-caption"><span class="status-dot"></span> A SECOND LOOK MAKES A DIFFERENCE <span>01 / 07</span></div>
        <div class="radar" aria-hidden="true"><div class="radar__axis"></div><div class="radar__orbit radar__orbit--one"></div><div class="radar__orbit radar__orbit--two"></div><div class="radar__center"><x-icon name="shield" /></div><span class="radar__node radar__node--one"><x-icon name="link" /></span><span class="radar__node radar__node--two"><x-icon name="mail" /></span><span class="radar__node radar__node--three"><x-icon name="message" /></span><span class="radar__spark"></span></div>
        <div class="example-result">
            <div class="example-result__top"><span class="example-label"><x-icon name="link" /> LINK ANALYSIS</span><span class="example-tag">Illustrative example</span></div>
            <div class="example-url">https://account-verify.example/login</div>
            <div class="example-verdict"><span class="example-verdict__icon"><x-icon name="alert" /></span><div><strong>Worth a closer look.</strong><p>An urgent request. An unfamiliar domain.</p></div></div>
            <div class="example-result__bottom"><span><x-icon name="check" /> Clear indicators</span><span><x-icon name="lock" /> Local analysis</span></div>
        </div>
        <span class="visual-note">A pause now. Peace of mind later.</span>
    </div>
</section>
<section id="tools" class="toolkit">
    <div class="section-heading"><div><span class="eyebrow">ONE WORKSPACE. SEVEN WAYS TO CHECK.</span><h2>What feels suspicious?</h2></div><p>Choose what you want to look into.<br>We’ll help you understand the signals.</p></div>
    <x-scan-cards :types="$scanTypes" />
    @guest<p class="toolkit__note"><x-icon name="lock" /> Sign in to use the toolkit and keep your scan history together.</p>@endguest
</section>
<section id="how-it-works" class="how-it-works">
    <div class="section-heading"><div><span class="eyebrow">LESS GUESSWORK. MORE UNDERSTANDING.</span><h2>A safer next step, in three.</h2></div></div>
    <div class="steps"><article><span>01</span><h3>Bring the question.</h3><p>Paste a link or message, or upload a file you’re unsure about.</p></article><article><span>02</span><h3>Choose your checks.</h3><p>Start with local analysis. Add external intelligence only when you choose.</p></article><article><span>03</span><h3>See the bigger picture.</h3><p>Read the indicators and their meaning. A scan helps you decide; it isn’t a guarantee of safety.</p></article></div>
</section>
@endsection
