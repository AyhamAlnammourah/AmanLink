@extends('layouts.app')
@section('title',__('product.report_title'))
@section('content')
<div class="scan-page"><h1>{{ __('product.report_title') }}</h1><p>{{ __('product.report_help') }}</p><form method="POST" action="{{ route('reports.store') }}" class="scan-form">@csrf
<label for="report-category">{{ __('product.report_category') }}</label><select name="category" id="report-category"><option value="url">{{ __('smart.scanners.link') }}</option><option value="phone">{{ __('fraud.phone') }}</option><option value="message">{{ __('smart.scanners.message') }}</option></select>
<label for="report-target">{{ __('product.report_target') }}</label><input name="target" id="report-target" maxlength="2000" dir="auto">
<label class="consent-label"><input type="checkbox" name="consent" value="1" required>{{ __('product.report_permission') }}</label><button class="btn btn--primary">{{ __('product.report_submit') }}</button></form></div>
@endsection
