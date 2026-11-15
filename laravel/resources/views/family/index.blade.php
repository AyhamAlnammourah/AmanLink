@extends('layouts.app')
@section('title', __('family.title'))
@section('content')
<div class="interface-page family-page">
    <header class="interface-heading interface-heading--actions">
        <div>
            <h1>{{ __('family.title') }}</h1>
            <p>{{ __('family.intro') }}</p>
        </div>
        <a class="button button-primary" href="#family-invite"><x-icon name="user" />{{ __('family.invite') }}</a>
    </header>

    <section class="family-inbox" id="family-alerts" aria-labelledby="family-alerts-title">
        <header class="panel-heading">
            <span class="icon-tile icon-tile--peach"><x-icon name="bell" /></span>
            <div>
                <h2 id="family-alerts-title">{{ __('family.alerts') }}</h2>
                <p>{{ __('family.alert_hint') }}</p>
                <p class="field-hint">{{ __('family.delivery') }} {{ __('timezone.label') }}</p>
            </div>
            <form method="POST" action="{{ route('family.read') }}" data-family-read-form @if(!$unreadCount) hidden @endif>
                @csrf
                <button class="button button-small button-secondary" type="submit">{{ __('family.read') }}</button>
            </form>
        </header>

        <div @if($alerts->onFirstPage()) data-family-inbox @endif>
            <p class="field-hint" data-family-empty @if($alerts->isNotEmpty()) hidden @endif>{{ __('family.no_alerts') }}</p>
            <ul class="family-alert-list" data-family-list>
                @foreach($alerts as $alert)
                    <x-family-alert-row :alert="$alert" />
                @endforeach
            </ul>
            @if($alerts->onFirstPage())
                <template data-family-template><x-family-alert-row /></template>
                <a class="text-link family-older" data-family-older href="{{ $alerts->fragment('family-alerts')->url(2) }}" @if(!$alerts->hasMorePages()) hidden @endif>
                    {{ __('family.older') }} <x-icon name="arrow" class="dir-arrow" />
                </a>
            @else
                {{ $alerts->fragment('family-alerts')->links('pagination.links') }}
            @endif
        </div>
    </section>

    <section class="family-invite" id="family-invite" aria-labelledby="family-invite-title">
        <header class="panel-heading">
            <span class="icon-tile icon-tile--mint"><x-icon name="user" /></span>
            <div>
                <h2 id="family-invite-title">{{ __('family.invite') }}</h2>
                <p>{{ __('family.invite_hint') }}</p>
            </div>
        </header>
        <form class="form-stack" method="POST" action="{{ route('family.invite') }}">
            @csrf
            <div class="form-field">
                <label for="guardian-email">{{ __('family.email') }}</label>
                <input type="email" id="guardian-email" name="email" required maxlength="255" dir="ltr"
                       autocomplete="off" value="{{ old('email') }}">
            </div>
            <label class="consent-label">
                <input type="checkbox" name="consent" value="1" required>
                <span>{{ __('family.permission') }}</span>
            </label>
            <div><button class="button button-primary" type="submit">{{ __('family.send') }}</button></div>
        </form>
    </section>

    <div class="family-connections">
        <header>
            <h2>{{ __('family.connections') }}</h2>
            <p>{{ __('family.connections_intro') }}</p>
        </header>
        <div class="family-connections__grid">
            <section aria-labelledby="family-outgoing-title">
                <h3 id="family-outgoing-title">{{ __('family.guardians') }}</h3>
                <p class="field-hint">{{ __('family.want_help_text') }}</p>
                <ul class="family-connection-list">
                    @forelse($outgoing as $link)
                        <x-family-connection :link="$link" />
                    @empty
                        <li class="family-empty">{{ __('family.empty') }}</li>
                    @endforelse
                </ul>
            </section>
            <section id="family-incoming" aria-labelledby="family-incoming-title">
                <h3 id="family-incoming-title">{{ __('family.incoming') }}</h3>
                <p class="field-hint">{{ __('family.want_support_text') }}</p>
                <ul class="family-connection-list">
                    @forelse($incoming as $link)
                        <x-family-connection :link="$link" incoming />
                    @empty
                        <li class="family-empty">{{ __('family.incoming_empty') }}</li>
                    @endforelse
                </ul>
            </section>
        </div>
    </div>
</div>
@endsection
