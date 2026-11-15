@extends('layouts.app')
@section('title', __('interaction.call.title'))
@section('content')
<div class="interface-page call-page">
    <header class="interface-heading">
        <h1>{{ __('interaction.call.title') }}</h1>
        <p>{{ __('interaction.call.intro') }}</p>
    </header>

    <form class="call-assessment" method="POST" action="{{ route('call.analyze') }}" data-call-wizard
          data-progress-label="{{ __('interaction.call.progress') }}" data-asks-error="{{ __('interaction.call.asks_error') }}">
        @csrf
        <input type="hidden" name="lang" value="{{ app()->getLocale() }}">

        <div class="call-stage" data-call-progress hidden>
            <div class="call-stage__track">
                <span data-step-counter role="status"></span>
                <progress max="4" value="1" aria-label="{{ __('product.call_step') }}"></progress>
            </div>
            <ol class="call-stages">
                @foreach(['sector', 'asks', 'pressure', 'review'] as $stage)
                    <li data-call-stage><span class="call-stages__number" aria-hidden="true">{{ $loop->iteration }}</span> {{ __('interaction.call.'.$stage) }}</li>
                @endforeach
            </ol>
        </div>

        <section class="call-question" data-call-step aria-labelledby="call-sector-title">
            <header>
                <h2 id="call-sector-title" tabindex="-1">{{ __('fraud.sector') }}</h2>
                <p>{{ __('interaction.call.single') }}</p>
            </header>
            <fieldset class="call-choices" aria-labelledby="call-sector-title">
                @foreach(['bank', 'government', 'telecom', 'delivery', 'payment', 'other', 'unknown'] as $option)
                    <label class="call-choice">
                        <input type="radio" name="sector" value="{{ $option }}" required @checked(old('sector') === $option)>
                        <span data-call-answer>{{ __('fraud.'.$option) }}</span>
                    </label>
                @endforeach
            </fieldset>
        </section>

        <section class="call-question" data-call-step aria-labelledby="call-asks-title">
            <header>
                <h2 id="call-asks-title" tabindex="-1">{{ __('fraud.asks') }}</h2>
                <p>{{ __('interaction.call.multiple') }}</p>
            </header>
            <fieldset class="call-choices" aria-labelledby="call-asks-title">
                @foreach(['otp', 'cvv', 'password', 'card_data', 'remote_access', 'transfer', 'fee', 'none', 'unknown'] as $option)
                    <label class="call-choice">
                        <input type="checkbox" name="asks[]" value="{{ $option }}" @checked(in_array($option, (array) old('asks', []), true))>
                        <span data-call-answer>{{ __('fraud.'.$option) }}</span>
                    </label>
                @endforeach
            </fieldset>
        </section>

        <section class="call-question" data-call-step aria-labelledby="call-pressure-title">
            <header>
                <h2 id="call-pressure-title" tabindex="-1">{{ __('fraud.pressure') }}</h2>
                <p>{{ __('interaction.call.single') }}</p>
            </header>
            <fieldset class="call-choices" aria-labelledby="call-pressure-title">
                @foreach(['urgent', 'threat', 'secrecy', 'none', 'unknown'] as $option)
                    <label class="call-choice">
                        <input type="radio" name="pressure" value="{{ $option }}" required @checked(old('pressure') === $option)>
                        <span data-call-answer>{{ __('fraud.'.$option) }}</span>
                    </label>
                @endforeach
            </fieldset>
        </section>

        <section class="call-question" data-call-step aria-labelledby="call-review-title">
            <header>
                <h2 id="call-review-title" tabindex="-1">{{ __('product.call_review') }}</h2>
                <p>{{ __('interaction.call.review_hint') }}</p>
            </header>
            <dl class="call-review" data-call-review hidden>
                @foreach(['sector', 'asks', 'pressure'] as $stage)
                    <div><dt>{{ __('interaction.call.'.$stage) }}</dt><dd data-call-summary="{{ $stage }}"></dd></div>
                @endforeach
            </dl>
            <p class="field-hint">{{ __('interaction.call.review_notes') }}</p>
            <label class="consent-label">
                <input type="checkbox" name="money_lost" value="1" @checked(old('money_lost'))>
                <span>{{ __('fraud.money') }}</span>
            </label>
            @if($banks->isNotEmpty())
                <label class="form-field" for="call-bank">
                    {{ __('fraud.bank_lookup') }}
                    <select id="call-bank" name="bank_id" aria-describedby="call-bank-note">
                        <option value="">{{ __('fraud.choose_bank') }}</option>
                        @foreach($banks as $bank)
                            <option value="{{ $bank->id }}" @selected((string) old('bank_id') === (string) $bank->id)>{{ app()->getLocale() === 'ar' ? $bank->name_ar : $bank->name_en }}</option>
                        @endforeach
                    </select>
                </label>
                <p class="field-hint" id="call-bank-note">{{ __('fraud.lookup_limits') }}</p>
            @endif
        </section>

        <p class="call-status" role="status" data-call-status></p>
        <div class="call-actions">
            <button class="button button-secondary" type="button" data-call-back hidden><x-icon name="arrow" class="dir-arrow pagination-back" /> {{ __('interaction.call.back') }}</button>
            <button class="button button-primary" type="button" data-call-next hidden>{{ __('interaction.call.next') }} <x-icon name="arrow" class="dir-arrow" /></button>
            <button class="button button-primary" type="submit" data-call-submit>{{ __('fraud.submit') }} <x-icon name="check" /></button>
        </div>
    </form>

    <aside class="call-help">
        <p>{{ __('fraud.web_privacy') }}</p>
        <a class="text-link" href="{{ route('legal.page', ['page' => 'report-fraud', 'lang' => app()->getLocale()]) }}">{{ __('interface.checks.reporting_help') }} <x-icon name="arrow" class="dir-arrow" /></a>
    </aside>
</div>
@endsection

@push('scripts')
<script src="{{ asset('js/call.js') }}?v={{ filemtime(public_path('js/call.js')) }}" defer></script>
@endpush
