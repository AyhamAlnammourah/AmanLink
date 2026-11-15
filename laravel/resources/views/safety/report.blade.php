@extends('layouts.app')
@section('title', __('interaction.safety.report_title'))
@section('content')
<div class="interface-page">
    <header class="interface-heading">
        <h1>{{ __('interaction.safety.report_title') }}</h1>
        <p>{{ __('interaction.safety.report_intro') }}</p>
    </header>

    <div class="tool-columns">
        <section>
            <form class="form-stack" method="POST" action="{{ route('reports.store') }}" data-report-form>
                @csrf
                <div class="form-field">
                    <label for="report-category">{{ __('product.report_category') }}</label>
                    <select name="category" id="report-category">
                        <option value="url">{{ app()->getLocale() === 'ar' ? 'رابط موقع أو متجر مشبوه' : 'A suspicious website or shop link' }}</option>
                        <option value="phone">{{ app()->getLocale() === 'ar' ? 'رقم هاتف مشبوه' : 'A suspicious phone number' }}</option>
                        <option value="message">{{ app()->getLocale() === 'ar' ? 'رسالة مشبوهة' : 'A suspicious message' }}</option>
                    </select>
                </div>

                <div class="form-field" data-report-reference>
                    <label for="report-target" data-report-label
                           data-url-label="{{ __('interaction.safety.report_url') }}"
                           data-phone-label="{{ __('interaction.safety.report_phone') }}">{{ __('interaction.safety.report_reference') }}</label>
                    <input name="target" id="report-target" maxlength="2000" dir="ltr" autocomplete="off" spellcheck="false" aria-describedby="report-private">
                </div>
                <p class="field-hint" data-report-message>{{ __('interaction.safety.report_message') }}</p>
                <p class="page-note" id="report-private">{{ __('interaction.safety.report_privacy') }}</p>
                <label class="consent-label">
                    <input type="checkbox" name="consent" value="1" required>
                    <span>{{ __('product.report_permission') }}</span>
                </label>
                <div class="action-row">
                    <button class="button button-primary" type="submit">{{ __('product.report_submit') }} <x-icon name="arrow" class="dir-arrow" /></button>
                </div>
            </form>
        </section>

        <aside class="content-panel tool-guidance">
            <h2>{{ __('interface.checks.reporting_help') }}</h2>
            <p>{{ __('product.report_help') }}</p>
            <a class="text-link" href="{{ route('legal.page', ['page' => 'report-fraud', 'lang' => app()->getLocale()]) }}">
                {{ __('legal.pages.report-fraud.title') }} <x-icon name="arrow" class="dir-arrow" />
            </a>
        </aside>
    </div>
</div>
@endsection
