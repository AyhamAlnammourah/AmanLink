@extends('layouts.app')
{{-- TODO-LEGAL-REVIEW: policy text and operator details require legal review before release. --}}
@section('title', __('legal.pages.'.$page.'.title'))
@section('language-switch')
    @php($otherLanguage = app()->getLocale() === 'ar' ? 'en' : 'ar')
    <div class="language-switch">
        <a href="{{ route('legal.page', ['page' => $page, 'lang' => $otherLanguage]) }}" lang="{{ $otherLanguage }}" dir="{{ $otherLanguage === 'ar' ? 'rtl' : 'ltr' }}">
            {{ $otherLanguage === 'ar' ? 'العربية' : 'English' }}
        </a>
    </div>
@endsection

@section('content')
<div class="interface-page legal-page">
    <header class="interface-heading">
        <h1>{{ __('legal.pages.'.$page.'.title') }}</h1>
        <p>{{ __('legal.pages.'.$page.'.intro') }}</p>
        @if(in_array($page, ['privacy', 'terms'], true))
            <p class="legal-version">
                <span>{{ __('legal.version') }} <bdi>{{ config('legal.version') }}</bdi></span>
                <span>{{ __('legal.date') }} <time dir="ltr" datetime="{{ config('legal.published_on') }}">{{ config('legal.published_on') }}</time></span>
            </p>
        @endif
    </header>

    <div class="legal-layout">
        <details class="content-panel legal-contents" data-policy-contents open>
            <summary id="legal-contents-title">{{ __('interface.legal.contents') }}</summary>
            <nav aria-labelledby="legal-contents-title">
            <ul>
                @foreach(__('legal.pages.'.$page.'.sections') as $section)
                    <li><a href="#section-{{ $loop->index }}">{{ $section[0] }}</a></li>
                @endforeach
                @if($page === 'privacy')
                    <li><a href="#privacy-providers">{{ __('legal.provider_title') }}</a></li>
                    <li><a href="#privacy-sources">{{ __('legal.sources') }}</a></li>
                @endif
                @if(in_array($page, ['privacy', 'contact'], true))
                    <li><a href="#request-form">{{ __('legal.form_title') }}</a></li>
                @endif
            </ul>
            </nav>
        </details>
        <div class="legal-reading">
            <div class="content-panel legal-document">
                @foreach(__('legal.pages.'.$page.'.sections') as $section)
                    <section id="section-{{ $loop->index }}">
                        <h2>{{ $section[0] }}</h2>
                        <p>{{ $section[1] }}</p>
                    </section>
                @endforeach
            </div>

            @if(in_array($page, ['privacy', 'contact', 'about'], true) && (config('legal.controller_'.app()->getLocale()) || $contactEmail))
                <section>
                    <h2>{{ __('legal.controller') }}</h2>
                    @if(config('legal.controller_'.app()->getLocale()))
                        <p>{{ config('legal.controller_'.app()->getLocale()) }}</p>
                    @endif
                    @if($contactEmail)
                        <p>{{ __('legal.contact_email') }} <a href="mailto:{{ $contactEmail }}" dir="ltr">{{ $contactEmail }}</a></p>
                    @endif
                </section>
            @endif

            @if(in_array($page, ['about', 'about-the-project'], true) && $team->isNotEmpty())
                <section data-public-team>
                    <h2>{{ __('product.team') }}</h2>
                    @foreach($team as $member)
                        <article>
                            <h3><bdi>{{ app()->getLocale() === 'ar' ? $member->name_ar : $member->name_en }}</bdi></h3>
                            <p>{{ app()->getLocale() === 'ar' ? $member->role_ar : $member->role_en }}</p>
                            @if($member->public_email)
                                <a href="mailto:{{ $member->public_email }}" dir="ltr">{{ $member->public_email }}</a>
                            @endif
                        </article>
                    @endforeach
                </section>
            @endif

            @if($page === 'privacy')
                <section id="privacy-providers">
                    <h2>{{ __('legal.provider_title') }}</h2>
                    <ul class="privacy-providers">
                        @foreach(__('legal.providers') as [$provider, $purpose, $url])
                            <li>
                                <p>{{ $purpose }}</p>
                                <a class="text-link" href="{{ $url }}" rel="noreferrer" target="_blank">
                                    {{ __('interface.legal.provider_policy') }} <bdi dir="ltr">{{ $provider }}</bdi>
                                </a>
                            </li>
                        @endforeach
                    </ul>
                    <p>{{ __('legal.session_duration', ['minutes' => config('session.lifetime')]) }}</p>
                </section>
                <section id="privacy-sources">
                    <h2>{{ __('legal.sources') }}</h2>
                    <ul>
                        <li><a href="https://www.modee.gov.jo/EBV4.0/Root_Storage/EN/1/PDP_Law_-_English_Version-_officail_translation.pdf" rel="noreferrer" target="_blank">{{ __('legal.law') }}</a></li>
                        <li><a href="https://www.modee.gov.jo/EN/Pages/Personal_Data_Protection_Unit?View=2201" rel="noreferrer" target="_blank">{{ __('legal.authority') }}</a></li>
                    </ul>
                </section>
            @endif

            @if($page === 'report-fraud')
                <x-fraud-advice :advice="$advice" />
            @endif

            @if(in_array($page, ['privacy', 'contact'], true))
                <section id="request-form">
                    <h2>{{ __('legal.form_title') }}</h2>
                    @if($page === 'contact' || auth()->check())
                        <form method="POST" action="{{ route('legal.submit', ['kind' => $page === 'privacy' ? 'rights' : 'contact']) }}">
                            @csrf
                            <input type="hidden" name="lang" value="{{ app()->getLocale() }}">
                            <label for="legal-category">{{ __('legal.category') }}</label>
                            <select id="legal-category" name="category" required>
                                @foreach($categories as $category)
                                    <option value="{{ $category }}">{{ __('legal.categories.'.$category) }}</option>
                                @endforeach
                            </select>
                            <label class="consent-label">
                                <input type="checkbox" name="consent" value="1" required>
                                <span>{{ __('legal.form_consent') }}</span>
                            </label>
                            <button class="button button-primary" type="submit">{{ __('legal.submit') }}</button>
                        </form>
                    @else
                        <p>{{ __('legal.signin_rights') }}</p>
                        <a class="button button-primary" href="{{ route('auth.google') }}">{{ __('legal.welcome') }}</a>
                    @endif
                </section>

                @auth
                    <section>
                        <h2>{{ __('legal.requests') }}</h2>
                        <ul>
                            @forelse($tickets as $ticket)
                                <li><bdi>#{{ $ticket->id }}</bdi> {{ __('legal.categories.'.$ticket->category) }} <span class="tag">{{ __('legal.statuses.'.$ticket->status) }}</span></li>
                            @empty
                                <li>{{ __('legal.empty') }}</li>
                            @endforelse
                        </ul>
                    </section>
                    @if($page === 'privacy')
                        <section>
                            <h2>{{ __('legal.account_tools') }}</h2>
                            <a class="text-link" href="{{ route('account.data') }}">{{ __('rights.title') }}</a>
                            <details>
                                <summary>{{ __('legal.withdraw') }}</summary>
                                <form method="POST" action="{{ route('legal.withdraw') }}">
                                    @csrf
                                    <input type="hidden" name="lang" value="{{ app()->getLocale() }}">
                                    <label class="consent-label">
                                        <input type="checkbox" name="confirm" value="1" required>
                                        <span>{{ __('legal.withdraw_confirm') }}</span>
                                    </label>
                                    <button class="button button-secondary button-danger" type="submit">{{ __('legal.withdraw') }}</button>
                                </form>
                            </details>
                        </section>
                    @endif
                @endauth
            @endif
        </div>
    </div>
</div>
@endsection
