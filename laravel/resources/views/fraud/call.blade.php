@extends('layouts.app')
@section('title', __('fraud.call'))
@section('content')
<div lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale()==='ar'?'rtl':'ltr' }}"><h1>{{ __('fraud.call') }}</h1><p>{{ __('fraud.intro') }}</p>
<p><a href="{{ route('call.index',['lang'=>'ar']) }}" lang="ar">العربية</a> · <a href="{{ route('call.index',['lang'=>'en']) }}" lang="en">English</a></p>
<form method="POST" action="{{ route('call.analyze') }}" class="result-section">@csrf<input type="hidden" name="lang" value="{{ app()->getLocale() }}">
<label>{{ __('fraud.sector') }}<select name="sector" required>@foreach(['unknown','bank','government','telecom','delivery','payment','other'] as $option)<option value="{{ $option }}">{{ __('fraud.'.$option) }}</option>@endforeach</select></label>
<fieldset><legend>{{ __('fraud.asks') }}</legend>@foreach(['otp','cvv','password','card_data','remote_access','transfer','fee','none','unknown'] as $option)<label class="consent-label"><input type="checkbox" name="asks[]" value="{{ $option }}">{{ __('fraud.'.$option) }}</label>@endforeach</fieldset>
<label>{{ __('fraud.pressure') }}<select name="pressure" required>@foreach(['unknown','none','urgent','threat','secrecy'] as $option)<option value="{{ $option }}">{{ __('fraud.'.$option) }}</option>@endforeach</select></label>
<label class="consent-label"><input type="checkbox" name="money_lost" value="1">{{ __('fraud.money') }}</label>
<label>{{ __('fraud.bank_lookup') }}<select name="bank_id"><option value="">{{ __('fraud.choose_bank') }}</option>@foreach($banks as $bank)<option value="{{ $bank->id }}">{{ app()->getLocale()==='ar'?$bank->name_ar:$bank->name_en }}</option>@endforeach</select></label>
<p>{{ __('fraud.lookup_limits') }}</p><button class="btn btn--primary">{{ __('fraud.submit') }}</button></form><p>{{ __('fraud.web_privacy') }}</p></div>
@endsection
