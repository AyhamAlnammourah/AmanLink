@extends('layouts.app')
@section('title', __('interface.directory.title'))
@section('content')
<div class="interface-page directory-page">
    <header class="interface-heading">
        <h1>{{ __('interface.directory.title') }}</h1>
        <p>{{ __('interface.directory.intro') }}</p>
    </header>

    <form class="directory-search" method="GET" action="{{ route('directory.index') }}" role="search">
        <input type="hidden" name="lang" value="{{ app()->getLocale() }}">
        <label for="directory-search-input">
            {{ __('interface.directory.search') }}
            <input id="directory-search-input" type="search" name="q" dir="auto" maxlength="100" value="{{ $filters['q'] ?? '' }}">
        </label>
        <label for="directory-type-input">
            {{ __('directory.type') }}
            <select id="directory-type-input" name="type">
                <option value="">{{ __('directory.all') }}</option>
                @foreach(\App\Services\Directory\DirectoryRecords::TYPES as $type)
                    <option value="{{ $type }}" @selected(($filters['type'] ?? '') === $type)>{{ __('directory.'.$type) }}</option>
                @endforeach
            </select>
        </label>
        @if($countries->count() > 1 || !empty($filters['country']))
            <label for="directory-country-input">
                {{ __('directory.country') }}
                <select id="directory-country-input" name="country">
                    <option value="">{{ __('directory.all') }}</option>
                    @foreach($countries as $country)
                        <option value="{{ $country }}" @selected(($filters['country'] ?? '') === $country)>{{ $country }}</option>
                    @endforeach
                </select>
            </label>
        @endif
        <button class="button button-primary" type="submit"><x-icon name="search" /> {{ __('interface.directory.submit') }}</button>
        @if(array_filter(\Illuminate\Support\Arr::only($filters, ['q', 'type', 'country'])))
            <a class="button button-secondary" href="{{ route('directory.index', ['lang' => app()->getLocale()]) }}">{{ __('interface.reset') }}</a>
        @endif
    </form>

    <aside class="directory-tip">
        <span class="icon-tile icon-tile--yellow"><x-icon name="alert" /></span>
        <p>{{ __('interface.directory.spoofing') }}</p>
    </aside>

    @if($entities->isNotEmpty())
        <div class="directory-grid">
            @foreach($entities as $entity)
                <article class="directory-card">
                    <header>
                        <div>
                            <h2><bdi>{{ app()->getLocale() === 'ar' ? $entity->name_ar : $entity->name_en }}</bdi></h2>
                            <span class="tag">{{ __('directory.'.$entity->type) }}</span>
                        </div>
                        <span class="icon-tile"><x-icon name="globe" /></span>
                    </header>
                    <dl class="directory-contacts">
                        @foreach($entity->domains as $domain)
                            <div>
                                <dt>{{ __('directory.'.$domain->kind) }}</dt>
                                <dd><bdi dir="ltr">{{ $domain->domain }}</bdi> <x-directory-copy :value="$domain->domain" /></dd>
                            </div>
                        @endforeach
                        @foreach($entity->phones as $phone)
                            <div>
                                <dt>{{ __('directory.phone') }}</dt>
                                <dd><a href="tel:{{ $phone->number }}" dir="ltr">{{ $phone->number }}</a> <x-directory-copy :value="$phone->number" /></dd>
                            </div>
                        @endforeach
                        @foreach($entity->channels as $channel)
                            <div>
                                @if($channel->kind === 'website' && str_starts_with($channel->value, 'https://'))
                                    <dt>{{ __('interaction.directory.reporting_page') }}</dt>
                                    <dd>
                                        <a class="button button-secondary button-small" href="{{ $channel->value }}" target="_blank" rel="noopener noreferrer">
                                            {{ __('interaction.directory.open') }} <x-icon name="external" />
                                        </a>
                                        <x-directory-copy :value="$channel->value" link />
                                    </dd>
                                @elseif($channel->kind === 'email')
                                    <dt>{{ __('interaction.directory.reporting_email') }}</dt>
                                    <dd><a href="mailto:{{ str_replace('%40', '@', rawurlencode($channel->value)) }}"><bdi dir="ltr">{{ $channel->value }}</bdi></a> <x-directory-copy :value="$channel->value" /></dd>
                                @elseif($channel->kind === 'phone')
                                    <dt>{{ __('interaction.directory.reporting_phone') }}</dt>
                                    <dd><a href="tel:{{ $channel->value }}" dir="ltr">{{ $channel->value }}</a> <x-directory-copy :value="$channel->value" /></dd>
                                @else
                                    <dt>{{ __('directory.channels') }}</dt>
                                    <dd>{{ __('interface.directory.no_contacts') }}</dd>
                                @endif
                            </div>
                        @endforeach
                        @if($entity->domains->isEmpty() && $entity->phones->isEmpty() && $entity->channels->isEmpty())
                            <div><dt>{{ __('interface.directory.contacts') }}</dt><dd>{{ __('interface.directory.no_contacts') }}</dd></div>
                        @endif
                    </dl>
                    <footer>
                        <small>{{ __('directory.last') }} <time dir="ltr" datetime="{{ $entity->verified_at->toIso8601String() }}">{{ $entity->verified_at->timezone('Asia/Amman')->format('Y-m-d') }}</time></small>
                        <details class="directory-sources">
                            <summary>{{ __('interface.directory.sources') }}</summary>
                            <ul>
                                @foreach($sources[$entity->id] as $source)
                                    <li><a href="{{ $source }}" target="_blank" rel="noopener noreferrer">{{ $loop->first ? __('interface.directory.entity_source') : __('interaction.directory.source_number', ['number' => $loop->iteration]) }}</a></li>
                                @endforeach
                            </ul>
                        </details>
                        <details>
                            <summary>{{ __('directory.report') }}</summary>
                            <p>{{ __('directory.no_personal') }}</p>
                            <form method="POST" action="{{ route('directory.report', $entity->id) }}">
                                @csrf
                                <label for="directory-reason-{{ $entity->id }}">{{ __('directory.reason') }}</label>
                                <select id="directory-reason-{{ $entity->id }}" name="reason" required>
                                    @foreach(['wrong_domain', 'wrong_phone', 'wrong_channel', 'outdated', 'source_unavailable', 'other'] as $reason)
                                        <option value="{{ $reason }}">{{ __('directory.'.$reason) }}</option>
                                    @endforeach
                                </select>
                                <button class="button button-primary" type="submit">{{ __('directory.report') }}</button>
                            </form>
                        </details>
                    </footer>
                </article>
            @endforeach
        </div>
        {{ $entities->links('pagination.links') }}
    @else
        <div class="content-panel"><p>{{ __('directory.empty') }}</p></div>
    @endif
    <p class="page-note">{{ __('interface.directory.limit') }}</p>
</div>
@endsection
